# size_report.py -- BV2-S tables by the rules in BV2-S-design.md. CPU only. Run: python -B PROJECTS/size_report.py
import numpy as np

from size_report_lib import D, G, H, MAIN, Z, at, h, load, neutral, read_day, shift, table

print("mean h difference on the read day, seeds 1 7 8 9")
table("1. COST c20 - free", lambda s, g: shift(D % s, "c20", D % s, "free", g))
table("1. COST c5 - free", lambda s, g: shift(D % s, "c5", D % s, "free", g))
table("H1. COST UNDER HARM c20 - free at 1/16", lambda s, g: shift(H % s, "c20", H % s, "free", g))


def h2(s, g):
    r = [load(H % s, "c20"), load(H % s, "free"), load(D % s, "c20"), load(D % s, "free")]
    if None in r:
        return None
    d = read_day(r, g)
    return (d, None) if d is None else (d, h(r[0], g, d) - h(r[1], g, d) - h(r[2], g, d) + h(r[3], g, d))


table("H2. HARM CHANGES IT (needs mean beyond 0.3 too)", h2, bar=0)
table("5. MOVEMENT c20_drift - free_drift, seeds 1 7", lambda s, g: shift(D % s, "c20_drift", D % s, "free_drift", g), (1, 7))


def own16(cell, d=D):
    def f(s, g):
        o = load(d % s, cell)
        if o is None:
            return None
        k = read_day((o,), g)
        return (k, None) if k is None else (k, h(o, g, k) - 16)
    return f


for c in ("free", "c5", "c20"):
    table("OWNER chosen: mean h - 16, " + c, own16(c))
table("mean h - 16, free at 1/16", own16("free", H))

print("\n## 2. FREE: share above 16 on the read day / neutral supply / share below 16")
for g in G:
    line = []
    for s in MAIN:
        o = load(D % s, "free")
        d = read_day((o,), g)
        if d is None:
            line.append("no test")
            continue
        i, j = at(o[1], d), at(o[0], d)
        n = o[1]["n_" + g][i]
        k = float(np.nansum(o[0]["births_" + g][1:j + 1] / np.maximum(1, o[0]["n_" + g][1:j + 1])))
        up = sum(o[1]["n%d_%s" % (z, g)][i] for z in Z[4:]) / n
        dn = sum(o[1]["n%d_%s" % (z, g)][i] for z in Z[:3]) / n
        line.append("%.2f/%.2f/%.2f (d%d)" % (up, neutral(k), dn, d))
    print(g, " ".join("%22s" % x for x in line))


def net(o, g, a, b):
    """Births minus deaths per head per row, sizes >= 20 minus size 16, days (a, b]; and the mean count >= 20."""
    q = o[1]
    i, j = at(q, a), at(q, b)
    N = np.array([q["n%d_%s" % (z, g)] for z in Z])
    B = np.array([q["b%d_%s" % (z, g)] for z in Z])
    C = np.array([q["c%d_%s" % (z, g)] for z in Z])
    dead = N[:, i:j] + C[:, i + 1:j + 1] - N[:, i + 1:j + 1]
    r = []
    for m in (slice(4, 8), slice(3, 4)):
        r.append((B[m, i + 1:j + 1].sum() - dead[m].sum()) / max(1, N[m, i:j].sum()))
    return r[0] - r[1], N[4:, i:j].sum(axis=0).mean(), N[3, i:j].mean()


print("\n## OWNER impact late: (births - deaths) per 1000 heads per row, 20+ minus 16: early d4-7 | late d13-16, free arm")
for g in G + ("gen",):
    line = []
    for s in MAIN:
        o = load(D % s, "free")
        e, l = net(o, g, 3, 7), net(o, g, 12, 16)
        ok = min(e[1], l[1], e[2], l[2]) >= 100
        line.append("%+.2f|%+.2f" % (1000 * e[0], 1000 * l[0]) if ok else "no test")
    print("%-4s" % g, " ".join("%16s" % x for x in line))

print("\n## 4. SURVIVAL counts (thousands) by day 0 4 8 12 16")
for d, cells in ((D, ("fixed", "free", "c5", "c20")), (H, ("free", "c20"))):
    for c in cells:
        for s in MAIN:
            o = load(d % s, c)
            if o is None:
                continue
            i = [at(o[0], x) for x in (0, 4, 8, 12, 16)]
            print("%-15s %-5s" % (d % s, c), " | ".join(
                g + " " + " ".join("%5.1f" % (o[0]["n_" + g][q] / 1000) for q in i) for g in G + ("gen",)))

print("\n## H2 per birth: (c20 - free) / births per head up to the read day, no harm | harm 1/16")
for g in G:
    line = []
    for s in MAIN:
        r = [load(H % s, "c20"), load(H % s, "free"), load(D % s, "c20"), load(D % s, "free")]
        d = read_day(r, g)
        if d is None:
            line.append("no test")
            continue
        k = [np.nansum(o[0]["births_" + g][1:at(o[0], d) + 1] / np.maximum(1, o[0]["n_" + g][1:at(o[0], d) + 1])) for o in r]
        line.append("%+.3f|%+.3f" % ((h(r[2], g, d) - h(r[3], g, d)) / ((k[2] + k[3]) / 2),
                                     (h(r[0], g, d) - h(r[1], g, d)) / ((k[0] + k[1]) / 2)))
    print("%-4s" % g, " ".join("%16s" % x for x in line))
