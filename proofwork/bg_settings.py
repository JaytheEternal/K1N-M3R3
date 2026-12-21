"""Brain gate Step A (runs/brain_gate/GATE.md): pick LS1 settings on the CPU. Writes runs/brain_gate/step_a.md + .csv.
  python -B proofwork/bg_settings.py [--n 10000]
"""
import argparse
import csv
import itertools
import os
import time

import numpy as np

import bg_common as bc

ap = argparse.ArgumentParser()
ap.add_argument("--n", type=int, default=10000)
ap.add_argument("--seed", type=int, default=1)
ap.add_argument("--only-default", action="store_true", help="time one combination and exit")
a = ap.parse_args()
OUT = os.path.normpath(os.path.join(bc.HERE, "..", "runs", "brain_gate"))
os.makedirs(OUT, exist_ok=True)

d = bc.felt_slopes()
q = np.percentile(d, [50, 90, 99])
print("felt slopes: %d samples, p50 %d p90 %d p99 %d, flat (< 1024) %.1f%%" % (d.size, q[0], q[1], q[2], 100 * (d < 1024).mean()))
W = bc.founder_weights(a.n, a.seed)


def run(noise, const, shift, rnd):
    rng = np.random.default_rng(777)
    B = bc.twin_table(W, 64, a.seed, rnd)
    assert bc.floor_check(B, a.n, d, noise, const, shift, rng), "twin floor check failed"
    B.HS[:] = 0
    r, loud = bc.responses(B, a.n, d, noise, const, shift, rng)
    sat = float((d >> shift >= 127).mean())
    return dict(noise=noise, const=const, shift=shift, round=rnd, score3=float((np.abs(r) >= 3).mean()),
                score5=float((np.abs(r) >= 5).mean()), mean_abs_r=float(np.abs(r).mean()), mean_r=float(r.mean()),
                loud=float(loud.mean()), sat=sat)


t0 = time.time()
base = run(127, 0, 10, 0)
print("today's defaults: %s  (%.0f s)" % (base, time.time() - t0))
if a.only_default:
    raise SystemExit
rows = [base]
for noise, const, shift in itertools.product((127, 64, 32, 16, 0), (0, 64), (10, 9, 8)):
    rows.append(run(noise, const, shift, 1))
    print(rows[-1], flush=True)
for r in rows:
    r["ok_loud"] = r["loud"] <= base["loud"]
    r["ok_sat"] = r["sat"] <= 0.10
ok = sorted([r for r in rows[1:] if r["ok_loud"] and r["ok_sat"]], key=lambda r: -r["score3"])
pick = None
if ok:
    top = ok[0]["score3"]
    near = [r for r in ok if top - r["score3"] <= 0.01]
    pick = next((r for r in near if r["const"] == 64), near[0])
with open(os.path.join(OUT, "step_a.csv"), "w", newline="") as fh:
    cw = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
    cw.writeheader()
    cw.writerows(rows)
with open(os.path.join(OUT, "step_a.md"), "w", encoding="utf-8") as fh:
    fh.write("# Brain gate Step A (%d founders of seed %d, H64, gain 0; felt slopes from Phase C S1-H64 day 4, %d samples, "
             "p50 %d / p90 %d / p99 %d)\n\n" % (a.n, a.seed, d.size, q[0], q[1], q[2]))
    fh.write("| noise | const | shift | round | share abs r >= 3 | >= 5 | mean abs r | mean r | loudness | saturated | limits ok |\n")
    fh.write("|---|---|---|---|---|---|---|---|---|---|---|\n")
    for r in rows:
        fh.write("| %d | %d | %d | %d | %.1f%% | %.1f%% | %.2f | %+.2f | %.1f | %.1f%% | %s |\n" % (
            r["noise"], r["const"], r["shift"], r["round"], 100 * r["score3"], 100 * r["score5"], r["mean_abs_r"],
            r["mean_r"], r["loud"], 100 * r["sat"], "yes" if (r["ok_loud"] and r["ok_sat"]) else
            ("loud" if not r["ok_loud"] else "") + (" sat" if not r["ok_sat"] else "")))
    fh.write("\nFirst row = today's defaults (round 0), the loudness limit. PICK: %s\n" % (pick,))
    if len(ok) > 1:
        fh.write("Runner-up: %s\n" % ([r for r in ok if r is not pick][0],))
print("PICK", pick, "in %.0f s" % (time.time() - t0))
