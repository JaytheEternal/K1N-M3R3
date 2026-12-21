"""Q1 churn check (runs/brain_rework/Q1-churn.md). Offline CPU, today's brain, Step-A settings.
  python -B proofwork/bg_q1.py [--n 2000] [--seed 1]
"""
import argparse

import numpy as np

import bg_common as bc
brain = bc.brain

ap = argparse.ArgumentParser()
ap.add_argument("--n", type=int, default=2000)
ap.add_argument("--seed", type=int, default=1)
a = ap.parse_args()
n, H, NOISE, CONST, SHIFT = a.n, 64, 0, 64, 10
d = bc.felt_slopes()
W = bc.founder_weights(n, a.seed)
B = bc.twin_table(W, H, a.seed, 1)
rng = np.random.default_rng(1000 + a.seed)
A_, T_ = np.arange(n), np.arange(n, 2 * n)
L = B.L
whh = W[:, L["OFF_WHH"]:L["OFF_WOUT"]].view(np.int8).reshape(n, H // 4, H, 4).transpose(0, 1, 3, 2).reshape(n, H, H).astype(np.int64)


def inputs():
    X = np.zeros((n, brain.I), np.int64)
    X[:, 3] = CONST
    for c in (1, 2):
        X[:, c] = rng.choice([-1, 1], n) * bc.sense(rng.choice(d, n), SHIFT)
    return X


# warm 16 steps, then 24 steps logging the loop push and pinning (originals only)
for _ in range(16):
    B.think(A_, inputs())
loop, pinned = [], []
for _ in range(24):
    h = B.HS[A_].astype(np.int64)
    loop.append(np.einsum("nk,nkh->nh", h, whh))
    pinned.append(np.abs(h) == 127)
    B.think(A_, inputs())
loop = np.array(loop) / 512.0          # (24, n, H) in output units
pinned = np.array(pinned)               # (24, n, H)
mean_abs = np.abs(loop.mean(0))
sd_step = loop.std(0)
p0 = pinned[0]
still = pinned.all(0)

# twin trials, keeping each trial (same scheme as bg_common.responses)
B.HS[:] = 0
for _ in range(16):
    B.think(A_, inputs())
trials = 24
diffs, svals, axes = np.zeros((trials, n)), np.zeros((trials, n)), np.zeros(trials, int)
for k in range(trials):
    axis = 1 + (k % 2)
    axes[k] = axis
    B.HS[T_] = B.HS[A_]
    X = inputs()
    s = bc.sense(rng.choice(d, n), SHIFT)
    sg = 1 if (k // 2) % 2 == 0 else -1
    Xp, Xm = X.copy(), X.copy()
    Xp[:, axis] = sg * s
    Xm[:, axis] = -sg * s
    oa = B.think(A_, Xp)[:, axis - 1].astype(np.int64)
    ot = B.think(T_, Xm)[:, axis - 1].astype(np.int64)
    diffs[k] = sg * (oa - ot) / 2.0
    svals[k] = s


def cons(x):
    sd = x.std(0)
    return np.where(sd > 0, np.abs(x.mean(0)) / np.maximum(sd, 1e-9), np.inf)


C_all = cons(diffs)
C_u, C_v = cons(diffs[axes == 1]), cons(diffs[axes == 2])
per_s = np.where(svals > 0, diffs / np.maximum(svals, 1), 0.0)
C_ps = cons(per_s)
med = lambda x: float(np.median(x[np.isfinite(x)]))
print("founders %d, seed %d" % (n, a.seed))
print("C (|mean r| / sd over 24 trials): median %.2f, p25 %.2f, p75 %.2f, share >= 2: %.1f %%, share < 1: %.1f %%" % (
    med(C_all), np.percentile(C_all[np.isfinite(C_all)], 25), np.percentile(C_all[np.isfinite(C_all)], 75),
    100 * (C_all >= 2).mean(), 100 * (C_all < 1).mean()))
print("C per axis: u median %.2f, v median %.2f; C per unit sense: median %.2f" % (med(C_u), med(C_v), med(C_ps)))
print("share of founders with all 24 trials r == 0 (sd 0): %.1f %%" % (100 * (diffs.std(0) == 0).mean()))
print("loop push per neuron: mean |step-mean| %.1f units, mean step-to-step sd %.1f units, share of neurons with sd > |mean|: %.1f %%" % (
    mean_abs.mean(), sd_step.mean(), 100 * (sd_step > mean_abs).mean()))
print("pinned at step 16: %.1f %% of neurons; of those, pinned at ALL 24 steps: %.1f %%" % (
    100 * p0.mean(), 100 * still.sum() / max(p0.sum(), 1)))
