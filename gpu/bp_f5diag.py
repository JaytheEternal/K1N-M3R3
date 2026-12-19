# bp_f5diag.py -- consult 22 Q2 step 1: the F5 attribution diagnostic.
# Run: python -B bp_f5diag.py --branch ../runs/f5-s1/branch.npz --out ../runs/f5diag-s1
# [--days 4] [--cells a,b]. Each cell loads the day-0 branch, sets hz16 + SLOW mutation,
# switches the scrambled-senses control ON, then switches the F5 brain dials (consult 22)
# and tracks the run; the verdict comes from the cell's CSV (first vs last row).
import argparse
import csv
import json
import os

import bp_detect as bd
import bp_ladder

CELLS = [
    ("pull_gate", 16384, 1, 0),
    ("push_nogate", 16384, 0, 1),
    ("pull_nogate", 16384, 1, 1),
    ("pull_nogate_hz0", 0, 1, 1),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--branch", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--days", type=int, default=4)
    ap.add_argument("--cells", default=None)
    a = ap.parse_args()
    if a.cells:
        want = [name.strip() for name in a.cells.split(",") if name.strip()]
        known = dict((c[0], c) for c in CELLS)
        cells = []
        for name in want:
            if name not in known:
                ap.error("unknown cell " + name)
            cells.append(known[name])
    else:
        cells = list(CELLS)
    os.makedirs(a.out, exist_ok=True)
    entries = []
    for name, hz16, pull, nogate in cells:
        w = bd.load(a.branch)
        w.set_bp_dials(bp_hz16=hz16, mut_sigma=bp_ladder.MUT)
        w.set_brain_scramble(1)
        w.set_brain_dials(pull, nogate)
        bp_ladder.track(w, name, a.days, a.out)
        del w
        with open(os.path.join(a.out, name + ".csv"), newline="") as fh:
            rows = list(csv.DictReader(fh))
        first = rows[0]
        last = rows[-1]
        g3_day0 = int(first["n_g3"])
        g3_day4 = int(last["n_g3"])
        share = round(100.0 * g3_day4 / g3_day0, 1) if g3_day0 else 0.0   # Gemini review: verdict on the printed value
        if share >= 12:
            read = "RETAINED"
        elif share <= 5:
            read = "LOST"
        else:
            read = "AMBIGUOUS"
        print("CELL %s g3_day0 %d g3_day4 %d share %.1f READ %s g0 %d g1 %d g2 %d g3 %d"
              % (name, g3_day0, g3_day4, share, read, int(last["n_g0"]),
                 int(last["n_g1"]), int(last["n_g2"]), int(last["n_g3"])),
              flush=True)
        entry = dict()
        entry["name"] = name
        entry["hz16"] = hz16
        entry["pull"] = pull
        entry["nogate"] = nogate
        entry["g3_day0"] = g3_day0
        entry["g3_day4"] = g3_day4
        entry["share"] = round(share, 1)
        entry["read"] = read
        entry["g0"] = int(last["n_g0"])
        entry["g1"] = int(last["n_g1"])
        entry["g2"] = int(last["n_g2"])
        entry["g3"] = int(last["n_g3"])
        entries.append(entry)
    doc = dict()
    doc["branch"] = a.branch
    doc["days"] = a.days
    doc["cells"] = entries
    with open(os.path.join(a.out, "f5diag.json"), "w") as fh:
        json.dump(doc, fh, indent=1)


if __name__ == "__main__":
    main()
