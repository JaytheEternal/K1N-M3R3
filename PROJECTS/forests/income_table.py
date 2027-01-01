# income_table.py -- step 1 of spec-FOREST-ALONE.md (part C): what a tree earns at each height among others of each height.
# python -B income_table.py --out FOLDER      writes income.csv and income.txt beside this file; the 400-day forests go to FOLDER
# It picks no target height T: whoever checks the table sets the price.
import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import forest_alone as fa                      # first: it sets the thread count before numpy
import numpy as np
import forest_ref as fr

SEEDS, HEIGHTS, THROUGH, PARTS = (1, 7, 8), range(7), (0.5, 0.0), fa.TICKS_DAY // fa.EVERY


def table(globe, tree, seed):
    """-> incomes [through, others, own] of the marked trees, u per tree over one day; and how many are marked"""
    trees = np.flatnonzero(tree)
    marked = np.random.default_rng([seed, 0]).choice(trees, int(round(0.05 * len(trees))), replace=False)
    got = np.zeros((len(THROUGH), 7, 7))
    for others in HEIGHTS:
        for own in HEIGHTS:
            h = np.where(tree, float(others), 0.0)
            h[marked] = own
            for part in range(PARTS):
                by = globe.blockers(h, part)
                for j, through in enumerate(THROUGH):
                    bank = fa.share_light(globe.light[part], by, tree, through)[0]
                    got[j, others, own] += bank[marked].mean() * globe.to_u[part]
    return got, len(marked)


def main():
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--out")
    out = fa.out_folder(ap.parse_args().out)
    fa.low_priority()
    globe, rows, all_ = fa.Globe(), ["seed,through,others,own,income,trees"], []
    made, sec = 0.0, 0.0
    for seed in SEEDS:
        cover, _, _, s = fa.forest400(out, seed, globe)
        made += s
        a = time.time()
        got, n = table(globe, cover == fr.COVER, seed)
        sec += time.time() - a
        all_.append(got)
        rows += [f"{seed},{th},{o},{w},{got[j, o, w]:.6f},{n}" for j, th in enumerate(THROUGH) for o in HEIGHTS for w in HEIGHTS]
    m = np.mean(all_, 0)
    half = m[0]
    b_of = lambda x: float(np.mean([(x[o, o + 1] - x[o, o - 1]) / 2 for o in (1, 2, 3)]))
    E0, b = float(half[0, 0]), b_of(half)
    diag = np.diag(half)
    say = ["Income of a marked tree over one day, in u; means of seeds 1, 7 and 8"]
    for j, th in enumerate(THROUGH):
        say += ["", f"through = {th}", "others \\ own" + "".join(f"{w:8d}" for w in HEIGHTS)]
        say += [f"{o:12d}" + "".join(f"{x:8.3f}" for x in m[j, o]) for o in HEIGHTS]
    say += ["", f"E0 = {E0:.6f}   (seeds: " + ", ".join(f"{x[0][0, 0]:.4f}" for x in all_) + ")",
            f"slope b = {b:.6f}   (seeds: " + ", ".join(f"{b_of(x[0]):.4f}" for x in all_) + ")", "",
            "     T         k   income(T,T)   share kept   at least 0.25"]
    for T in (2.0, 1.5, 1.0):
        k, inc = b / (2 * T), float(np.interp(T, HEIGHTS, diag))
        kept = 1 - k * T ** 2 / inc
        say.append(f"{T:6.1f}{k:10.6f}{inc:14.6f}{kept:13.4f}   {'yes' if kept >= 0.25 else 'no'}")
    text = "\n".join(say) + "\n"
    fa.write_text(os.path.join(fa.HERE, "income.csv"), "\n".join(rows) + "\n")
    fa.write_text(os.path.join(fa.HERE, "income.txt"), text)
    print(text + f"\n400-day forests: {made:.0f} s; table: {sec:.0f} s")


if __name__ == "__main__":
    main()
