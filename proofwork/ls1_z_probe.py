"""LS1 probe (12/13, after coding): world Z blocked births + smoke check of family IDs on world W.
  python -B proofwork/ls1_z_probe.py   (from the worktree root)"""
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gpu"))
import globe_cpu as gc  # noqa: E402
import globe_gpu        # noqa: E402

t0 = time.time()
# smoke: world W, family IDs vs the exact-copy brain oracle
q = gc.GlobeParams(N=16, F=4, n0=50, capacity=20000, seed=7, sun_total=300.0, brains=1, brain_H=16, brain_rate16=0)
g = globe_gpu.GpuGlobe(q)
fam = g.family()
print("reset ok:", bool((fam[:50] == np.arange(50)).all() and (fam[50:] == globe_gpu.NO_FAMILY).all()))
B0 = g.brains.get_rows(np.arange(50))[0]
bad = 0
for s in range(200):
    L = g.step()
    assert L["births"] == min(L["n_split"], L["n_free"]), L
    if (s + 1) % 50 == 0:
        P = g.get_parts(); al = np.flatnonzero(P[gc.ROW_ALIVE] == 1)
        f = g.family()[al]; W = g.brains.get_rows(al)[0]
        bad += int((W != B0[f]).any(axis=1).sum())
print("W oracle mismatches over 4 checks:", bad)
# world Z: capacity 2,000
z = globe_gpu.GpuGlobe(gc.GlobeParams(N=16, F=4, n0=50, capacity=2000, seed=7, sun_total=300.0, brains=1,
                                      brain_H=16, brain_rate16=0))
blk = []
for s in range(200):
    L = z.step()
    blk.append(max(0, L["n_split"] - L["n_free"]))
blk = np.array(blk)
for a, b in ((0, 25), (25, 50), (50, 100), (100, 200)):
    print(f"Z steps {a + 1}-{b}: blocked {int(blk[a:b].sum())}, steps with any {int((blk[a:b] > 0).sum())}")
print(f"Z first blocked step {int(np.argmax(blk > 0)) + 1 if blk.any() else None}, alive at 200 {z.n_alive()}, "
      f"lineages {np.unique(z.family()[z.get_parts()[gc.ROW_ALIVE] == 1]).size}; {time.time() - t0:.0f} s")
