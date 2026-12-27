# night_sizes.py -- checks 2 and 3 of note 35: the dark death ratio by body size, and the counts. Reads the -night.npz files only.
import glob
import os
import sys
import numpy as np
from night_follow import FOOD, matched
for p in sorted(glob.glob(os.path.join(sys.argv[1], "*-night.npz"))):
    with np.load(p) as z:
        T, E = z["total"], z["ends"]
    for f in (0, 1):
        n, died = T[0][f, 2:13], T[1][f, 2:13]
        one = (n[:, 0], died[:, 0])
        s = E[(E[:, 2] == f + 1)]
        print("%-14s %-6s" % (os.path.basename(p)[:-10], FOOD[f]), " ".join("%s x%.2f (%d looks, %d deaths)" % (name, matched(n[:, k], died[:, k], *one), n[:, k].sum(), died[:, k].sum()) for k, name in ((1, "2-8"), (2, "9+"))),
              "| alone %d looks, %d deaths | sunsets: alone %d, 2-8 %d, 9+ %d; died in the dark %d, %d, %d" % (one[0].sum(), one[1].sum(), *((s[:, 3] == k).sum() for k in range(3)), *(s[s[:, 3] == k, 1].sum() for k in range(3))))
