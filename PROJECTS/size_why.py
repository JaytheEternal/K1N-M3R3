# size_why.py -- exploratory: rates of specialists and mixed eaters (label gen) in the BV2-S runs. CPU only.
# Per head per row (179 steps): food eaten and harm taken (millions), births, deaths; days a-b. spd2 = mean speed^2,
# own = same-label creatures on a creature's square. Labels are renewed at rows, so births count to the parent's old label.
import sys

import numpy as np

import size_report_lib as sr

G5 = ("g0", "g1", "g2", "g3", "gen")


def rates(d, c, a, b):
    o = sr.load(d, c)
    if o is None:
        return
    o = o[0]
    i, j = sr.at(o, a) + 1, sr.at(o, b) + 1
    line = []
    for g in G5:
        n = o["n_" + g][i - 1:j - 1].sum()
        if n < 1000 * (j - i):
            line.append("%s %-41s" % (g, "too few"))
            continue
        r = [o[k + g][i:j].sum() / n for k in ("food_", "harm_", "births_", "deaths_")]
        line.append("%s %5.2f %5.2f %.3f %.3f %.2f %6.1f" % (g, r[0] / 1e6, r[1] / 1e6, r[2], r[3], np.nanmean(o["spd2_" + g][i:j]),
                                                             np.nanmean(o["own_" + g][i:j])))
    print("%-14s %-6s d%d-%d | " % (d, c, a, b) + " | ".join(line))


print("food harm births deaths spd2 own")
for d, c in (("size-s%d", "fixed"), ("size-h4096-s%d", "free")):
    for a, b in ((0, 4), (4, 8), (12, 16)):
        for s in sr.MAIN:
            rates(d % s, c, a, b)
print("\nspd2 g0 g2 on days 12-16, free / fixed")
for s in sr.MAIN:
    x = [sr.load("size-s%d" % s, c)[0] for c in ("free", "fixed")]
    print(s, " ".join("%.2f" % (np.nanmean(x[0]["spd2_" + g][-24:]) / np.nanmean(x[1]["spd2_" + g][-24:])) for g in ("g0", "g2")))
print("\nstock of ch1, ch3 (1e9), fixed, day 0 4 8 12 16; g3 lowest after day 4 then day 16 (every cell where it regrew x2)")
for s in sr.MAIN:
    o = sr.load("size-s%d" % s, "fixed")[0]
    print(s, [[round(o[k][sr.at(o, q)] / 1e9) for q in (0, 4, 8, 12, 16)] for k in ("stock1", "stock3")])
for d in ("size-s%d", "size-h4096-s%d"):
    for s in sr.MAIN:
        for c in ("fixed", "free", "c5", "c20"):
            o = sr.load(d % s, c)
            if o is None:
                continue
            for g in ("g1", "g3"):
                v = o[0]["n_" + g][sr.at(o[0], 4):]
                m = int(v.argmin())
                if v[m:].max() > max(2 * v[m], v[m] + 1000):
                    print(d % s, c, g, "low %d on day %.1f, later high %d, day 16 %d" % (v[m], 4 + m * 179 / 4300, v[m:].max(), v[-1]))
