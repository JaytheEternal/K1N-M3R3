# night_share.py -- Null's last check (note 36): of all sun eaters that crossed into the dark, how many had died there within 10, 20 and 50 looks?
# Groups, energy and stay fixed at sunset, as in night_sunset.py; a creature that got back into the light counts as not having died.
# Reads the -night.npz files only. Usage: python -B proofwork/night_share.py FOLDER
import glob
import os
import sys
import numpy as np
from night_follow import ENERGY, FOOD, STAY, matched


def shares(E, k):
    cell = np.digitize(E[:, 4], STAY) * 5 + np.digitize(E[:, 5], ENERGY)
    tied, dead, back = E[:, 3] > 0, (E[:, 1] > 0) & (E[:, 0] <= k), (E[:, 1] == 0) & (E[:, 0] <= k)
    c = lambda m: np.bincount(cell[m], minlength=15).astype(float)
    n1, n0 = c(tied), c(~tied)
    return (matched(n1, c(tied & dead), n0, c(~tied & dead)), matched(n1, c(tied & back), n0, c(~tied & back)),
            *(100 * x[g].mean() for x in (dead, back) for g in (~tied, tied)))


for p in sorted(glob.glob(os.path.join(sys.argv[1], "*-night.npz"))):
    with np.load(p) as z:
        ends = z["ends"]
    last = len(ends) - np.flatnonzero(ends[:, 1] > 0)[-1] - 1   # the rows after the last death: still in the dark when the run stopped
    for f in (1, 2):
        for label, E in (("all", ends), ("without the %d still in the dark at the end" % last, ends[:len(ends) - last])):
            E = E[E[:, 2] == f]
            print("%-14s %-6s %s" % (os.path.basename(p)[:-10], FOOD[f - 1], label))
            for k in (10, 20, 50):
                print("    %2d looks: died x%.3f, got back x%.3f | died, single %.1f %% tied %.1f %% | got back, single %.1f %% tied %.1f %%" % ((k,) + shares(E, k)))
