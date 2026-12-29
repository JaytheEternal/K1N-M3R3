# report.py -- is staying tied evolving in one world? Reads the small tables extract.py wrote; numpy only.
# python -B PROJECTS/day50/report.py FOLDER
import glob
import os
import sys

import numpy as np

NAMES = ("waste", "grass", "plains", "own waste", "everything")
IDLE = list(range(2, 10))
BINS = np.linspace(0, 1, 21)


def gap(m):
    """One mean per gene -> gene 0 against the idle genes, in standard errors of the idle genes, and its rank (1 = highest)."""
    d = m[0] - m[IDLE].mean()
    return d, d / (m[IDLE].std(ddof=1) * (1 + 1 / 8) ** 0.5), 1 + int((m[IDLE] > m[0]).sum())


def bins(x):
    return np.minimum((x * 20).astype(int), 19)


def tie_rate(z):
    """Share tied for every way of life and every twentieth of stay."""
    k = z["way"].astype(int) * 20 + bins(z["g"][:, 0])
    n = np.bincount(k, minlength=100)
    return np.bincount(k, weights=z["tied"], minlength=100) / np.maximum(n, 1), n


def main(folder):
    S = []
    for f in sorted(glob.glob(os.path.join(folder, "day50-t*.npz"))):
        z = dict(np.load(f))
        z["g"], z["tied"], z["day"] = z["genes"] / 65536.0, z["size"] > 1, int(z["t"]) / 4300
        S.append(z)
    print("THE SAVES: day | alive | tied | largest body")
    for z in S:
        print("  %4.1f | %d | %.1f %% | %d" % (z["day"], z["way"].size, 100 * z["tied"].mean(), z["size"].max()))
    print("\nSTAY AGAINST THE IDLE GENES: average stay | gap | standard errors | rank among 9 (1 = highest)")
    M = np.full((6, len(S), 10), np.nan)
    for i, z in enumerate(S):
        for w in range(6):
            M[w, i] = z["g"][z["way"] == w if w < 5 else slice(None)].mean(0)
    for w in range(6):
        print((NAMES + ("ALL",))[w])
        for i, z in enumerate(S):
            print("   day %4.1f  %.2f | %+.2f | %+.1f | %d" % ((z["day"], M[w, i, 0]) + gap(M[w, i])))
        for lab, part in (("all six saves", slice(None)), ("days 14-50", slice(2, None)), ("days 22-50", slice(3, None))):
            print("   average of %-13s %+.2f | %+.1f | %d" % ((lab,) + gap(M[w, part].mean(0))))
        d = M[w, -1] - M[w, 0]
        print("   change day 6 -> 50: stay %+.2f, idle genes that started below 0.45: %s" % (
            d[0], ", ".join("%.2f->%.2f" % (M[w, 0, g], M[w, -1, g]) for g in IDLE if M[w, 0, g] < .45)))
    print("\nGROUND: waste and everything eaters, gap (standard errors) in the lowlands / on land, last three saves")
    for w in (0, 4):
        for z in S[3:]:
            r = [gap(z["g"][(z["way"] == w) & (z["low"] == q)].mean(0)) for q in (True, False)]
            print("  %-10s day %4.1f  %+.2f (%+.1f) / %+.2f (%+.1f)" % (NAMES[w], z["day"], r[0][0], r[0][1], r[1][0], r[1][1]))
    print("\nTIED SHARE BY STAY, all ways (0-.2, .2-.4, .4-.6, .6-.8, .8-1)")
    for z in S:
        b = np.minimum((z["g"][:, 0] * 5).astype(int), 4)
        print("  day %4.1f %s  all %.3f" % (z["day"], np.round(np.bincount(b, weights=z["tied"]) / np.bincount(b), 2), z["tied"].mean()))
    print("\nWHAT MOVED THE TIED SHARE, day 6 -> each day (points of 100)")
    r0, n0 = tie_rate(S[0])
    for z in S[1:]:
        r1, n1 = tie_rate(z)
        a, b = n0.reshape(5, 20) / n0.sum(), n1.reshape(5, 20) / n1.sum()
        wa, wb = a.sum(1), b.sum(1)
        ca, cb = a / wa[:, None], b / wb[:, None]
        r = ((r0 + r1) / 2).reshape(5, 20)
        for q, (x, y) in enumerate(zip(r0.reshape(5, 20), r1.reshape(5, 20))):   # an empty cell takes the other day's rate
            r[q] = np.where(n0.reshape(5, 20)[q] == 0, y, np.where(n1.reshape(5, 20)[q] == 0, x, r[q]))
        ways = ((wb - wa)[:, None] * (ca + cb) / 2 * r).sum()
        gene = ((cb - ca) * ((wa + wb) / 2)[:, None] * r).sum()
        tot = z["tied"].mean() - S[0]["tied"].mean()
        print("  day %4.1f total %+.1f = mix of ways %+.1f, stay gene %+.1f, the rest %+.1f" % (
            z["day"], 100 * tot, 100 * ways, 100 * gene, 100 * (tot - ways - gene)))
    print("\nTIED SHARE IF STAY WERE SPREAD LIKE AN IDLE GENE (same ways, same tie rate per stay): lowest, mean, highest of 8")
    for z in S:
        r1, n1 = tie_rate(z)
        b = bins(z["g"][:, 0])   # an empty cell takes the rate of all ways together at that stay
        r1 = np.where(n1 > 0, r1, np.tile(np.bincount(b, weights=z["tied"], minlength=20) / np.bincount(b, minlength=20), 5))
        empty = (n1 == 0)
        out, per = [], []
        for g in IDLE:
            e = r1[z["way"].astype(int) * 20 + bins(z["g"][:, g])]
            out.append(e.mean())
            per.append([e[z["way"] == w].mean() for w in range(5)])
        used = np.mean([empty[z["way"].astype(int) * 20 + bins(z["g"][:, g])].mean() for g in IDLE])
        print("  (%d empty cells, holding %.2f %% of the idle genes)" % (empty.sum(), 100 * used))
        print("  day %4.1f real %.3f | %.3f %.3f %.3f" % (z["day"], z["tied"].mean(), min(out), np.mean(out), max(out)),
              " per way real/idle:", " ".join("%.2f/%.2f" % (z["tied"][z["way"] == w].mean(), np.mean(per, 0)[w]) for w in range(5)))
    print("\nLOWLANDS: share of the creatures there, and (number)")
    for z in S:
        c = np.bincount(z["way"][z["low"]], minlength=5)
        print("  day %4.1f " % z["day"] + "  ".join("%s %.1f (%d)" % (n, 100 * k / c.sum(), k) for n, k in zip(NAMES, c)), " all", c.sum())
    print("\nWHERE A WAY LIVES: % of it in the lowlands")
    for z in S:
        print("  day %4.1f " % z["day"], [round(100 * z["low"][z["way"] == w].mean()) for w in range(5)])
    print("\nFOUNDER FAMILIES ALIVE", [(round(z["day"]), np.unique(z["fam"]).size) for z in S])
    print("\nWHO THE EVERYTHING EATERS DESCEND FROM: % by the founder's only food (founder slot % 4, as recipe.new sets them)")
    for z in S:
        assert z["fam"].max() < 938, "a family that is not a founder's"
        for lab, m in (("lowlands", z["low"]), ("whole world", np.ones(z["low"].size, bool))):
            f = z["fam"][m & (z["way"] == 4)] % 4
            c = 100 * np.bincount(f, minlength=4) / f.size
            print("  day %4.1f %-11s sun 1: %.0f, waste 1: %.0f, sun 2: %.0f, waste 2: %.0f, both wastes: %.1f" % (
                (z["day"], lab) + tuple(c) + (c[1] + c[3],)))


if __name__ == "__main__":
    main(sys.argv[1])
