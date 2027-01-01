# fine_steps.py -- beside the income table: what a tree earns when it is only a little taller or lower than all others.
# python -B fine_steps.py --out FOLDER     (through = 0.5, seeds 1, 7, 8, the same marked trees as income_table.py)
import argparse
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import forest_alone as fa                      # first: it sets the thread count before numpy
import numpy as np
import forest_ref as fr

OFF = (-1, -0.5, -0.25, -0.1, 0, 0.1, 0.25, 0.5, 1)
ap = argparse.ArgumentParser(); ap.add_argument("--out"); out = fa.out_folder(ap.parse_args().out); fa.low_priority(); globe = fa.Globe()
got = {o: np.zeros(len(OFF)) for o in (1.0, 1.5, 2.0)}
for seed in (1, 7, 8):
    tree = fa.forest400(out, seed, globe)[0] == fr.COVER; trees = np.flatnonzero(tree)
    marked = np.random.default_rng([seed, 0]).choice(trees, int(round(0.05 * len(trees))), replace=False)
    for others in got:
        for i, d in enumerate(OFF):
            h = np.where(tree, others, 0.0); h[marked] = others + d
            for part in range(fa.TICKS_DAY // fa.EVERY):
                bank = fa.share_light(globe.light[part], globe.blockers(h, part), tree)[0]
                got[others][i] += bank[marked].mean() * globe.to_u[part] / 3
print("own less others   " + "".join(f"{d:8.2f}" for d in OFF))
for others, x in got.items():
    print(f"income, others {others}" + "".join(f"{v:8.3f}" for v in x))
table = {}                                       # slope b from income.csv, as in income_table.py
for r in csv.DictReader(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "income.csv"))):
    if float(r["through"]) == 0.5:
        table.setdefault((int(r["others"]), int(r["own"])), []).append(float(r["income"]))
B = np.mean([(np.mean(table[o, o + 1]) - np.mean(table[o, o - 1])) / 2 for o in (1, 2, 3)])
for others, x in got.items():
    k = B / (2 * others); print(f"less k h^2, T = {others}" + "".join(f"{v - k * (others + d) ** 2:8.3f}" for v, d in zip(x, OFF)))
