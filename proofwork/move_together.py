# move_together.py -- do neighbours move the same way? From two close-up recordings (every step of 240). Reads only.
# Usage: python -B proofwork/move_together.py A-close.bin B-close.bin
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gpu"))
import numpy as np
import closeup

LAG, NEAR = 20, 1.0   # displacement over 20 steps; neighbours within one square
WAY = ("waste", "grass", "plains", "own waste", "everything")
for path in sys.argv[1:]:
    L, hd = list(closeup.looks(path)), closeup.head(path)
    cap = 1 + max(int(r[1].max()) for r in L)
    got = {k: [] for k in range(5)}
    for s in range(0, len(L) - LAG, LAG):
        a, b = L[s], L[s + LAG]
        at = np.full(cap, -1)
        at[b[1]] = np.arange(b[1].size)
        j = at[a[1]]
        ok = j >= 0
        P = np.stack([a[2], a[3]], 1)[ok] / 256.0
        D = np.stack([b[2], b[3]], 1)[j[ok]] / 256.0 - P
        way, slot = a[4][ok], a[1][ok]
        fine = np.hypot(*D.T) < 6      # a slot used again by a newborn elsewhere is not a move
        P, D, way, slot = P[fine], D[fine], way[fine], slot[fine]
        comp = np.full(cap, -1)
        comp[slot] = np.arange(slot.size)
        mate = np.zeros((slot.size, slot.size), bool)
        if len(a) > 5 and a[5].size:   # same body inside the window: spread along the bonds
            root = np.arange(a[1].size)
            for _ in range(60):
                np.minimum.at(root, a[5][:, 0], root[a[5][:, 1]])
                np.minimum.at(root, a[5][:, 1], root[a[5][:, 0]])
            r = root[ok][fine]
            mate = r[:, None] == r[None]
        far = np.hypot(P[:, None, 0] - P[None, :, 0], P[:, None, 1] - P[None, :, 1])
        near = (far < NEAR) & ~np.eye(slot.size, dtype=bool)
        U = D / np.maximum(np.hypot(*D.T), 1e-9)[:, None]
        C = U @ U.T
        for k in range(5):
            me = way == k
            strangers = near & ~mate & (way[None] == k) & me[:, None]
            allies = near & mate & me[:, None]
            got[k].append((me.sum(), np.hypot(*D[me].T).mean() if me.any() else np.nan, C[strangers].sum(), strangers.sum(), C[allies].sum(), allies.sum()))
    print(os.path.basename(path), "window", hd["face"], hd["u0"], hd["v0"])
    for k in range(5):
        g = np.array(got[k], float)
        same = g[:, 2] / np.maximum(g[:, 3], 1)
        print("  %-11s creatures %4d  moved in %d steps %.2f squares  same way as neighbours of its kind %.3f (spread over time %.3f)  as own body %.3f"
              % (WAY[k], g[:, 0].mean(), LAG, np.nanmean(g[:, 1]), g[:, 2].sum() / max(g[:, 3].sum(), 1), same.std(), g[:, 4].sum() / max(g[:, 5].sum(), 1)))
