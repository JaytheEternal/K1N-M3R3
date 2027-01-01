# claims.py -- the released lowlands and bunching claims, with everything within 12 squares of a turned cube edge left out.
# The last state of each run only (the studies averaged over days). python -B PROJECTS/lines/claims.py low|clump WORLD.npz [...]
import os
import sys

import numpy as np

from lines import gg, read, terrain

WAYS = "waste grass plains own all".split()
for path in sys.argv[2:]:
    d = read(path)
    N = d["p"].N
    f, x, y = np.indices((6, N, N)).reshape(3, -1)
    EM = gg.build_edge_map()
    side = np.stack([N - 1 - x, x, N - 1 - y, y])
    dist = np.where(EM[:, :, 3][f].T != 1, side, 999).min(0)
    low = d["kind"] == terrain.LOW
    n = np.stack([np.bincount(d["sq"][d["way"] == w], minlength=6 * N * N) for w in range(5)])
    for name, m in (("all", dist >= 0), ("edges out", dist >= 12)):
        k = n[:, m]
        txt = "%-30s %-9s" % (os.path.basename(path)[:-10], name)
        if sys.argv[1] == "low":
            a, b = n[:, m & low], n[:, m & ~low]
            ls, gs = a[0].sum() / max(a.sum(), 1), b[0].sum() / b.sum()
            txt += " waste eaters %4.1f %% of all | share in lowland %4.1f %%, on land %4.1f %%, ratio %.2f | one-food sun eaters %4.1f %% everything %4.1f %%" % (
                100 * k[0].sum() / k.sum(), 100 * ls, 100 * gs, ls / max(gs, 1e-9), 100 * k[1:3].sum() / k.sum(), 100 * k[4].sum() / k.sum())
        else:
            txt += " spread / mean:" + "".join(" %s %.2f" % (WAYS[w], k[w].var() / k[w].mean()) for w in range(5))
        print(txt, flush=True)
