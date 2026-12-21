"""Day-0 random-brain response test (Claude Science consult 2, step 1). CPU only, no world.

Question: among the RANDOM brains a world starts with (gain 0, H64), do any react to the food slope?
The brains are the real founders: CpuBrains(seed).randomize(0..N-1, BRAIN_KEY) = founders 0..N-1 of that seed, so
seed 1's first 5 are Phase C's n0 = 5 founders and the first 25,000 are the n0 = 25k founders.

Per brain, per slope size s: run the brain warm (slot 0 = fresh random -127..127 each step like the world, slots 1/2 =
random +-s), then for T trials copy its memory into a twin, give one +s and the twin -s on ONE axis (all else equal), and
record (out(+s) - out(-s)) / 2 on the matching push output. Mean over trials = the brain's RESPONSE (output units, 127 =
full push). A constant push cancels out (consult 1 point). Noise floor = same procedure with +s on BOTH twins (must be 0
exactly: same input + same memory -> same output; this is the check that can fail).
  python -B proofwork/random_brain_test.py [--n 10000] [--seed 1]
"""
import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gpu"))
import brain                    # noqa: E402
from globe_cpu import BRAIN_KEY  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--n", type=int, default=10000)
ap.add_argument("--seed", type=int, default=1)
ap.add_argument("--H", type=int, default=64)
ap.add_argument("--warm", type=int, default=16)
ap.add_argument("--trials", type=int, default=24)
a = ap.parse_args()
N, I = a.n, brain.I
rng = np.random.default_rng(12345)

B = brain.CpuBrains(a.H, 2 * N, a.seed, gain100=0)
B.randomize(np.arange(N), key=BRAIN_KEY)
B.W[N:] = B.W[:N]                      # twins: same weights
A_, T_ = np.arange(N), np.arange(N, 2 * N)


def inputs(s):
    X = np.zeros((N, I), np.int64)
    X[:, 0] = rng.integers(-127, 128, N)
    X[:, 1] = rng.choice([-s, s], N)
    X[:, 2] = rng.choice([-s, s], N)
    return X


def response(s, axis, same=False):
    """axis 1 -> slot 1 / out 0 (u); axis 2 -> slot 2 / out 1 (v)."""
    B.HS[:] = 0
    for _ in range(a.warm):
        B.think(A_, inputs(s))
    diffs = np.zeros((a.trials, N))
    for k in range(a.trials):
        B.HS[T_] = B.HS[A_]
        X = inputs(s)
        Xp, Xm = X.copy(), X.copy()
        sg = 1 if k % 2 == 0 else -1          # the original alternates +s / -s so its own life stays unbiased
        Xp[:, axis] = sg * s                  # original
        Xm[:, axis] = sg * s if same else -sg * s   # twin
        oa = B.think(A_, Xp)[:, axis - 1].astype(np.int64)
        ot = B.think(T_, Xm)[:, axis - 1].astype(np.int64)
        diffs[k] = sg * (oa - ot) / 2.0       # = (out(+s) - out(-s)) / 2
    return diffs.mean(axis=0), diffs.std(axis=0, ddof=1) / np.sqrt(a.trials)


print(f"# Random-brain response test: seed {a.seed}, H{a.H}, gain 0, {N:,} founders, {a.trials} trials each")
fl, _ = response(32, 1, same=True)
assert np.all(fl == 0), "noise-floor check failed: identical inputs gave different outputs"
print("noise floor (same input to both twins): exactly 0 for every brain -> OK\n")
print("| slope sense s | axis | mean response | share |r| >= 5 | |r| >= 10 | |r| >= 20 | |r| >= 40 | share r > 2 SE (follow) | share r < -2 SE (flee) | first 5 founders (r) |")
print("|---|---|---|---|---|---|---|---|---|---|---|")
for s in (8, 24, 64, 127):   # 24 ~ median real sense (spec-S1 probe: |d| median 22-26k), 127 ~ 99th pct
    for axis, name in ((1, "u"), (2, "v")):
        r, se = response(s, axis)
        sh = lambda c: f"{np.mean(np.abs(r) >= c) * 100:.1f}%"
        fol = np.mean(r > 2 * se + 1e-9) * 100
        fle = np.mean(r < -2 * se - 1e-9) * 100
        f5 = ", ".join(f"{x:+.1f}" for x in r[:5])
        print(f"| {s} | {name} | {r.mean():+.2f} | {sh(5)} | {sh(10)} | {sh(20)} | {sh(40)} | {fol:.1f}% | {fle:.1f}% | {f5} |")
print("\nUnits: output 127 = full push (brain_push 0.25 squares/step); r 10 ~ 8% of full push toward (+) or away (-) from food.")
