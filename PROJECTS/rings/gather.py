# gather.py -- night side: creatures per square by ground, by the forest's clock, by distance from the trees. One line per save.
import glob
import os

import numpy as np

import rings_lib as r

nbr, cen, area = r.geom()
area = area / area.mean()
np.set_printoptions(precision=2, suppress=True, linewidth=170)
allr = {"night": [], "day": []}
for f in sorted(glob.glob(r.DATA + "/rings-t*.npz")):
    z = dict(np.load(f))
    S = z["cover"].size
    n = np.bincount(z["sq"], minlength=S)
    g, ph, h = r.ground(z["tmap"]), r.phase(z["cover"], z["soil"]), r.height(z["t"], cen)
    land = g < 2
    tree = z["cover"] > 0
    d = r.dist(tree & land, nbr)
    for part, m in (("night", h < -.1), ("day", h > .1)):
        m = m & land
        base = n[m].sum() / area[m].sum()
        near = m & ~tree & (d <= 8)
        den = lambda k: n[k].sum() / max(area[k].sum(), 1e-9)
        row = [den(m & tree) / base, den(near) / base, den(m & ~tree & (d > 8)) / base] + \
              [den(m & (ph == k)) / base for k in range(6)]
        allr[part].append(row)
        print("day %6.2f %-5s land/sq %.2f low/sq %.2f trees %4.1f%% | on trees %.2f near %.2f far %.2f | clock" % (
            z["t"] / 4300, part, base, den((h < -.1 if part == "night" else h > .1) & ~land), 100 * tree[m].mean(), *row[:3]), np.array(row[3:]))
print(r.PHASES)
for k, v in allr.items():
    print(k, "mean", np.mean(v, axis=0), "\n   lowest", np.min(v, axis=0), "\n   highest", np.max(v, axis=0))
