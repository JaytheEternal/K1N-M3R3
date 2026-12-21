"""Probe for spec LS1 family world W (before the proof job): births, slot reuse across families, lineages.
Uses TODAY's code only: brain_rate16 = 0 makes a child's brain an exact copy, so a slot's family = which founder brain
it carries (the same oracle test_f1_oracle will use). Also times a LIST read per step on the Owner world (F1 cost).
  python -B proofwork/ls1_family_probe.py   (from the worktree root)
"""
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gpu"))
import globe_cpu as gc  # noqa: E402
import globe_gpu        # noqa: E402

q = gc.GlobeParams(N=16, F=4, n0=50, capacity=20000, seed=7, sun_total=300.0, brains=1, brain_H=16, brain_rate16=0)
g = globe_gpu.GpuGlobe(q)
g.reset()
B0 = g.brains.get_rows(np.arange(50))[0]
key = {B0[k].tobytes(): k for k in range(50)}
print("distinct founder brains:", len(key), "of 50")
last = {}               # slot -> family of its last creature
reuse_diff = 0
births = 0
gens_ok = False
for s in range(200):
    L = g.step()
    births += int(L["births"])
    P = g.get_parts()
    alive = np.flatnonzero(P[gc.ROW_ALIVE] == 1)
    W = g.brains.get_rows(alive)[0]
    fam = np.array([key.get(W[i].tobytes(), -1) for i in range(alive.size)])
    assert (fam >= 0).all(), "a brain matches no founder (rate 0 should copy exactly)"
    for j, f in zip(alive.tolist(), fam.tolist()):
        if j in last and last[j] != f:
            reuse_diff += 1
        last[j] = f
    if s + 1 in (25, 50, 100, 150, 200):
        print(f"t={g.t:4d} alive={alive.size:5d} births so far={births:6d} lineages={len(set(fam.tolist())):3d} "
              f"slots re-used by another family so far={reuse_diff}")

# F1 cost: one LIST read per step on the Owner world (H64, n0 5, a day in)
p2 = gc.GlobeParams(N=128, F=4, n0=5, capacity=450000, seed=1, sun_total=6000.0, brains=1, brain_H=64)
w = globe_gpu.GpuGlobe(p2)
w.reset()
for _ in range(600):
    w.step()
t0 = time.time(); nb = 0
for _ in range(200):
    nb += int(w.step()["births"])
t1 = time.time()
for _ in range(200):
    b = int(w.step()["births"])
    if b:
        w.brains.listed_children(b)
t2 = time.time()
print(f"Owner world t={w.t}: {200 / (t1 - t0):.1f} steps/s plain, {200 / (t2 - t1):.1f} steps/s with a LIST read "
      f"(~{nb / 200:.0f} births/step)")
