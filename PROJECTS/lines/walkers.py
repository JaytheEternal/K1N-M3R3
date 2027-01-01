# walkers.py -- a toy on the real globe: walkers with one fixed steady push in the face's own axes, no food, no births, no deaths.
# Arm A is the sim's way (the push is not turned at an edge). Arm B turns the push with the edge, as the sim already does for speed.
# python -B PROJECTS/lines/walkers.py SAVE.kin     (the save only supplies the families' usual headings and the movement numbers)
import sys

import numpy as np

from lines import gg, read

d = read(sys.argv[1])
p, N, L = d["p"], d["p"].N, d["p"].N << 16
EM = gg.build_edge_map()
x, y = d["pu"] >> 16, d["pv"] >> 16
inner = np.minimum(np.minimum(x, N - 1 - x), np.minimum(y, N - 1 - y)) >= 10
with np.load(sys.argv[1]) as z:
    _, fam = np.unique(z["fam"], return_inverse=True)
k = np.bincount(fam[inner], minlength=fam.max() + 1)
h = np.stack([np.bincount(fam[inner], d[c][inner], k.size) for c in ("vu", "vv")], 1) / np.maximum(k, 1)[:, None]
rng = np.random.default_rng(1)
n = 200000
pick = rng.choice(fam[k[fam] >= 30], n)
damp = p.vd16 / 65536
area = None
g = gg.build_geom(N)
a = (g["area"] / g["area"].mean()).reshape(6, N, N)
for arm in ("A push kept in face axes", "B push turned with the edge"):
    rng = np.random.default_rng(2)
    f = rng.integers(0, 6, n)
    pu, pv = rng.integers(0, L, n), rng.integers(0, L, n)
    push = np.rint(h[pick] * (1 - damp)).astype(np.int64)
    v = np.zeros((n, 2), np.int64)
    for t in range(456):
        v = (v * damp).astype(np.int64) + push + (rng.normal(0, p.n16, (n, 2))).astype(np.int64)
        sp = np.hypot(v[:, 0], v[:, 1])
        v = np.where((sp > p.vmax16)[:, None], v * (p.vmax16 / np.maximum(sp, 1))[:, None], v).astype(np.int64)
        f2, pu2, pv2, vu, vv = gg.cross(EM, f, pu + v[:, 0], pv + v[:, 1], v[:, 0], v[:, 1], L)
        if arm[0] == "B":
            _, _, _, qu, qv = gg.cross(EM, f, pu + v[:, 0], pv + v[:, 1], push[:, 0], push[:, 1], L)
            push = np.stack([qu, qv], 1)
        f, pu, pv, v = f2, pu2, pv2, np.stack([vu, vv], 1)
    c = np.bincount((f * N + (pu >> 16)) * N + (pv >> 16), minlength=6 * N * N).reshape(6, N, N) / a
    res = {0: [0, 0], 90: [0, 0], 180: [0, 0]}
    for ff in range(6):
        for s in range(4):
            st = lambda q: [c[ff, N - 1 - q, :], c[ff, q, :], c[ff, :, N - 1 - q], c[ff, :, q]][s]
            r = res[{1: 0, 0: 90, -1: 180}[int(EM[ff, s, 3])]]
            r[0] += (st(0) + st(1)).sum() / 2
            r[1] += sum(st(q).sum() for q in (10, 11, 12, 13)) / 4
    print("%-30s crowding at edges that turn" % arm, "  ".join("%d: %.2f" % (q, r[0] / r[1]) for q, r in res.items()))
