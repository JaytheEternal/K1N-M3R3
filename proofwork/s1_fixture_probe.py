# s1_fixture_probe.py - Claude, spec-S1 v2 check: does the check-2 world (25 steps) contain every fixture the proof
# demands? Uses TODAY's code (S0); the senses are computed offline exactly as spec section E2 says.
# Run from gpu/: python -B ../proofwork/s1_fixture_probe.py
import os, sys
sys.path.insert(0, os.getcwd())
import numpy as np
import globe_cpu as gc
import globe_gpu

q = gc.GlobeParams(N=32, F=4, n0=400, capacity=3000, seed=3, sun_total=4000.0, brains=1, brain_H=16)
g = globe_gpu.GpuGlobe(q)
N, cap = q.N, q.capacity
nbr = g.geom["nbr"].reshape(-1).astype(np.int64)


def sense(d):
    return np.sign(d) * np.minimum(127, np.abs(d) >> 10)


c = dict(pos1=0, neg1=0, pos2=0, neg2=0, edge=0, smallneg=0, mid=0, dead_nz=0, alive=0, cap_hits=0)
for step in range(25):
    P = g.get_parts().astype(np.int64)
    g.step()
    f0 = g.get_field()[0].astype(np.int64)
    pu, pv, face = P[gc.ROW_PU] >> 16, P[gc.ROW_PV] >> 16, P[gc.ROW_FACE]
    sq = face * N * N + pu * N + pv
    du = f0[nbr[sq * 4 + 0]] - f0[nbr[sq * 4 + 1]]
    dv = f0[nbr[sq * 4 + 2]] - f0[nbr[sq * 4 + 3]]
    al = P[gc.ROW_ALIVE] == 1
    s1, s2 = sense(du), sense(dv)
    c["alive"] += int(al.sum())
    c["pos1"] += int((s1[al] > 0).sum()); c["neg1"] += int((s1[al] < 0).sum())
    c["pos2"] += int((s2[al] > 0).sum()); c["neg2"] += int((s2[al] < 0).sum())
    c["edge"] += int((al & ((pu == 0) | (pu == N - 1) | (pv == 0) | (pv == N - 1))).sum())
    for d in (du, dv):
        c["smallneg"] += int((al & (d >= -1023) & (d <= -1)).sum())
        c["mid"] += int((al & (np.abs(d) >= 512) & (np.abs(d) <= 65023)).sum())
        c["cap_hits"] += int((al & (np.abs(d) >= 130048)).sum())
    c["dead_nz"] += int((~al & ((s1 != 0) | (s2 != 0))).sum())
print(c)
print("median |du| alive last step:", int(np.median(np.abs(du[al]))))
