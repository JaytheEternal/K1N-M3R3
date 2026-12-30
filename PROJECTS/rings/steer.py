# steer.py CODE_GPU_FOLDER SAVE OUT.txt -- do creatures move towards the trees at night? Looks every 4 steps, so that hardly anybody dies
# between two looks: everyone who dies is counted too. The day side of the same world, the same trees, is the comparison.
import os
import sys

import numpy as np

here = os.path.dirname(os.path.abspath(__file__))
code, save, out = sys.argv[1:4]
sys.path[:0] = [code, here]
import globe_cpu as gc
import rings_lib as r
import savegame

nbr, cen, area = r.geom()
w, _ = savegame.load(save, "gpu")
land = r.ground(w.terrain) < 2
LOOKS, GAP = 60, 4
box = np.zeros((2, 2, 4))                        # night, day x starts just outside, just inside x (seen, crossed, dead, squares gone)
key0 = None
for k in range(LOOKS + 1):
    A = w.get_parts()
    al = A[gc.ROW_ALIVE] == 1
    at = np.flatnonzero(al)
    sq = np.full(al.size, -1, np.int64)
    sq[at] = (A[gc.ROW_FACE][at].astype(np.int64) * 200 + (A[gc.ROW_PU][at] >> 16)) * 200 + (A[gc.ROW_PV][at] >> 16)
    key = np.zeros(al.size, np.uint64)
    for i in range(gc.ROW_A, gc.ROW_A + 8):
        key = key * np.uint64(1000003) + A[i]
    tree = (w.forest.cover_soil()[0] > 0) & land
    if key0 is not None:
        lived = al[at0] & (key[at0] == key0[at0])
        a, b = sq0[at0], sq[at0]
        up = r.height(w.t, cen)
        for q, side in enumerate((up < -.1, up > .1)):
            for i, edge in enumerate((land & ~tree0 & tree0[nbr].any(1), tree0 & (land & ~tree0)[nbr].any(1))):
                m = edge[a] & side[a]
                goal = tree0 if i == 0 else land & ~tree0
                box[q, i] += [m.sum(), (lived & goal[b])[m].sum(), (~lived)[m].sum(), (lived & (a != b))[m].sum()]
    key0, sq0, at0, tree0 = key, sq, at, tree
    for _ in range(GAP if k < LOOKS else 0):
        L = w.step()
        assert not L["error"] and not L.get("overflow")
with open(out, "w") as fh:
    for q, n in enumerate(("night", "day")):
        for i, e in enumerate(("just outside, goes in ", "just inside, goes out")):
            s, c, d, g = box[q, i]
            print("%-5s %s: seen %8d  crossed %.2f%%  died %.2f%%  left its square %.1f%%" % (n, e, s, 100 * c / s, 100 * d / s, 100 * g / s), file=fh)
print("DONE")
