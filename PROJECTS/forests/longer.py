# longer.py -- ADDED TEST, decided after the first result was seen: the six invade-A runs go on from day 300 to day 1,000.
# The first verdict in results.md stays as it is. Rule: longer.md. The first runs are copied and stay untouched.
#   python -B longer.py --from FOLDER --out FOLDER2          three at once; the same line goes on after a stop
#   python -B longer.py --out FOLDER2 --read                 only after the Owner's bet
import argparse
import json
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

sys.dont_write_bytecode = True
import run_all as ra

fa, DAYS, LAST = ra.fa, 1000, (900, 1000)
NAMES = [f"invade-A-{way}-seed{s}" for way in ("tallrare", "lowrare") for s in ra.THREE]


def one(out, name):
    fa.low_priority()
    with open(os.path.join(out, name, "settings.json"), encoding="utf-8") as f:
        cfg = json.load(f)
    fa.run(out, name, cfg, DAYS)


def start(out, name):
    with open(os.path.join(out, name + ".txt"), "a", encoding="utf-8") as log:
        code = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--out", out, "--one", name], stdout=log, stderr=log).returncode
    print(f"{name}: {'FAILED' if code else 'done'}", flush=True)
    return code


def verdict(tall):
    """tall: the tall type's share, {way: three seeds}"""
    x = tall["tallrare"] + tall["lowrare"]
    if all(v < 0.05 for v in x):
        return "the low type takes over"
    if all(v > 0.95 for v in x):
        return "the tall type takes over"
    if all(0.10 <= v <= 0.90 for v in x):
        a, b = (sum(v) / 3 for v in tall.values())
        return "both hold to day 1,000 from both starts" + (", and the two starts meet" if abs(a - b) < 0.15 else ", but the two starts have not met")
    return "not settled"


def read(out):
    tall = {"tallrare": [], "lowrare": []}
    for n in NAMES:
        days = ra.lines_of(out, n)
        if days[-1]["day"] < DAYS:
            sys.exit(f"{n} is not done")
        late = [d["globe"] for d in days if LAST[0] <= d["day"] <= LAST[1]]
        r = sum(g["rare"] or 0 for g in late) / len(late)
        way = n.split("-")[2]
        tall[way].append(r if way == "tallrare" else 1 - r)
        low = min(d["globe"]["cover"] for d in days if d["day"] >= 50)
        high = max(d["globe"]["cover"] for d in days if d["day"] >= 50)
        book = max(max(d["books"].values()) for d in days)
        ok = low >= 0.05 and high <= 0.60 and book <= 1e-6
        print(f"   {n:26} tall share {tall[way][-1]:.3f}   {'ok' if ok else 'BROKEN: no verdict'}   every 100 days: "
              + " ".join(f"{d['globe']['rare'] if way == 'tallrare' else 1 - d['globe']['rare']:.2f}" for d in days if d["day"] >= 200 and d["day"] % 100 == 0))
        if not ok:
            tall["broken"] = True
    print("No verdict: a run is broken" if tall.pop("broken", False) else verdict(tall))


def main():
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--from", dest="first")
    ap.add_argument("--out", required=True)
    ap.add_argument("--one")
    ap.add_argument("--read", action="store_true")
    o = ap.parse_args()
    out = fa.out_folder(o.out)
    if o.one:
        return one(out, o.one)
    if o.read:
        return read(out)
    for s in ra.THREE:
        if not os.path.isfile(os.path.join(out, f"forest400-seed{s}.npz")):
            shutil.copyfile(os.path.join(o.first, f"forest400-seed{s}.npz"), os.path.join(out, f"forest400-seed{s}.npz"))
    for n in NAMES:
        if not os.path.isdir(os.path.join(out, n)):
            shutil.copytree(os.path.join(o.first, n), os.path.join(out, n))
    keep = ra.lock(out)
    with ThreadPoolExecutor(3) as pool:
        codes = list(pool.map(lambda n: start(out, n), NAMES))
    keep.close()
    sys.exit(any(codes))


if __name__ == "__main__":
    main()
