"""Brain gate run (runs/brain_gate/GATE.md). One arm, one seed, 4 days, plain GpuGlobe stepping (no saves).
  python -B proofwork/run_bg.py --arm s1  --seed 1 --noise 16 --const 64 --shift 9   -> runs/brain_gate/s1_s1/
  python -B proofwork/run_bg.py --arm scr --seed 1 ...                                 -> runs/brain_gate/scr_s1/
Writes:
  founders_s<seed>.npy (in runs/brain_gate/, shared by both arms: r_f of every founder, CPU twin test on the t=0 rows)
  <arm>_s<seed>/samples.csv: one row every quarter day (and t = 0)
  <arm>_s<seed>/counts.npz (key 'counts'): living creatures per family, one row per sample
  <arm>_s<seed>/drift.csv: the day-4 direct twin test on 2,000 living brains vs their founders' r_f
"""
import argparse
import csv
import os
import sys
import time

import numpy as np

import bg_common as bc
gc = bc.gc
import globe_gpu   # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--arm", choices=("s1", "scr"), required=True)
ap.add_argument("--seed", type=int, required=True)
ap.add_argument("--noise", type=int, required=True)
ap.add_argument("--const", type=int, required=True)
ap.add_argument("--shift", type=int, required=True)
ap.add_argument("--round", type=int, default=1)
ap.add_argument("--n0", type=int, default=10000)
ap.add_argument("--days", type=float, default=4.0)
ap.add_argument("--sample", type=int, default=2000)
ap.add_argument("--out", default=os.path.normpath(os.path.join(bc.HERE, "..", "runs", "brain_gate")))
a = ap.parse_args()

p = gc.GlobeParams(N=128, F=4, n0=a.n0, capacity=450000, seed=a.seed, sun_total=6000.0, taxis_gain=0.0,
                   brains=1, brain_H=64, brain_gain=0, brain_senses=1 if a.arm == "s1" else 2,
                   brain_noise=a.noise, brain_round=a.round, brain_const=a.const, sense_shift=a.shift)
run_dir = os.path.join(a.out, "%s_s%d" % (a.arm, a.seed))
os.makedirs(run_dir, exist_ok=True)
dsamp = bc.felt_slopes()
w = globe_gpu.GpuGlobe(p)
nbr = np.asarray(w.geom["nbr"], np.int64)
tag = "noise %d const %d shift %d round %d n0 %d" % (a.noise, a.const, a.shift, a.round, a.n0)

# founder responses: from the GPU's own t = 0 rows; deterministic rng -> both arms of a seed get identical r_f
fpath = os.path.join(a.out, "founders_s%d.npy" % a.seed)
ftag = os.path.join(a.out, "founders_s%d.txt" % a.seed)
W0, _ = w.brains.get_rows(np.arange(a.n0))
if os.path.exists(fpath) and open(ftag).read().strip() == tag:
    r_f = np.load(fpath)
else:
    # Step A tested CPU-randomized founders: the GPU's t = 0 brains must be exactly those (check that can fail)
    assert np.array_equal(W0, bc.founder_weights(a.n0, a.seed)), "GPU founders differ from CPU founders"
    B = bc.twin_table(W0, 64, a.seed, a.round)
    rng = np.random.default_rng(1000 + a.seed)
    assert bc.floor_check(B, a.n0, dsamp, a.noise, a.const, a.shift, rng), "twin floor check failed"
    B.HS[:] = 0
    r_f, _ = bc.responses(B, a.n0, dsamp, a.noise, a.const, a.shift, rng)
    np.save(fpath, r_f)
    open(ftag, "w").write(tag + "\n")
sd_f = float(r_f.std())
print("founders s%d: mean r %+.3f sd %.3f, share >= +5 %.1f%%, <= -5 %.1f%%" % (
    a.seed, r_f.mean(), sd_f, 100 * (r_f >= 5).mean(), 100 * (r_f <= -5).mean()), flush=True)

COLS = ["t", "day", "n_alive", "families", "top_family", "top_share", "S", "S_std", "mean_r_weighted", "chemo_index",
        "mean_speed", "max_abs_error"]
Q = p.day_steps // 4
n_samples = int(round(a.days * 4))
counts = np.zeros((n_samples + 1, a.n0), np.int64)


def sample(k, err):
    P = w.get_parts()
    alive = P[gc.ROW_ALIVE] == 1
    fam = w.family()[alive].astype(np.int64)
    c = np.bincount(fam, minlength=a.n0)[:a.n0]
    counts[k] = c
    n = int(c.sum())
    share = c / max(n, 1)
    mw = float((share * r_f).sum())
    S = mw - float(r_f.mean())
    vu = P[gc.ROW_VU, alive].view(np.int32).astype(np.float64)
    vv = P[gc.ROW_VV, alive].view(np.int32).astype(np.float64)
    sq = (P[gc.ROW_FACE, alive].astype(np.int64) * p.N * p.N + (P[gc.ROW_PU, alive].astype(np.int64) >> 16) * p.N
          + (P[gc.ROW_PV, alive].astype(np.int64) >> 16))
    f0 = w.get_field()[0].astype(np.int64)
    du = (f0[nbr[sq, 0]] - f0[nbr[sq, 1]]).astype(np.float64)
    dv = (f0[nbr[sq, 2]] - f0[nbr[sq, 3]]).astype(np.float64)
    vn, gn = np.hypot(vu, vv), np.hypot(du, dv)
    m = (vn > 0) & (gn > 0)
    chemo = float(((vu * du + vv * dv)[m] / (vn[m] * gn[m])).mean()) if m.any() else 0.0
    top = int(c.argmax())
    row = [w.t, w.t / p.day_steps, n, int((c > 0).sum()), top, float(share[top]), S, S / sd_f if sd_f else 0.0, mw,
           chemo, float(vn.mean() / 65536.0) if n else 0.0, err]
    return row, (alive, du, dv)


t0 = time.time()
err = 0
with open(os.path.join(run_dir, "samples.csv"), "w", newline="") as fh:
    cw = csv.writer(fh)
    cw.writerow(COLS)
    row, _ = sample(0, 0)
    cw.writerow(row)
    for k in range(1, n_samples + 1):
        for _ in range(Q):
            L = w.step()
            err = max(err, abs(int(L["error"])))
        row, extra = sample(k, err)
        cw.writerow(row)
        fh.flush()
        print("%s_s%d day %.2f alive %d fams %d top %.3f S %+.3f chemo %+.4f err %d" % (
            a.arm, a.seed, row[1], row[2], row[3], row[5], row[6], row[9], err), flush=True)
        if row[2] == 0:
            print("RUN DIED OUT", flush=True)
            break
np.savez_compressed(os.path.join(run_dir, "counts.npz"), counts=counts)   # mostly zeros: ~50x smaller

# day-end drift check: direct twin test on sampled living brains vs their founders
alive, du, dv = extra
slots = np.flatnonzero(alive)
rng = np.random.default_rng(5000 + a.seed)
pick = rng.choice(slots, min(a.sample, slots.size), replace=False) if slots.size else slots
fam_all = w.family()
Wd, _ = w.brains.get_rows(pick)
B = bc.twin_table(Wd, 64, a.seed, a.round)
r_d, loud = bc.responses(B, pick.size, dsamp, a.noise, a.const, a.shift, np.random.default_rng(9000 + a.seed))
rf_of = r_f[fam_all[pick].astype(np.int64)]
own = np.abs(np.concatenate([du, dv])).astype(np.int64)
q = np.percentile(own, [50, 90, 99]) if own.size else [0, 0, 0]
with open(os.path.join(run_dir, "drift.csv"), "w", newline="") as fh:
    cw = csv.writer(fh)
    cw.writerow(["n", "mean_r_direct", "mean_r_founder", "mean_drift", "mean_abs_drift", "corr", "loudness",
                 "felt_p50", "felt_p90", "felt_p99", "seconds", "settings"])
    corr = float(np.corrcoef(r_d, rf_of)[0, 1]) if pick.size > 2 else 0.0
    cw.writerow([pick.size, float(r_d.mean()), float(rf_of.mean()), float((r_d - rf_of).mean()),
                 float(np.abs(r_d - rf_of).mean()), corr, float(loud.mean()), int(q[0]), int(q[1]), int(q[2]),
                 int(time.time() - t0), tag])
print("BG RUN %s_s%d DONE step %d in %.0f s, ledger err %d, drift mean %+.3f corr %.2f -> %s" % (
    a.arm, a.seed, w.t, time.time() - t0, err, float((r_d - rf_of).mean()), corr, run_dir), flush=True)
