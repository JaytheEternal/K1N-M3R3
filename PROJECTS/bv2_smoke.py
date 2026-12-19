# bv2_smoke.py -- spec BV2 v2 V8 (5) SMOKE CHECK (supports no claim) [N2]: seed 1, hz 0, 1 day, full vs scrambled
# senses, from one brain-era seeded spin-up (V3) at capacity 1M (V5). Reports intake (food), births and deaths per
# guild for both arms. Claude 12/19. Run from gpu/:  python -B ..\PROJECTS\bv2_smoke.py [--out ..\runs\bv2-smoke]
import argparse
import csv
import json
import os
import sys

sys.path.insert(0, os.getcwd())
import bp_detect as bd
import bp_ladder as bl

G = ("g0", "g1", "g2", "g3", "gen")


def sums(path):
    """Column sums of the per-guild F3-lite columns of a track CSV (rows after step 0), plus the last n_alive."""
    with open(path) as fh:
        rows = list(csv.DictReader(fh))
    out = dict()
    for k in ("food_", "births_", "deaths_"):
        for g in G:
            out[k + g] = sum(float(r[k + g]) for r in rows[1:])
    last = rows[-1]
    out["n_alive_end"] = int(float(last["n_alive"]))
    for g in G:
        out["n_%s_end" % g] = int(float(last["n_" + g]))
    out["invalid"] = any(r["invalid"] not in ("0", "False", "") for r in rows)
    return out


def main(out):
    os.makedirs(out, exist_ok=True)
    branch = os.path.join(out, "branch.npz")
    if not os.path.exists(branch):
        print("SPINUP brain-era seeded, seed 1, capacity 1000000", flush=True)
        w, s = bl.seeded_spinup(out, 1000000, 1, brains=True)
        bl.savegame.save(w, branch)
        del w
    res = dict()
    for name, scr in (("full", 0), ("scrambled", 1)):
        print("ARM %s" % name, flush=True)
        w = bd.load(branch)
        w.set_bp_dials(bp_hz16=0, mut_sigma=bl.MUT)
        w.set_brain_scramble(scr)
        bl.track(w, "smoke_" + name, 1, out)
        del w
        res[name] = sums(os.path.join(out, "smoke_%s.csv" % name))
    with open(os.path.join(out, "smoke.json"), "w") as fh:
        json.dump(res, fh, indent=1)
    for k in ("food_", "births_", "deaths_"):
        for name in ("full", "scrambled"):
            print("%-9s %-7s " % (name, k[:-1]) + " ".join("%s %.0f" % (g, res[name][k + g]) for g in G), flush=True)
    for name in ("full", "scrambled"):
        r = res[name]
        print("%-9s end n_alive %d " % (name, r["n_alive_end"]) + " ".join(
            "%s %d" % (g, r["n_%s_end" % g]) for g in G) + " invalid %d" % r["invalid"], flush=True)
    print("BV2 SMOKE DONE (supports no claim)", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join("..", "runs", "bv2-smoke"))
    main(ap.parse_args().out)
