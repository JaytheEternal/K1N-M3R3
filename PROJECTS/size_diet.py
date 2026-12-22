# size_diet.py -- exploratory (Owner's question 12/22, not registered): does eating channels 1 and 3 (waste) survive when the
# g1 / g3 labels fade? Reads recipes from the day-0 and end worlds (CPU). Run: python -B PROJECTS/size_diet.py
import glob
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "gpu"))
import bp_detect as bd
import globe_cpu as gc

R = os.path.join(HERE, "..", "runs")


def line(name, path):
    with np.load(path) as z:
        P = z["parts"]
    a = np.flatnonzero(P[gc.ROW_ALIVE] == 1)
    A = P[gc.ROW_A:gc.ROW_A + 4][:, a] / 65536.0
    lab = bd.guild_label(P, a)
    g = lab == 4
    w = A[1] + A[3]
    print("%-22s alive %6d | gen %3.0f%% g1 %4.1f%% g3 %4.1f%% | diet mean ch0-3 %s | of gen %s | waste >= 25%%: %3.0f%% of all, "
          "waste appetite held by gen %3.0f%%, top ch of gen 0-3 %s"
          % (name, a.size, 100 * g.mean(), 100 * (lab == 1).mean(), 100 * (lab == 3).mean(),
             " ".join("%.2f" % x for x in A.mean(axis=1)),
             " ".join("%.2f" % x for x in A[:, g].mean(axis=1)) if g.any() else "-",
             100 * (w >= 0.25).mean(), 100 * w[g].sum() / w.sum(),
             np.round(100 * np.bincount(A[:, g].argmax(axis=0), minlength=4) / max(1, g.sum())).astype(int)), flush=True)


for s in (1, 7, 8, 9):
    line("day 0 s%d" % s, os.path.join(R, "f5-s%d" % s, "branch.npz"))
for p in sorted(glob.glob(os.path.join(R, "size-*", "*-world.npz"))):
    line(os.path.basename(os.path.dirname(p))[5:] + " " + os.path.basename(p)[:-10], p)
