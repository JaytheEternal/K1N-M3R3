# own_waste_diets.py DATAFOLDER mixed|spec OUT.npz: the reading of own-waste-diets.md for the worlds of one start. Saved files only, no card.
# Prints the tables; OUT.npz keeps the counts that own_waste_picture.py draws. F = the big-data folder.
import json, os, sys
import numpy as np
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
F, WORLD, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
ALIVE, ROW_A, ROW_W = 5, 7, None          # ROW_W is read from globe_cpu.row_w below
CUTS, MOVES = (65, 70, 75, 80), (5, 10, 15)
FOODS = ("grass", "grass waste", "plains", "plains waste")
END = [("bodies, real touch", "spacing/long/room-%s-real"), ("bodies, borrowed touch", "spacing/long/room-%s-borrowed"), ("no bodies, clear", "clouds/first/%s-clear"),
       ("no bodies, other dice", "clouds/first/%s-luck"), ("no bodies, drifting clouds", "clouds/first/%s-drift"), ("no bodies, frozen clouds", "clouds/first/%s-frozen")]


def row_w():
    sys.path.insert(0, os.path.join(ROOT, "gpu"))
    import globe_cpu as gc
    assert (gc.ROW_ALIVE, gc.ROW_A) == (ALIVE, ROW_A)
    return gc.row_w(4)


def ways(a, cut=75):
    """ways() of gpu/bp_terrain.py with the line between fresh-food and own-waste eaters at `cut` (75 there)"""
    tot, o = a.sum(0), np.argsort(-a, axis=0, kind="stable")
    i = np.arange(a.shape[1])
    one, two = o[0], o[1]
    out = np.full(a.shape[1], 4)
    out[(one // 2 == two // 2) & (100 * (a[one, i] + a[two, i]) >= 80 * tot)] = 3
    out[100 * a[2] >= cut * tot] = 2
    out[100 * a[0] >= cut * tot] = 1
    out[100 * (a[1] + a[3]) >= 75 * tot] = 0
    out[tot == 0] = 4
    return out


def world(path):
    with np.load("%s/%s-world.npz" % (F, path)) as z:
        P, p = z["parts"], json.loads(str(z["settings"]))
    assert p["F"] == 4 and p["bp_on"] == 1 and p["bp_link"] == 1, "here the waste recipe is not idle"
    q = np.flatnonzero(P[ALIVE] == 1)
    return dict(slot=q, eat=P[ROW_A:ROW_A + 4][:, q].astype(np.int64), idle=P[ROW_W:ROW_W + 4][:, q].astype(np.int64))


def back(path, start, end):
    """for each creature of the end, its place in the list of the start; checks that no ancestor is missing and that the last labels fit the diets"""
    Z = []
    for d in range(17, 33):
        with np.load("%s/%s-genes-d%02d.npz" % (F, path, d)) as z:
            Z.append((z["slot"].astype(np.int64), z["line"].astype(np.int64), z["way"]))
    assert np.array_equal(Z[-1][0], end["slot"]), "the last daily file is not the saved world"
    assert np.array_equal(Z[-1][2], ways(end["eat"])), "labels differ"
    at = np.arange(len(end["slot"]))
    for k in range(15, -1, -1):
        before = Z[k - 1][0] if k else start["slot"]
        row = np.full(1000000, -1)
        row[before] = np.arange(len(before))
        at = row[Z[k][1][at]]
        assert (at >= 0).all(), "an ancestor is missing"
    return at


def spread(a):
    s = 100 * a / a.sum(0)
    return " | ".join("%s %4.1f (%.0f / %.0f / %.0f)" % ((f, s[i].mean()) + tuple(np.percentile(s[i], (10, 50, 90)))) for i, f in enumerate(FOODS))


def fresh(a):
    """the fresh food's share among those whose two largest shares are a fresh food and its own waste, 80 % or more together"""
    tot, o = a.sum(0), np.argsort(-a, axis=0, kind="stable")
    i = np.arange(a.shape[1])
    m = (o[0] // 2 == o[1] // 2) & (100 * (a[o[0], i] + a[o[1], i]) >= 80 * tot) & (100 * (a[1] + a[3]) < 75 * tot)
    return (100 * np.maximum(a[0], a[2]) / tot)[m], m.mean()


def gap(a):
    x, part = fresh(a)
    h = 100 * np.histogram(x, np.arange(0, 101, 5))[0] / a.shape[1]
    low = 13 + int(np.argmin(h[13:17]))           # the lowest bin from 65 to 85 %
    split = 2 * h[low] <= h[:low].max() and 2 * h[low] <= h[low + 1:].max()
    return h, "%s (lowest bin %d to %d %%: %.1f; highest below %.1f, above %.1f); these are %.0f %% of all" % (
        "SEPARATE GROUPS" if split else "no gap at the line", 5 * low, 5 * low + 5, h[low], h[:low].max(), h[low + 1:].max(), 100 * part)


def split(s, e, at):
    """the rise in own-waste eaters, in points: families grew, slid, really changed; and into and out of the label"""
    ws, we, anc = ways(s) == 3, ways(e) == 3, ways(s)[at] == 3
    moved = 50 * np.abs(s[:, at] / s[:, at].sum(0) - e / e.sum(0)).sum(0)
    turn = we.astype(int) - anc
    rise = 100 * (we.mean() - ws.mean())
    out = ["rise %+.1f = families grew %+.1f, changed label %+.1f" % (rise, 100 * (anc.mean() - ws.mean()), 100 * turn.mean())]
    for m in MOVES:
        k = moved < m
        slid = 100 * (turn * k).mean()
        out.append("slid (< %d points) %+.1f (in %.1f, out %.1f) = %.0f %% of the rise; really changed %+.1f (in %.1f, out %.1f)" % (
            m, slid, 100 * ((turn > 0) & k).mean(), 100 * ((turn < 0) & k).mean(), 100 * slid / rise,
            100 * (turn * ~k).mean(), 100 * ((turn > 0) & ~k).mean(), 100 * ((turn < 0) & ~k).mean()))
    out.append("diet moved since the ancestor of day 16, tenth / half / nine tenths: %.0f / %.0f / %.0f points" % tuple(np.percentile(moved, (10, 50, 90))))
    return out


def grid(a):
    """the diet map: left to right from grass to plains, up the share of waste; 2.5-point squares"""
    s = a / a.sum(0)
    return np.histogram2d(s[2] + s[3], s[1] + s[3], bins=40, range=((0, 1), (0, 1)))[0]


def main():
    global ROW_W
    ROW_W = row_w()
    jobs = [("start, day 16", "bonding/stage1/s1-%s-free"), ("bodies, day 18, own short run", "spacing/day/s1-%s-free-real")] + END
    with ThreadPoolExecutor(4) as pool:
        W = dict(zip([j[0] for j in jobs], pool.map(lambda j: world(j[1] % WORLD), jobs)))
    S, keep = W["start, day 16"], {}
    with np.load("%s/bonding/stage1/s1-%s-free-genes-d16.npz" % (F, WORLD)) as z:
        assert np.array_equal(z["slot"], S["slot"]) and np.array_equal(z["way"], ways(S["eat"])), "start: labels differ"
    print("=====", WORLD)
    for kind, what in (("eat", "DIETS"), ("idle", "IDLE SHARES")):
        s = S[kind]
        base = [100 * (ways(s, c) == 3).mean() for c in CUTS]
        print("\n=== %s, %s" % (WORLD, what))
        for lab, _ in jobs:
            a = W[lab][kind]
            h, words = gap(a)
            keep["%s|%s|hist" % (kind, lab)], keep["%s|%s|map" % (kind, lab)], keep["%s|%s|n" % (kind, lab)] = h, grid(a), a.shape[1]
            own = [100 * (ways(a, c) == 3).mean() for c in CUTS]
            print("-- %s, %d alive" % (lab, a.shape[1]))
            print("   mean (tenth / half / nine tenths): %s" % spread(a))
            print("   fresh share from 0, per 5 points, %% of all: %s" % " ".join("%.1f" % v for v in h))
            print("   %s" % words)
            print("   own-waste eaters with the cut at %s %%: %s%s" % (CUTS, " ".join("%.1f" % v for v in own),
                  "" if lab == jobs[0][0] else " | rise %s" % " ".join("%+.1f" % (v - b) for v, b in zip(own, base))))
            if lab in dict(END):
                if "at" not in W[lab]:
                    W[lab]["at"] = back(dict(END)[lab] % WORLD, S, W[lab])
                for line in split(s, a, W[lab]["at"]):
                    print("   " + line)
    np.savez_compressed(OUT, **keep)


if __name__ == "__main__":
    main()
