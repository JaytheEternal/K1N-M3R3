# followed.py -- the tables of single creatures that sighting.py followed. python -B PROJECTS/kinds/followed.py DATA_FOLDER
import sys

import numpy as np

z = np.load(sys.argv[1] + "/followed.npz")
kind, looks, polar, clump, fam = z["kind"], z["looks"], z["polar"] > 0, z["clump"], z["fam"]
part, clock, sun = z["inlow"] / looks, 1 + z["walk"] / (2 * np.pi * (looks - 1) / 100), z["sun"] / looks      # clock 1 = stands still, 0 = keeps up with the sun
half = looks >= 51


def line(name, m):
    land = m & (part < .1) & ~polar
    a, b = land & half, land
    print("%-26s half a day: %6d, switch %3.0f%% lowland %3.0f%% land %3.0f%% | land: %6d, follow the sun %5.1f%%, clock %.2f, in daylight %.0f%% | an eighth of a day: %7d, follow %5.1f%%" % (
        name, (m & half).sum(), *(100 * x[m & half].mean() if (m & half).any() else 0 for x in ((part >= .1) & (part <= .9), part > .9, part < .1)),
        a.sum(), *((100 * (clock[a] < .5).mean(), np.median(clock[a]), 100 * sun[a].mean()) if a.any() else (0, 0, 0)), b.sum(), 100 * (clock[b] < .5).mean() if b.any() else 0))


for name, k in (("everything", 4), ("grass", 1), ("plains", 2), ("own waste", 3), ("waste", 0)):
    line(name, kind == k)
for title, key in (("diet clump of the ancestor", clump), ("founder family", fam)):
    print("\neverything, by", title)
    ids, n = np.unique(key[(kind == 4) & half], return_counts=True)
    for q in ids[np.argsort(-n)][:8]:
        line(str(q), (kind == 4) & (key == q))
print()
two = np.isin(fam, (217394, 378260))
line("the two, everything", two & (kind == 4))
line("the others, everything", ~two & (kind == 4))
line("the others, all labels", ~two)
print("\nall labels, by founder family")
ids, n = np.unique(fam[half & (part <= .1) & ~polar], return_counts=True)
for q in ids[np.argsort(-n)][:8]:
    line(str(q), fam == q)
