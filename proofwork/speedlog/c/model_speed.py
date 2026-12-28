"""model_speed.py - what each model load did, read from the server logs (spec-MODELSPEED.md). Only reads. Stdlib only."""

import argparse
import json
import os
import re
import sys

KEYS = ("start", "end", "file", "context", "kv", "spec", "slots", "free_mib", "gpu_mib", "host_mib", "left_mib",
        "samples", "tokens", "avg", "first", "last", "step_first_ms", "step_last_ms")


def _is_num(x):  # S3: true and false are not numbers
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _mean(vals):
    return sum(vals) / len(vals)


def _int_arg(text, flag):
    m = re.search(re.escape(flag) + r" (-?\d+)", text)
    return int(m.group(1)) if m else None


def _word_arg(text, flag):
    m = re.search(re.escape(flag) + r" (\S+)", text)
    return m.group(1) if m else None


def _file_name(text):
    m = re.search(r"-m (.*?)(?: --|$)", text)
    if not m:
        return None
    name = m.group(1).replace("\\", "/").split("/")[-1]
    return re.sub(r"-\d+-of-\d+$", "", re.sub(r"\.gguf$", "", name))


def _free_mib(text):
    if "GPUs free" not in text:
        return None  # S1: a size line without GPUs free does not count and replaces nothing
    pairs = re.findall(r"\(\s*(\d+)\s*,\s*(\d+)\s*\)", text)
    parts = text.split("selected:", 1)
    sel = set(int(n) for n in re.findall(r"\d+", parts[1])) if len(parts) > 1 else set()
    return sum(int(f) for i, f in pairs if int(i) in sel)


def _check_mibs(text):
    m = re.search(r"about (\d+) MiB on the GPU, (\d+) MiB private host", text)
    return (int(m.group(1)), int(m.group(2))) if m else None


def _start_row(stamp, text, free, check):
    gpu, host = check if check else (None, None)
    return dict(start=stamp, end=None, file=_file_name(text), context=_int_arg(text, "-c"),
                kv=_word_arg(text, "--cache-type-k"), spec=_word_arg(text, "--spec-type"),
                slots=_int_arg(text, "--parallel"), free_mib=free, gpu_mib=gpu, host_mib=host,
                left_mib=(free - gpu if free is not None and gpu is not None else None),
                samples=0, tokens=0, avg=None, first=None, last=None,
                step_first_ms=None, step_last_ms=None)


def _finish(row, gens, calls, end):
    row["end"] = end
    row["samples"] = len(gens)
    row["tokens"] = round(sum(g * 10.0 for g in gens))
    if not gens:
        return
    row["avg"] = round(_mean(gens), 1)
    row["first"] = round(_mean(gens[:6]), 1)  # fewer than 6: the slice gives all of them
    row["last"] = round(_mean(gens[-6:]), 1)
    for key, vals in (("step_first_ms", calls[:6]), ("step_last_ms", calls[-6:])):
        good = [c for c in vals if _is_num(c) and c > 0]
        row[key] = round(1000.0 / _mean(good), 1) if good else None


def read_loads(lines):
    rows = []
    row = None
    gens, calls = [], []
    end = None
    pend_size, pend_check = None, None  # S1: each of these lines is used once, by the next load
    for line in lines:
        try:
            obj = json.loads(line)
        except ValueError:
            continue
        if not isinstance(obj, dict):
            continue
        event = obj.get("event")
        if not isinstance(event, str):
            continue
        if event.startswith("Starting llama-server"):
            if row is not None:
                _finish(row, gens, calls, end)
                rows.append(row)
            row = _start_row(obj.get("timestamp"), event, pend_size, pend_check)
            gens, calls, end = [], [], None
            pend_size = pend_check = None
        elif event.startswith("Unloaded GGUF model"):
            if row is not None:
                _finish(row, gens, calls, end)
                rows.append(row)
                row = None
        elif event.startswith("GGUF size:"):
            free = _free_mib(event)
            if free is not None:
                pend_size = free
        elif event.startswith("Windows GPU commit pre-check"):
            mibs = _check_mibs(event)
            if mibs is not None:
                pend_check = mibs
        elif event == "engine_stats" and row is not None:
            gen = obj.get("gen_tok_s")
            if _is_num(gen) and gen > 0:
                gens.append(gen)
                calls.append(obj.get("decode_calls_s"))
                end = obj.get("timestamp")
    if row is not None:
        _finish(row, gens, calls, end)
        rows.append(row)
    return rows


def log_files(path):
    if os.path.isfile(path):
        return [path]
    out = []
    with os.scandir(path) as it:
        for e in it:
            if e.is_file() and e.name.startswith("server-") and e.name.endswith(".log"):
                out.append(e.path)
    return sorted(out)


def table(rows):
    cells = [[str(r[k]) if r[k] is not None else "-" for k in KEYS] for r in rows]
    widths = [len(k) for k in KEYS]
    for line in cells:
        for i, cell in enumerate(line):
            widths[i] = max(widths[i], len(cell))
    out = [" ".join(h.ljust(w) for h, w in zip(KEYS, widths))]
    for line in cells:
        out.append(" ".join(c.ljust(w) for c, w in zip(line, widths)))
    return "\n".join(s.rstrip() for s in out)


def main(argv):
    ap = argparse.ArgumentParser(description="What each model load did, from the server logs.")
    ap.add_argument("path", help="a log file or a folder of server-*.log files")
    ap.add_argument("--model", default=None, help="keep loads whose file name holds TEXT (either case)")
    ap.add_argument("--last", type=int, default=None, help="keep the newest N loads (N at least 1)")
    args = ap.parse_args(argv)
    if args.last is not None and args.last < 1:
        ap.error("--last needs N at least 1")
    if not os.path.exists(args.path):
        print("NO SUCH PATH " + args.path)
        return 2
    rows = []  # S4: a load never goes on in the next file, so each file is read on its own
    for name in log_files(args.path):
        with open(name, "r", encoding="utf-8", errors="replace") as fh:
            rows.extend(read_loads(fh))
    if args.model is not None:
        rows = [r for r in rows if args.model.lower() in (r["file"] or "").lower()]
    if args.last is not None:
        rows = rows[-args.last:]
    if not rows:
        print("NO LOADS")
        return 1
    print(table(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
