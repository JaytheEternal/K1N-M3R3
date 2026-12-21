"""Full-start brain gate run (runs/brain_gate_full/GATE.md). One arm, one seed, 4 days, GPU stepping only.
The founder quiz (r_f) is NOT done here: bgf_founders.py does it after the runs, for families alive at day 4 only.
  python -B proofwork/run_bgf.py --arm s1  --seed 1   -> runs/brain_gate_full/s1_s1/
Writes in <arm>_s<seed>/:
  samples.csv  one row every quarter day (and t = 0), no S columns (the analyzer adds S from counts + r_f)
  counts.npz   key 'counts' (int32, samples x n0): living creatures per family
  drift.npz    day-4 direct twin test: picked slots, their family ids, r_direct, loudness
"""
import argparse
import csv
import os
import time

import numpy as np

import bg_common as bc
gc = bc.gc
import globe_gpu   # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--arm", choices=("s1", "scr"), required=True)
ap.add_argument("--seed", type=int, required=True)
ap.add_argument("--noise", type=int, default=0)
ap.add_argument("--const", type=int, default=64)
ap.add_argument("--shift", type=int, default=10)
ap.add_argument("--round", type=int, default=1)
ap.add_argument("--n0", type=int, default=300000)
ap.add_argument("--days", type=float, default=4.0)
ap.add_argument("--sample", type=int, default=2000)
ap.add_argument("--out", default=os.path.normpath(os.path.join(bc.HERE, "..", "runs", "brain_gate_full")))
a = ap.parse_args()

p = gc.GlobeParams(N=128, F=4, n0=a.n0, capacity=450000, seed=a.seed, sun_total=6000.0, taxis_gain=0.0,
                   brains=1, brain_H=64, brain_gain=0, brain_senses=1 if a.arm == "s1" else 2,
                   brain_noise=a.noise, brain_round=a.round, brain_const=a.const, sense_shift=a.shift)
run_dir = os.path.join(a.out, "%s_s%d" % (a.arm, a.seed))
os.makedirs(run_dir, exist_ok=True)
tag = "noise %d const %d shift %d round %d n0 %d" % (a.noise, a.const, a.shift, a.round, a.n0)
t0 = time.time()
w = globe_gpu.GpuGlobe(p)
nbr = np.asarray(w.geom["nbr"], np.int64)

# GPU founders must be the CPU founders the quiz will rebuild (check that can fail), on slots spread over all n0
chk = np.sort(np.random.default_rng(31 + a.seed).choice(a.n0, min(2000, a.n0), replace=False))
W0, _ = w.brains.get_rows(chk)
assert np.array_equal(W0, bc.founder_rows(chk, a.seed)), "GPU founders differ from CPU founders"
del W0
print("%s_s%d founders checked (2,000 slots, GPU == CPU), %s, %.0f s" % (a.arm, a.seed, tag, time.time() - t0), flush=True)

COLS = ["t", "day", "n_alive", "families", "top_family", "top_share", "chemo_index", "mean_speed", "max_abs_error"]
Q = p.day_steps // 4
n_samples = int(round(a.days * 4))
counts = np.zeros((n_samples + 1, a.n0), np.int32)


def sample(k, err):
    P = w.get_parts()
    alive = P[gc.ROW_ALIVE] == 1
    fam = w.family()[alive].astype(np.int64)
    c = np.bincount(fam, minlength=a.n0)[:a.n0]
    counts[k] = c
    n = int(c.sum())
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
    row = [w.t, w.t / p.day_steps, n, int((c > 0).sum()), top, float(c[top] / max(n, 1)), chemo,
           float(vn.mean() / 65536.0) if n else 0.0, err]
    return row, (alive, du, dv)


err = 0
with open(os.path.join(run_dir, "samples.csv"), "w", newline="") as fh:
    cw = csv.writer(fh)
    cw.writerow(COLS)
    row, extra = sample(0, 0)
    cw.writerow(row)
    for k in range(1, n_samples + 1):
        for _ in range(Q):
            L = w.step()
            err = max(err, abs(int(L["error"])))
        row, extra = sample(k, err)
        cw.writerow(row)
        fh.flush()
        print("%s_s%d day %.2f alive %d fams %d top %.4f chemo %+.4f err %d  %.0f s" % (
            a.arm, a.seed, row[1], row[2], row[3], row[5], row[6], err, time.time() - t0), flush=True)
        if row[2] == 0:
            print("RUN DIED OUT", flush=True)
            break
np.savez_compressed(os.path.join(run_dir, "counts.npz"), counts=counts[:k + 1])

# day-end drift sample: direct twin test of living brains (r_f of their founders is joined in by the analyzer)
alive, du, dv = extra
slots = np.flatnonzero(alive)
rng = np.random.default_rng(5000 + a.seed)
pick = np.sort(rng.choice(slots, min(a.sample, slots.size), replace=False)) if slots.size else slots
fam_pick = w.family()[pick].astype(np.int64)
Wd, _ = w.brains.get_rows(pick)
dsamp = bc.felt_slopes()
B = bc.twin_table(Wd, 64, a.seed, a.round)
r_d, loud = bc.responses(B, pick.size, dsamp, a.noise, a.const, a.shift, np.random.default_rng(9000 + a.seed))
own = np.abs(np.concatenate([du, dv])).astype(np.int64)
q = np.percentile(own, [50, 90, 99]) if own.size else np.zeros(3)
np.savez(os.path.join(run_dir, "drift.npz"), pick=pick, fam=fam_pick, r_direct=r_d, loud=loud, felt=q,
         seconds=time.time() - t0, settings=tag)
print("BGF RUN %s_s%d DONE step %d in %.0f s, ledger err %d, families day %.2f: %d -> %s" % (
    a.arm, a.seed, w.t, time.time() - t0, err, row[1], row[3], run_dir), flush=True)
