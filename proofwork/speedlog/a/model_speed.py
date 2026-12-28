"""model_speed.py - what each model load did, read from the server logs (spec-MODELSPEED.md). Only reads. Stdlib only."""

import argparse
import fnmatch
import json
import os
import re
import sys

KEYS = ("start", "end", "file", "context", "kv", "spec", "slots", "free_mib", "gpu_mib", "host_mib", "left_mib",
        "samples", "tokens", "avg", "first", "last", "step_first_ms", "step_last_ms")


def _number(value):
    """True for real numbers only; true and false are not numbers (S3)."""
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _parse_size(text):
    """Free MiB of the selected cards, or None when the line has no 'GPUs free' (S1)."""
    m = re.search(r"GPUs free: \[(.*?)\], selected: \[(.*?)\]", text)
    if not m:
        return None
    free = dict((int(a), int(b)) for a, b in re.findall(r"\((\d+),\s*(\d+)\)", m.group(1)))
    picked = [int(x) for x in re.findall(r"\d+", m.group(2))]
    return sum(free.get(p, 0) for p in picked)


def _parse_check(text):
    m = re.search(r"about (\d+) MiB on the GPU, (\d+) MiB private host", text)
    if not m:
        return None
    return int(m.group(1)), int(m.group(2))


def _new_load(stamp, event):
    at = event.find("-m ")
    path = event[at + 3:].split(" --")[0] if at >= 0 else ""
    name = re.split(r"[\\/]", path)[-1]          # both kinds of slashes, spaces allowed
    if name.endswith(".gguf"):
        name = name[:-len(".gguf")]
    name = re.sub(r"-\d+-of-\d+$", "", name)
    row = {k: None for k in KEYS}
    row.update(start=stamp, file=name, samples=0, tokens=0)
    m = re.search(r"(?:^| )-c (\d+)", event)
    if m:
        row["context"] = int(m.group(1))
    m = re.search(r"--cache-type-k (\S+)", event)
    if m:
        row["kv"] = m.group(1)
    m = re.search(r"--spec-type (\S+)", event)
    if m:
        row["spec"] = m.group(1)
    m = re.search(r"(?:^| )--parallel (\d+)", event)
    if m:
        row["slots"] = int(m.group(1))
    return row


def _step(window):
    """1000 / mean decode_calls_s of a sample window, None when nothing is left (S3)."""
    calls = [s[2] for s in window if _number(s[2]) and s[2] > 0]
    if not calls:
        return None
    return round(1000.0 / (sum(calls) / len(calls)), 1)


def _finish(cur, samples):
    """Fill the speed fields of one load; samples are (timestamp, gen, calls) tuples (S3)."""
    cur["samples"] = len(samples)
    if samples:
        cur["end"] = samples[-1][0]
        gens = [s[1] for s in samples]
        cur["tokens"] = round(sum(g * 10 for g in gens))
        cur["avg"] = round(sum(gens) / len(gens), 1)
        head, tail = samples[:6], samples[-6:]
        hg, tg = [s[1] for s in head], [s[1] for s in tail]
        cur["first"] = round(sum(hg) / len(hg), 1)
        cur["last"] = round(sum(tg) / len(tg), 1)
        cur["step_first_ms"] = _step(head)
        cur["step_last_ms"] = _step(tail)
    return cur


def read_loads(lines):
    rows = []
    cur = None
    samples = []
    pend_size = None            # newest size line with GPUs free, used once (S1)
    pend_check = None           # newest pre-check line, used once (S1)
    for raw in lines:
        try:
            obj = json.loads(raw)
        except Exception:
            continue
        if not isinstance(obj, dict):
            continue
        event = obj.get("event")
        if not isinstance(event, str):
            continue
        if event.startswith("GGUF size:"):
            free = _parse_size(event)
            if free is not None:
                pend_size = free
        elif event.startswith("Windows GPU commit pre-check:"):
            check = _parse_check(event)
            if check is not None:
                pend_check = check
        elif event.startswith("Starting llama-server"):
            if cur is not None:
                rows.append(_finish(cur, samples))
            cur = _new_load(obj.get("timestamp"), event)
            cur["free_mib"] = pend_size
            if pend_check is not None:
                cur["gpu_mib"], cur["host_mib"] = pend_check
            free, gpu = cur["free_mib"], cur["gpu_mib"]
            cur["left_mib"] = free - gpu if free is not None and gpu is not None else None
            pend_size = None
            pend_check = None
            samples = []
        elif event.startswith("Unloaded GGUF model"):
            if cur is not None:
                rows.append(_finish(cur, samples))
                cur = None
                samples = []
        elif event.startswith("engine_stats") and cur is not None:
            gen = obj.get("gen_tok_s")
            if _number(gen) and gen > 0:        # S3: counted sample
                samples.append((obj.get("timestamp"), gen, obj.get("decode_calls_s")))
    if cur is not None:
        rows.append(_finish(cur, samples))
    return rows


def log_files(path):
    if os.path.isfile(path):
        return [path]
    if os.path.isdir(path):
        names = [n for n in os.listdir(path) if fnmatch.fnmatch(n, "server-*.log")]
        return sorted(os.path.join(path, n) for n in names if os.path.isfile(os.path.join(path, n)))
    return []


def table(rows):
    cells = [list(KEYS)]
    for row in rows:
        cells.append(["-" if row[k] is None else str(row[k]) for k in KEYS])
    width = [max(len(c[i]) for c in cells) for i in range(len(KEYS))]
    out = []
    for c in cells:
        out.append(" ".join(c[i].ljust(width[i]) for i in range(len(KEYS))).rstrip())
    return "\n".join(out)


def main(argv):
    ap = argparse.ArgumentParser(prog="model_speed.py")
    ap.add_argument("path")
    ap.add_argument("--model", help="keep loads whose file name holds TEXT")
    ap.add_argument("--last", type=int, help="keep the newest N loads")
    args = ap.parse_args(argv)
    if not os.path.exists(args.path):
        print("NO SUCH PATH " + args.path)
        return 2
    rows = []
    for p in log_files(args.path):
        with open(p, "r", encoding="utf-8", errors="replace") as fh:   # S4: line by line
            rows.extend(read_loads(fh))
    if args.model:
        want = args.model.lower()
        rows = [r for r in rows if want in r["file"].lower()]
    if args.last is not None and args.last >= 1:
        rows = rows[-args.last:]
    if not rows:
        print("NO LOADS")
        return 1
    print(table(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
