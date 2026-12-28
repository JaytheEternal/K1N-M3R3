"""model_speed.py - what each model load did, read from the server logs (spec-MODELSPEED.md). Only reads. Stdlib only."""

import argparse
import ast
import glob
import json
import os
import re
import sys

KEYS = ("start", "end", "file", "context", "kv", "spec", "slots", "free_mib", "gpu_mib", "host_mib", "left_mib",
        "samples", "tokens", "avg", "first", "last", "step_first_ms", "step_last_ms")


def read_loads(lines):
    # S1: the pending size/pre-check lines belong to the load that starts next; clear them once a load has used them.
    pending = {}
    loads = []
    load = None
    for raw in lines:
        try:
            data = json.loads(raw)
        except ValueError:
            continue
        if not isinstance(data, dict):
            continue
        event = data.get("event")
        if not isinstance(event, str):
            continue
        if event.startswith("Starting llama-server"):
            if load is not None:
                loads.append(_finish(load))   # S1: a load ends at the next start event too
            load = _new_load(data, pending)
            pending = {}
        elif event.startswith("Unloaded GGUF model"):
            if load is not None:
                loads.append(_finish(load))   # S1: a load also ends at an unload event
                load = None
        elif load is None and event.startswith("GGUF size:"):
            got = _parse_size(event)
            if got is not None:                     # S1: a size line without "GPUs free" does not count
                pending["size"] = got
        elif load is None and event.startswith("Windows GPU commit pre-check:"):
            pending["check"] = _parse_check(event)
        elif load is not None and event == "engine_stats":
            gen = data.get("gen_tok_s")
            if _is_number(gen) and gen > 0:
                load["samples"].append((gen, data.get("decode_calls_s")))
                load["end"] = data.get("timestamp")   # S2: end is the last counted sample, not the unload event
        elif load is not None and event.startswith("GGUF size:"):
            pending["size"] = _parse_size(event)    # newer size before the start line belongs to this next load (S1)
    if load is not None:
        loads.append(_finish(load))
    return loads


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)   # S3: true and false are not numbers


def _parse_size(event):
    free = re.search(r"GPUs free: (\[.*?\]), selected: (\[.*?\])", event)
    if not free:
        return None
    try:
        cards = dict(ast.literal_eval(free.group(1)))
        selected = ast.literal_eval(free.group(2))
    except (ValueError, SyntaxError):
        return None
    mibs = [int(cards[g]) for g in selected if g in cards]
    return sum(mibs) if mibs else None


def _parse_check(event):
    nums = re.findall(r"about (\d+) MiB on the GPU, (\d+) MiB private host", event)
    if not nums:
        return None
    gpu, host = nums[0]
    return (int(gpu), int(host))


def _model_name(text):
    name = os.path.basename(text.replace("\\", "/"))
    name = re.sub(r"\.gguf$", "", name)
    name = re.sub(r"-\d+-of-\d+$", "", name)   # S2: only the "-00001-of-00002" ending, not a lone number
    return name


def _new_load(data, pending):
    # S2: everything the start line holds; size/pre-check values are taken from the lines before it (S1).
    event = data["event"]
    m = re.search(r"-m (.+?) --", event)
    size = pending.get("size")
    check = pending.get("check")
    return {"start": data.get("timestamp"), "end": None, "file": _model_name(m.group(1)) if m else None,
            "context": _int_flag(event, "-c"), "kv": _flag(event, "--cache-type-k"),
            "spec": _flag(event, "--spec-type"), "slots": _int_flag(event, "--parallel"),
            "free_mib": size, "gpu_mib": check[0] if check else None, "host_mib": check[1] if check else None,
            "left_mib": size - check[0] if size is not None and check else None, "samples": []}


def _flag(event, name):
    m = re.search(r" " + re.escape(name) + r" (\S+)", event)
    return m.group(1) if m else None


def _int_flag(event, name):
    m = re.search(r" " + re.escape(name) + r" (\d+)", event)
    return int(m.group(1)) if m else None


def _finish(load):
    # S3: speed over the counted samples of this load.
    samples = load.pop("samples")
    gens = [g for g, _ in samples]
    if gens:
        six = max(1, min(6, len(gens)))
        calls = [c for g, c in samples[:6] if _is_number(c) and c > 0]
        tail = [c for g, c in samples[-6:] if _is_number(c) and c > 0]
        step_first = _round(1000.0 / (sum(calls) / len(calls))) if calls else None
        step_last = _round(1000.0 / (sum(tail) / len(tail))) if tail else None
        stats = dict(tokens=round(sum(g * 10 for g in gens)), avg=_round(sum(gens) / len(gens)),
                     first=_round(sum(gens[:six]) / six), last=_round(sum(gens[-six:]) / six),
                     step_first_ms=step_first, step_last_ms=step_last)
    else:
        stats = dict(tokens=0, avg=None, first=None, last=None, step_first_ms=None, step_last_ms=None)
    load.update(samples=len(gens))
    load.update(stats)
    return load


def _round(value):
    return round(value, 1)


def log_files(path):
    # S4: a file gives itself; a folder gives its server-*.log files, sorted, not from subfolders.
    if os.path.isfile(path):
        return [path]
    # S4: a folder gives its files named server-*.log; a directory with that name does not count.
    return sorted(p for p in glob.glob(os.path.join(path, "server-*.log")) if os.path.isfile(p))


def table(rows):
    # S4: one heading line, then one line per row; None shown as "-"; columns lined up.
    def cell(value):
        return "-" if value is None else str(value)

    cells = [[cell(r.get(k)) for k in KEYS] for r in rows]
    widths = [max([len(k)] + [len(c[i]) for c in cells]) for i, k in enumerate(KEYS)]
    out = []
    for row in [list(KEYS)] + cells:
        out.append(" ".join(text.ljust(width) for text, width in zip(row, widths)).rstrip())
    return "\n".join(out)


def main(argv):
    # S4: one path, optional --model filter (case-insensitive) and --last N newest loads; never reads a whole file.
    ap = argparse.ArgumentParser(description="what each model load did, read from the server logs")
    ap.add_argument("path", help="log file or folder of server-*.log files")
    ap.add_argument("--model", help="keep loads whose file name holds this text, in any case")
    ap.add_argument("--last", type=int, default=None, help="keep the newest N loads")
    args = ap.parse_args(argv)
    if not os.path.exists(args.path):
        print("NO SUCH PATH " + args.path)
        return 2
    rows = []
    for path in log_files(args.path):
        with open(path, encoding="utf-8", errors="replace") as f:
            rows += read_loads(f)          # S1: a load never goes on in the next file, so read each file apart
    if args.model:
        rows = [r for r in rows if args.model.lower() in (r["file"] or "").lower()]
    if args.last is not None:
        rows = rows[-max(1, args.last):]
    if not rows:
        print("NO LOADS")
        return 1
    print(table(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
