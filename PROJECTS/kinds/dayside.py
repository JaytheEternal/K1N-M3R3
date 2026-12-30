# dayside.py -- which founder families keep to the daylight, save by save: a family that travels with the sun is missing at night.
# Not part of the fixed rule: added after the replay had shown two such families. python -B PROJECTS/kinds/dayside.py DATA_FOLDER
import glob
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "rings"))
import rings_lib as r
from bp_terrain import ways

GEOM = {}
for f in sorted(glob.glob(sys.argv[1] + "/diet-N*.npz")):
    z = np.load(f)
    N = int(z["N"])
    if N not in GEOM:
        c = r.gg.build_geom(N)["centre"]
        GEOM[N] = c / np.linalg.norm(c, axis=1, keepdims=True)
    land = ~z["low"]
    dark = r.height(z["t"], GEOM[N])[z["sq"]] < 0
    fam, every = z["fam"], ways(z["diet"].astype(np.int64)) == 4
    ids, n = np.unique(fam[land], return_counts=True)
    ids = ids[(n >= 1000) & (n >= .005 * land.sum())]
    rows = [(100 * (dark & land & (fam == q)).sum() / (land & (fam == q)).sum(), q, 100 * (fam == q).mean(), 100 * every[fam == q].mean()) for q in ids]
    print("N %d day %5.1f | land creatures on the night side %4.1f%% | " % (N, z["t"] / 4300, 100 * dark[land].mean())
          + "  ".join("%d: %.1f (%.0f%% of all, %.0f%% everything)" % (q, a, b, e) for a, q, b, e in sorted(rows)[:5]) + "  ... highest %.1f" % max(rows)[0])
