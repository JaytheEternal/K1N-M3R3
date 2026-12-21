"""Competition test + mechanism check + gentler smell gains (Owner OK 12/13 3:41 AM, docket items 1-3). No-brain Owner world
(N128, F4, sun 6000, capacity 450,000), one sim year, plain GpuGlobe stepping (no saves). Writes runs/<name>/days.csv:
one row per sim day = sums over the day's steps of sun_in, decay_out, metabolism_out, absorbed (gross, all channels),
births, deaths, + creature-steps, crowd stats at day end, and (compete mode) followers alive at day end.
  python -B proofwork/run_ct.py --mode compete --follow 5 --seed 1   -> runs/ct_f5_s1/  (n0 1000, taxis 0.5, spec CT1)
  python -B proofwork/run_ct.py --mode world --taxis 0.25 --seed 1   -> runs/tg25_s1/   (n0 5, everyone follows)
"""
import argparse
import csv
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "gpu"))
import globe_cpu as gc   # noqa: E402
import globe_gpu         # noqa: E402

COLS = ["day", "t", "n_alive", "creature_steps", "sun_in", "decay_out", "metabolism_out", "absorbed", "births", "deaths",
        "max_abs_error", "crowd_squares", "max_on_square", "followers", "families"]

ap = argparse.ArgumentParser()
ap.add_argument("--mode", choices=("compete", "world"), required=True)
ap.add_argument("--follow", type=int, default=0)
ap.add_argument("--taxis", type=float, default=0.5)
ap.add_argument("--seed", type=int, default=1)
ap.add_argument("--n0", type=int, default=0)
ap.add_argument("--days", type=int, default=0, help="stop after this many days (smoke test); default one year")
a = ap.parse_args()
n0 = a.n0 if a.n0 else (1000 if a.mode == "compete" else 5)
p = gc.GlobeParams(N=128, F=4, n0=n0, capacity=450000, seed=a.seed, sun_total=6000.0, brains=0, taxis_gain=a.taxis)
w = globe_gpu.GpuGlobe(p)
if a.mode == "compete":
    w.set_follow(a.follow)
    name = f"ct_f{a.follow}_s{a.seed}"
else:
    name = f"tg{int(round(a.taxis * 100))}_s{a.seed}"
out = os.path.normpath(os.path.join(HERE, "..", "runs", name))
os.makedirs(out, exist_ok=True)
t0 = time.time()
acc = dict.fromkeys(COLS[3:11], 0)
with open(os.path.join(out, "days.csv"), "w", newline="") as fh,         open(os.path.join(out, "early.csv"), "w", newline="") as fe:
    early = csv.writer(fe)
    early.writerow(["t", "n_alive", "followers"])
    cw = csv.writer(fh)
    cw.writerow(COLS)
    for day in range(1, (a.days if a.days else p.year_days) + 1):
        for _ in range(p.day_steps):
            L = w.step()
            acc["creature_steps"] += int(L["n_alive"])
            for k, lk in (("sun_in", "sun_in"), ("decay_out", "decay_out"), ("metabolism_out", "metabolism_out"),
                          ("absorbed", "absorbed"), ("births", "births"), ("deaths", "deaths")):
                acc[k] += int(L[lk])
            acc["max_abs_error"] = max(acc["max_abs_error"], abs(int(L["error"])))
            if day == 1 and w.t % 100 == 0:   # the fill phase: share every 100 steps on day 1 -> early.csv
                fa = w.family()[w.get_parts()[gc.ROW_ALIVE] == 1]
                early.writerow([w.t, int(fa.size), int(((fa % 10) < a.follow).sum()) if a.mode == "compete" else -1])
        P = w.get_parts()
        alive = P[gc.ROW_ALIVE] == 1
        n = int(alive.sum())
        sq = (P[gc.ROW_FACE, alive].astype(np.int64) * p.N * p.N + (P[gc.ROW_PU, alive].astype(np.int64) >> 16) * p.N
              + (P[gc.ROW_PV, alive].astype(np.int64) >> 16))
        cnt = np.bincount(sq, minlength=p.S) if n else np.zeros(1, np.int64)
        fam = w.family()[alive]
        fol = int(((fam % 10) < a.follow).sum()) if a.mode == "compete" else -1
        cw.writerow([day, w.t, n] + [acc[k] for k in COLS[3:11]]
                    + [int((cnt >= 100).sum()), int(cnt.max()), fol, int(np.unique(fam).size)])
        fh.flush()
        print(f"{name} day {day} alive {n} followers {fol} err {acc['max_abs_error']}", flush=True)
        acc = dict.fromkeys(COLS[3:11], 0)
print(f"CT RUN {name} DONE step {w.t} in {time.time() - t0:.0f} s -> {out}")
