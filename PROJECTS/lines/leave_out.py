# leave_out.py -- do the tied share and the genes change when everyone near a turned cube edge is left out? Read only, no card.
# python -B PROJECTS/lines/leave_out.py WORLD.npz [...]
import sys

import numpy as np

from lines import gc, gg, read, terrain

GENE = "stay", "valve"
for path in sys.argv[1:]:
    d = read(path)
    N = d["p"].N
    with np.load(path) as z:
        bond, gen = z["bond"], z["bgen"] / 65536
    tied = (bond != 0xFFFFFFFF).any(1)
    EM = gg.build_edge_map()
    x, y = d["pu"] >> 16, d["pv"] >> 16
    side = np.stack([N - 1 - x, x, N - 1 - y, y])
    turn = EM[:, :, 3][d["face"]].T != 1            # (4, n): is that side of its face a turned edge
    dist = np.where(turn, side, 999).min(0)
    half = np.where(EM[:, :, 3][d["face"]].T == -1, side, 999).min(0)
    low = (d["kind"] == terrain.LOW)[d["sq"]]
    crowd = np.bincount(d["sq"], minlength=6 * N * N)
    print("\n%s t %d alive %d, full squares (10 or more) %.1f %%" % (path[-40:], d["t"], tied.size, 100 * (crowd > 9).mean()))
    groups = [("everyone", dist >= 0), ("without 2 squares", dist >= 2), ("without 6 squares", dist >= 6), ("without 12 squares", dist >= 12),
              ("only within 2", dist < 2), ("only within 6", dist < 6), ("within 6 of a half turn", half < 6)]
    for name, m in groups:
        txt = "%-24s %7d %5.1f %%  tied %5.1f %%  stay %.3f  valve %.3f |" % (name, m.sum(), 100 * m.mean(), 100 * tied[m].mean(), gen[m, 0].mean(), gen[m, 1].mean())
        for w in range(3):
            q = m & (d["way"] == w)
            txt += " %s %4.1f/%.2f" % (("waste", "grass", "plains")[w], 100 * tied[q].mean(), gen[q, 0].mean())
        print(txt, "| waste in lowland %.1f %%" % (100 * (d["way"][m & low] == 0).mean()))
