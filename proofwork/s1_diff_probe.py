# s1_diff_probe.py - Claude, spec-S1 v2 check 3 DIFFERENTIAL: with today's brains (step 11 of the check-3 world),
# how many alive slots change their outputs when slots 1/2 hold the offline S1 senses vs 0? Run from gpu/.
import os, sys
sys.path.insert(0, os.getcwd())
import numpy as np
import globe_cpu as gc, globe_gpu, brain
q = gc.GlobeParams(N=32, F=4, n0=400, capacity=3000, seed=3, sun_total=4000.0, brains=1, brain_H=16)
g = globe_gpu.GpuGlobe(q)
for _ in range(10):
    g.step()
W0, HS0 = g.brains.get_state()
P = g.get_parts().astype(np.int64)
g.step()
f0 = g.get_field()[0].astype(np.int64)
N = q.N; nbr = g.geom["nbr"].reshape(-1).astype(np.int64)
sq = P[gc.ROW_FACE] * N * N + (P[gc.ROW_PU] >> 16) * N + (P[gc.ROW_PV] >> 16)
al = P[gc.ROW_ALIVE] == 1
sense = lambda d: np.sign(d) * np.minimum(127, np.abs(d) >> 10)
X = np.frombuffer(g.device.queue.read_buffer(g.brains.X), np.int32).reshape(3000, 64).copy()
Xs = X.copy()
Xs[:, 1] = np.where(al, sense(f0[nbr[sq*4]] - f0[nbr[sq*4+1]]), 0)
Xs[:, 2] = np.where(al, sense(f0[nbr[sq*4+2]] - f0[nbr[sq*4+3]]), 0)
a = brain.CpuBrains(16, 3000, 3); a.set_state(W0, HS0); oa = a.think(np.arange(3000), Xs)
b = brain.CpuBrains(16, 3000, 3); b.set_state(W0, HS0); ob = b.think(np.arange(3000), X)
OUT = np.frombuffer(g.device.queue.read_buffer(g.brains.OUT), np.int32).reshape(3000, 8)
print("alive", int(al.sum()), "differ(S1 vs zeroed) alive:", int((al & (oa != ob).any(1)).sum()),
      "| today: CPU(X today) == GPU OUT:", bool((ob == OUT).all()))
