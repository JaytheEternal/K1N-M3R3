# bp_walk.py -- consult 23 persistence test: does a blind walk with a FIXED heading keep consumers where a walk with
# a FRESH heading every step does not? The brains still think (scrambled senses) and gate the split; only the push is
# replaced (GpuGlobe.set_brain_walk). Day-0 worlds = the F5 saves.
# Run: python -B bp_walk.py --branch ../runs/f5-s1/branch.npz --out ../runs/walk-s1 [--days 4] [--cells a,b] [--measure]
# Push sizes: q = the brain push's measured mean |push| over the first row (179 steps, hz 0, scrambled), all creatures.
#   persist  fixed heading, size q             (registered arm A)
#   noise    fresh heading, size q             (registered arm B: same push size)
#   drift    fixed heading, size steady        (added control: only the part of the brain push that never turns; steady =
#            sqrt(mean dot product of a creature's pushes 50+ steps apart))
#   noisec   fresh heading, size 4.359 q       (added control: same mean speed^2, so the same movement cost, as persist;
#            a push that never turns adds q / (1 - d) of speed, a fresh one q / sqrt(1 - d^2), damping d = 0.9)
import argparse
import csv
import json
import math
import os

import numpy as np

import bp_detect as bd
import bp_ladder
import globe_cpu as gc

CELLS = [("persist_hz0", 0, "persist"), ("noise_hz0", 0, "noise"),
         ("persist_hz4", 16384, "persist"), ("noise_hz4", 16384, "noise"),
         ("noisec_hz0", 0, "noisec"), ("drift_hz0", 0, "drift"),
         ("noisec_hz4", 16384, "noisec"), ("drift_hz4", 16384, "drift")]
LAGS = (1, 2, 5, 10, 20, 50, 100, 150)


def measure(branch, steps=179):
    """Mean |push| (1/65536 square per step) of the scrambled brains, and how long a push keeps its direction."""
    w = bd.load(branch)
    w.set_bp_dials(bp_hz16=0, mut_sigma=bp_ladder.MUT)
    w.set_brain_scramble(1)
    P = w.get_parts()
    lab = np.full(w.p.capacity, -1)
    alive0 = np.flatnonzero(P[gc.ROW_ALIVE] == 1)
    lab[alive0] = bd.guild_label(P, alive0)
    same = np.zeros(w.p.capacity, bool)
    same[alive0] = True                # slots that hold the same creature all along
    tot = n = 0.0
    sq = 0.0
    dirs = []
    push = []
    for _ in range(steps):
        alive = w.get_parts()[gc.ROW_ALIVE] == 1   # who thinks this step
        r = w.step()
        assert r["error"] == 0 and not r["overflow"]
        o = w.last_outputs()[:, :2].astype(np.float64) * w.p.push_q
        m = np.hypot(o[:, 0], o[:, 1])
        tot += m[alive].sum()
        sq += (m[alive] ** 2).sum()
        n += alive.sum()
        same &= alive
        lb = bp_ladder.birth_pairs(w, r["births"])
        if len(lb):
            same[lb[:, 0]] = False
        with np.errstate(invalid="ignore", divide="ignore"):
            push.append(o.astype(np.float32)[alive0])
            dirs.append((o / m[:, None]).astype(np.float32)[alive0])
    keep = same[alive0]
    D = np.nan_to_num(np.stack(dirs)[:, keep])
    ac = dict((str(k), round(float((D[k:] * D[:-k]).sum(axis=2).mean()), 4)) for k in LAGS)
    O = np.stack(push)[:, keep]
    steady = math.sqrt(max(0.0, float((O[50:] * O[:-50]).sum(axis=2).mean(dtype=np.float64))))
    per = dict()
    for g in range(5):
        s = lab[alive0][keep] == g
        if s.any():
            per[str(g)] = round(float((D[50:, s] * D[:-50, s]).sum(axis=2).mean()), 4)
    return dict(q=int(round(tot / n)), rms=round(math.sqrt(sq / n), 1), steady=int(round(steady)), steps=steps, creatures=int(keep.sum()),
                heading_autocorr=ac, heading_autocorr_lag50_per_guild=per)


def sizes(doc, damp):
    q = doc["q"]
    return dict(persist=(1, q), drift=(1, doc["steady"]), noise=(2, q), noisec=(2, int(round(q * math.sqrt(1 - damp ** 2) / (1 - damp)))))


def read(share):
    return "RETAINED" if share >= 12 else "LOST" if share <= 5 else "AMBIGUOUS"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--branch", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--days", type=float, default=4)
    ap.add_argument("--cells", default=None)
    ap.add_argument("--measure", action="store_true", help="only measure the brain push")
    a = ap.parse_args()
    want = None if a.cells is None else [c.strip() for c in a.cells.split(",") if c.strip()]
    bad = [c for c in (want or []) if c not in [x[0] for x in CELLS]]
    if bad:
        ap.error("unknown cells " + ",".join(bad))
    os.makedirs(a.out, exist_ok=True)
    mfile = os.path.join(a.out, "push.json")
    if not os.path.exists(mfile):
        doc = measure(a.branch)
        with open(mfile, "w") as fh:
            json.dump(doc, fh, indent=1)
    with open(mfile) as fh:
        doc = json.load(fh)
    print("PUSH", json.dumps(doc), flush=True)
    if a.measure:
        return
    for name, hz16, arm in CELLS:
        if want is not None and name not in want:
            continue
        w = bd.load(a.branch)
        w.set_bp_dials(bp_hz16=hz16, mut_sigma=bp_ladder.MUT)
        w.set_brain_scramble(1)
        mode, q = sizes(doc, w.p.v_damp)[arm]
        w.set_brain_walk(mode, q)
        bp_ladder.track(w, name, a.days, a.out)
        del w
        with open(os.path.join(a.out, name + ".csv"), newline="") as fh:
            rows = list(csv.DictReader(fh))
        first, last = rows[0], rows[-1]
        share = round(100.0 * int(last["n_g3"]) / int(first["n_g3"]), 1)
        out = dict(name=name, hz16=hz16, mode=mode, q=q, share=share, read=read(share), invalid=int(last["invalid"]),
                   g3_day0=int(first["n_g3"]), spd2_g3_row1=float(rows[1]["spd2_g3"]), spd_g3_row1=float(rows[1]["spd_g3"]),
                   **dict((g, int(last["n_" + g])) for g in ("g0", "g1", "g2", "g3")))
        with open(os.path.join(a.out, name + ".json"), "w") as fh:
            json.dump(out, fh, indent=1)
        print("CELL", json.dumps(out), flush=True)


if __name__ == "__main__":
    main()
