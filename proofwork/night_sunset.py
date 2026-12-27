# night_sunset.py -- the night run read again with every creature kept in the group it had at sunset, so a last partner's death changes nothing.
# Matched by food, looks since sunset, energy and stay at sunset. Reads the -night.npz files only. Usage: python -B proofwork/night_sunset.py FOLDER
import glob
import os
import sys
import numpy as np
from night_follow import ENERGY, FOOD, STAY, matched

rng = np.random.default_rng(1)


def ratio(E, lo, hi):
    """deaths per look, tied at sunset against single at sunset, over looks lo to hi after sunset"""
    cell = np.digitize(E[:, 4], STAY) * 5 + np.digitize(E[:, 5], ENERGY)
    tied, n1, k1, n0, k0 = E[:, 3] > 0, [], [], [], []
    for k in range(lo, hi + 1):
        risk, dead = E[:, 0] >= k, (E[:, 0] == k) & (E[:, 1] > 0)
        for n, d, g in ((n1, k1, tied), (n0, k0, ~tied)):
            n.append(np.bincount(cell[risk & g], minlength=15))
            d.append(np.bincount(cell[dead & g], minlength=15))
    return matched(*(np.concatenate(x).astype(float) for x in (n1, k1, n0, k0)))


for p in sorted(glob.glob(os.path.join(sys.argv[1], "*-night.npz"))):
    with np.load(p) as z:
        ends = z["ends"]
    for f in (1, 2):
        E = ends[ends[:, 2] == f]
        out = []
        for lo, hi in ((1, 3), (4, 10), (11, 20), (21, 50), (1, 50)):
            b = [ratio(E[rng.integers(0, len(E), len(E))], lo, hi) for _ in range(20)]
            out.append("%d-%d: %.2f (+-%.2f)" % (lo, hi, ratio(E, lo, hi), 2 * np.std(b)))
        print("%-14s %-6s %s" % (os.path.basename(p)[:-10], FOOD[f - 1], "  ".join(out)), flush=True)
