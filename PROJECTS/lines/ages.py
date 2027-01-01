# ages.py -- how old is it? Crowding at the edges by how much the axes turn there, in saves of any age. Ground is not matched here,
# only day and night, so read it over several worlds. python -B PROJECTS/lines/ages.py SAVE.kin [...]
import json
import sys

import numpy as np

from lines import gc, gg

geo = {}
for path in sys.argv[1:]:
    with np.load(path, allow_pickle=False) as z:
        s = json.loads(str(z["settings"]))
        P, t = z["parts"], int(z["t"])
    p = gc.GlobeParams(**s)
    N = p.N
    g = geo.setdefault(N, gg.build_geom(N))
    at = np.flatnonzero(P[gc.ROW_ALIVE] == 1)
    sq = (P[gc.ROW_FACE][at].astype(np.int64) * N + (P[gc.ROW_PU][at] >> 16)) * N + (P[gc.ROW_PV][at] >> 16)
    c = (np.bincount(sq, minlength=6 * N * N) / (g["area"] / g["area"].mean())).reshape(6, N, N)
    res = {0: [0, 0], 90: [0, 0], 180: [0, 0]}
    k = max(3, N // 12)
    for f in range(6):
        for s_ in range(4):
            st = lambda q: [c[f, N - 1 - q, :], c[f, q, :], c[f, :, N - 1 - q], c[f, :, q]][s_]
            r = res[{1: 0, 0: 90, -1: 180}[int(g["EM"][f, s_, 3])]]
            r[0] += (st(0) + st(1)).sum() / 2
            r[1] += sum(st(q).sum() for q in range(k, k + 4)) / 4
    print("%-46s N %3d t %6d brains %d v2 %d alive %7d | " % (path[-46:], N, t, p.brains, p.brain_v2, at.size),
          "  ".join("turn %d: %.2f" % (q, r[0] / max(r[1], 1e-9)) for q, r in res.items()), flush=True)
