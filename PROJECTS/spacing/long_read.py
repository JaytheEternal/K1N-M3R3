# long_read.py FOLDER NAME...: the reading of long-run.md from the files of long_run.py. Share tied by day and in the ten groups, the genes by day, and who replaced whom. No card.
import csv, os, sys
import numpy as np
WAYS = ("waste", "grass", "plains", "own waste", "everything")
DAY, EARLY, END = 4300, (19, 22), (29, 32)


def ties(path):
    rows = [dict((k, int(r[k])) for k in ("t", "way", "low", "n", "n_body")) for r in csv.DictReader(open(path))]
    t0 = min(r["t"] for r in rows)
    groups = {"all": lambda r: True, "land": lambda r: r["low"] == 0, "lowland": lambda r: r["low"] == 1}
    groups.update((w + side, lambda r, i=i, s=s: r["way"] == i and r["low"] == s) for i, w in enumerate(WAYS) for s, side in ((0, ", land"), (1, ", lowland")))
    groups.update((w, lambda r, i=i: r["way"] == i) for i, w in enumerate(WAYS))
    out = {}
    for g, want in groups.items():
        at = {}
        for r in rows:
            if want(r):
                a = at.setdefault(r["t"], [0, 0])
                a[0] += r["n"]
                a[1] += r["n_body"]
        out[g] = [(16 + -(-(t - t0) // DAY), a[0], 100 * a[1] / max(a[0], 1)) for t, a in sorted(at.items())]
    return out


def lines(stem):
    Z = {d: dict(np.load("%s-genes-d%02d.npz" % (stem, d))) for d in range(17, 33)}
    for g, lab in ((0, "stay"), (1, "valve")):
        print("  mean %s, day 17 to 32: %s" % (lab, " ".join("%.3f" % (z["genes"][:, g].mean() / 65536) for z in Z.values())))
    for i, w in enumerate(WAYS):
        print("  %% %-10s day 17 to 32: %s" % (w, " ".join("%2.0f" % (100 * (z["way"] == i).mean()) for z in Z.values())))
    first = np.arange(len(Z[17]["slot"]))
    for d in range(18, 33):
        A, B = Z[d - 1], Z[d]
        row = np.full(int(max(A["slot"].max(), B["line"].max())) + 1, -1)
        row[A["slot"]] = np.arange(len(A["slot"]))
        p = row[B["line"]]                                     # a creature's ancestor the day before
        assert (p >= 0).all(), "an ancestor is missing"
        a, own = A["way"][p], B["way"] == 3
        first = first[p]
        size = np.sort(np.bincount(first))[::-1]
        print("  day %d: descendants of one creature of the day before: %s; own-waste eaters whose ancestor was one: %.0f %%; creatures of day 17 with descendants: %d, the largest line %.0f %%" % (
            d, ", ".join("%s %.2f" % (w, (a == i).sum() / max((A["way"] == i).sum(), 1)) for i, w in enumerate(WAYS)), 100 * (a[own] == 3).mean(), (size > 0).sum(), 100 * size[0] / size.sum()))
    w17, own = Z[17]["way"][first], Z[32]["way"] == 3
    print("  own-waste eaters of day 32 by what their ancestor of day 17 ate: %s" % ", ".join("%s %.0f %%" % (w, 100 * (w17[own] == i).mean()) for i, w in enumerate(WAYS)))


for name in sys.argv[2:]:
    stem = os.path.join(sys.argv[1], name)
    print("==", name)
    T = ties(stem + "-bodies.csv")
    a = T["all"]
    print("  %% tied by day: %s" % ", ".join("%d: %.1f" % (d, np.mean([x[2] for x in a if x[0] == d])) for d in range(17, 33)))
    print("  %% alone: start %.1f, lowest and highest of single looks from day 19: %.1f to %.1f" % (100 - a[0][2], min(100 - x[2] for x in a if x[0] >= 19), max(100 - x[2] for x in a if x[0] >= 19)))
    for g, x in T.items():
        e, z = ([v for v in x if lo <= v[0] <= hi] for lo, hi in (EARLY, END))
        e2, z2 = np.mean([v[2] for v in e]), np.mean([v[2] for v in z])
        print("  %-20s tied early %.1f %%, end %.1f %%, %+.1f points; creatures at the end %d, fewest in either span %d" % (g, e2, z2, z2 - e2, np.mean([v[1] for v in z]), min((v[1] for v in e + z), default=0)))
    lines(stem)
