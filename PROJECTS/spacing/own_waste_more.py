# own_waste_more.py DATAFOLDER mixed|spec -: a few counts asked for AFTER the tables of own_waste_diets.py were read, so they explain and decide nothing. Saved files only.
import numpy as np
import own_waste_diets as o
o.ROW_W = o.row_w()
S = o.world("bonding/stage1/s1-%s-free" % o.WORLD)


def pair(a):
    """places of those who live on a fresh food and its own waste (80 % or more together), and their fresh share"""
    tot, r = a.sum(0), np.argsort(-a, axis=0, kind="stable")
    i = np.arange(a.shape[1])
    m = (r[0] // 2 == r[1] // 2) & (100 * (a[r[0], i] + a[r[1], i]) >= 80 * tot) & (100 * (a[1] + a[3]) < 75 * tot)
    return m, 100 * np.maximum(a[0], a[2]) / tot


def look(lab, W):
    for kind in ("eat", "idle"):
        a, w = W[kind], o.ways(W[kind])
        m, f = pair(a)
        waste = 100 * (a[1] + a[3]) / a.sum(0)
        print("%-24s %-4s pair: %.1f %% of all, fresh share mean %.1f half %.1f, below 50 %%: %d creatures | %% of all and mean waste share by label: %s" % (lab, kind, 100 * m.mean(), f[m].mean(), np.median(f[m]), (f[m] < 50).sum(),
              ", ".join("%s %.0f / %.0f" % (n, 100 * (w == k).mean(), waste[w == k].mean()) for k, n in enumerate(("waste", "grass", "plains", "own", "everything")) if (w == k).any())))


print("==", o.WORLD)
look("start", S)
for lab, path in o.END:
    E = o.world(path % o.WORLD)
    look(lab, E)
    at = o.back(path % o.WORLD, S, E)
    s, e = S["eat"], E["eat"]
    ws, we = o.ways(s), o.ways(e)
    j = (we == 3) & (ws[at] != 3)
    fs, fe = np.maximum(s[0], s[2]) / s.sum(0) * 100, np.maximum(e[0], e[2]) / e.sum(0) * 100
    same = np.argmax(s, 0)[at] == np.argmax(e, 0)
    lines, size = np.unique(at[j], return_counts=True)
    print("   became own-waste eaters: %.1f %% of all; were %s; fresh share of the ancestor, half %.0f, now %.0f; %.0f %% kept the same largest food; from %d ancestors, the largest gives %.0f %%, the largest three %.0f %%" % (
        100 * j.mean(), ", ".join("%s %.0f %%" % (n, 100 * (ws[at][j] == k).mean()) for k, n in enumerate(("waste", "grass", "plains", "own", "everything")) if (ws[at][j] == k).any()),
        np.median(fs[at][j]), np.median(fe[j]), 100 * same[j].mean(), lines.size, 100 * size.max() / size.sum(), 100 * np.sort(size)[-3:].sum() / size.sum()))
    i, top = np.arange(e.shape[1]), np.argmax(e, 0)
    a, b = 100 * s[:, at] / s.sum(0)[at], 100 * e / e.sum(0)
    for who, m in (("became own-waste eaters", j), ("everyone whose largest food is fresh, then and now", same & (top % 2 == 0))):
        one, two = top[m] // 2 * 2, top[m] // 2 * 2 + 1
        d = (b - a)[:, m]
        k = np.arange(m.sum())
        print("   %s (%.0f %%), mean change in points: own fresh food %+.1f, its waste %+.1f (from %.1f to %.1f), the two other foods %+.1f" % (
            who, 100 * m.mean(), d[one, k].mean(), d[two, k].mean(), a[:, m][two, k].mean(), b[:, m][two, k].mean(), -(d[one, k] + d[two, k]).mean()))
