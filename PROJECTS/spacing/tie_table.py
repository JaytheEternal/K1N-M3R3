# tie_table.py FOLDER [STEPS A DAY] [STEPS AFTER THE BIRTH, default half a day]: reads what tie_count.py wrote and compares tied and single by the coin toss at birth. Results are births of day 2.
import json, os, sys
import numpy as np
DIR, DAY = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 4300
WAYS = ("waste", "sun0", "sun2", "own", "broad")


def toss(y, w, p):
    """Difference the toss makes in y (tied minus single) among creatures of the same stay gene, its standard error, and the level of the single ones."""
    b = np.minimum((p * 50).astype(int), 49)
    n = np.maximum(np.bincount(b, minlength=50), 1)
    d = w - p
    r = y - (np.bincount(b, y, 50) / n)[b]
    k = (d * d).sum()
    e = (d * r).sum() / k
    u = d * (r - e * d)
    h = p * (1 - w)                                    # the same overlap weight for the level of the single ones
    return e, np.sqrt((u * u).sum()) / k, (h * y).sum() / h.sum()


def lines(c, s):
    """living descendants (itself included) of everybody at step s"""
    live = (c["born"] <= s) & ((c["died"] < 0) | (c["died"] > s))
    n = live.astype(np.int64)
    for q in reversed(LEVELS):
        q = q[c["born"][q] <= s]
        np.add.at(n, c["par"][q], n[q])
    return n, live


def show(lab, rows):
    e, se, m = (np.array([r[i] for r in rows]) for i in range(3))
    print("   %-34s single %.4f  tied - single %+.4f (%+.1f %%)  se %.4f  by window %s" % (lab, m.mean(), e.mean(), 100 * e.mean() / m.mean(), np.sqrt((se ** 2).sum()) / len(e), np.round(e, 3).tolist()))


for start in ("mixed", "spec"):
    for arm in ("today", "real", "shut"):
        f = os.path.join(DIR, "s1-%s-free-%s-ties" % (start, arm))
        if not os.path.exists(f + ".npz"):
            continue
        z, J = np.load(f + ".npz"), json.load(open(f + ".json"))
        c = {k: z[k] for k in ("par", "born", "died", "stay", "coin", "tied", "full", "way", "crowd", "deep")}
        marks, S = z["marks"].tolist() + [2 * DAY], z["sums"]
        n = len(c["par"])
        print("\n==", start, arm, "| creatures that ever lived", n, "| draws that don't fit", J["wrong"], "| move bills that don't fit", J["misfit"], "of", J["checked"], "| places", J["cap"])
        o = np.argsort(c["deep"], kind="stable")
        o = o[c["par"][o] >= 0]
        LEVELS = np.split(o, np.flatnonzero(np.diff(c["deep"][o])) + 1)
        # births, deaths, lengths of life
        alive = np.array([((c["born"] <= s) & ((c["died"] < 0) | (c["died"] > s))).sum() for s in range(0, 2 * DAY + 1, max(DAY // 20, 1))])
        print("   alive: most at a look %d" % alive.max())
        for d in (0, 1):
            m = alive[20 * d:20 * d + 21].mean()
            print("   day %d: mean alive %d, births per creature %.2f, deaths %.2f" % (d + 1, m, S[d * DAY:(d + 1) * DAY, 0].sum() / m, S[d * DAY:(d + 1) * DAY, 1].sum() / m))
        q = (c["born"] > DAY) & (c["born"] <= DAY + DAY // 2)
        L = np.where(c["died"][q] < 0, 30000, c["died"][q] - c["born"][q])
        print("   newborns of day 2, first half: still there after 50, 200, 500, 1000, 2000 steps %%: %s, middle life %d steps" % ([round(100 * float((L > a).mean()), 1) for a in (50, 200, 500, 1000, 2000)], np.median(L)))
        for g, lab in enumerate(WAYS):                     # by way of life, at every half day
            row = []
            for i in range(0, len(marks) - 1, 5):
                a = z["m%02d_way" % i] == g
                G = z["m%02d_genes" % i][a]
                row.append("%d / %.1f / %.3f / %.3f" % (a.sum(), 100 * (z["m%02d_ties" % i][a] > 0).mean(), G[:, 0].mean(), G[:, 2:].mean()))
            print("   %-6s creatures / tied %% / stay / idle genes, by half day: %s" % (lab, " | ".join(row)))
        # the toss
        H = int(sys.argv[3]) if len(sys.argv) > 3 else DAY // 2
        p = c["stay"] / 65536
        good = (c["coin"] >= 0) & (c["full"] == 0) & (p > 0) & (p < 1)
        W = DAY // 10
        order = np.lexsort((np.arange(n), c["par"]))
        res, byway, fine, kids_all = {}, {}, {}, np.bincount(c["par"][c["par"] >= 0], minlength=n)
        for s in [x for x in marks if x - H - W >= DAY]:
            k, live = lines(c, s)
            # what the parent leaves apart from this child, counted from the birth on: its count minus the lines of the children born up to now
            kk = np.where(c["born"][order] <= s, k[order], 0)
            cs = np.cumsum(kk)
            first = np.r_[True, c["par"][order][1:] != c["par"][order][:-1]]
            base = np.maximum.accumulate(np.where(first, cs - kk, 0))
            upto = np.zeros(n, np.int64)
            upto[order] = cs - base
            q = np.flatnonzero(good & (c["born"] > s - H - W) & (c["born"] <= s - H))
            born_by = np.bincount(c["par"][(c["par"] >= 0) & (c["born"] <= s)], minlength=n)
            rank = np.zeros(n, np.int64)
            one = np.ones(n, np.int64)[order]
            r = np.cumsum(one)
            rank[order] = r - np.maximum.accumulate(np.where(first, r - 1, 0))
            mum = c["par"][q]
            life = lambda who_, t: np.where(c["died"][who_] < 0, s, np.minimum(c["died"][who_], s)) - t
            Y = {"child: living descendants": k[q], "parent: others living": k[mum] - upto[q], "both": k[q] + k[mum] - upto[q],
                 "child: alive": live[q], "parent: alive": live[mum], "child: own children": born_by[q], "parent: later children": born_by[mum] - rank[q],
                 "child: steps lived": life(q, c["born"][q]), "parent: steps lived on": life(mum, c["born"][q]),
                 "child: lived 50 steps": life(q, c["born"][q]) > 50, "child: lived 500 steps": life(q, c["born"][q]) > 500}
            w = c["coin"][q].astype(float)
            for lab, y in Y.items():
                res.setdefault(lab, []).append(toss(y.astype(float), w, p[q]))
            for g, lab in enumerate(WAYS):
                for what in ("child: own children", "parent: later children", "child: steps lived"):
                    z_ = c["way"][q] == g
                    fine.setdefault(lab + ", " + what, []).append(toss(Y[what][z_].astype(float), w[z_], p[q][z_]))
                z_ = c["way"][q] == g
                byway.setdefault(lab, []).append(toss(Y["both"][z_].astype(float), w[z_], p[q][z_]))
            for lab, z_ in (("others on the square 0-5", c["crowd"][q] < 6), ("6-10", (c["crowd"][q] > 5) & (c["crowd"][q] < 11)), ("11 and more", c["crowd"][q] > 10)):
                byway.setdefault(lab, []).append(toss(Y["both"][z_].astype(float), w[z_], p[q][z_]))
        if res:
            print("   THE TOSS, %d steps after the birth" % H)
        for lab, r in res.items():
            show(lab, r)
        print("   both, by way of life and by crowd at birth")
        for lab, r in byway.items():
            show(lab, r)
        for lab, r in fine.items():
            show(lab, r)
        # everybody alive at a mark, in the group it had then, half a day on
        for day in (0, 1):
            rows, sel, ways_ = [], [], []
            for i, s in enumerate(marks[:-1]):
                if not (day * DAY <= s and s + H <= (day + 1) * DAY):
                    continue
                k, live = lines(c, s + H)
                ids = z["m%02d_id" % i]
                old = np.bincount(c["par"][(c["par"] >= 0) & (c["born"] <= s)], k[(c["par"] >= 0) & (c["born"] <= s)], n)   # lines of the children it had before
                y = (k - old)[ids]
                kid = (np.bincount(c["par"][(c["par"] >= 0) & (c["born"] <= s + H)], minlength=n) - np.bincount(c["par"][(c["par"] >= 0) & (c["born"] <= s)], minlength=n))[ids]
                t, wy, G, en = z["m%02d_ties" % i] > 0, z["m%02d_way" % i], z["m%02d_genes" % i].astype(float), z["m%02d_energy" % i] / 2 ** 20
                one = []
                for g in range(5):                         # the gene's effect within each way of life: stay, then the eight idle genes
                    a = wy == g
                    one.append(np.linalg.lstsq(np.column_stack([G[a], np.ones(a.sum())]), y[a], rcond=None)[0][[0] + list(range(2, 10))])
                ways_.append(one)
                rows.append([[live[ids][a].mean(), kid[a].mean(), y[a].mean(), en[a].mean()] for a in (t, ~t)])
                X = np.column_stack([G] + [wy == g for g in range(5)]).astype(float)
                sel.append(np.linalg.lstsq(X, y, rcond=None)[0][:10])
            if rows:
                R, B = np.mean(rows, axis=0), np.mean(sel, axis=0)
                print("   day %d, groups fixed: tied / single: alive after half a day %.4f / %.4f, children %.3f / %.3f, living descendants %.3f / %.3f, energy then %.3f / %.3f" % (
                    day + 1, *[R[a][i] for i in range(4) for a in (0, 1)]))
                print("   day %d, descendants in half a day for a gene of 1 against 0: stay %+.3f, valve %+.3f, idle genes %s (spread %.3f)" % (day + 1, B[0], B[1], np.round(B[2:], 3).tolist(), np.sqrt((B[2:] ** 2).mean())))
                M = np.mean(ways_, axis=0)
                print("      the same within each way of life, stay (spread of the idle genes): %s" % ", ".join("%s %+.3f (%.3f)" % (WAYS[g], M[g, 0], np.sqrt((M[g, 1:] ** 2).mean())) for g in range(5)))
        # energy, by the toss and by the bills
        K = [k for k in J["looks"] if k["s"] > DAY]
        for role, lab in ((0, "the child"), (1, "the parent")):
            T = np.array([k["toss%d" % role] for k in K]).sum(axis=0)
            for a, lo in enumerate(J["ages"]):
                v = T[a][:, 1:] / np.maximum(T[a][:, :1], 1e-9)
                print("   per step, %s, from %d steps after the birth, tied / single: %s" % (lab, lo, ", ".join("%s %.5f / %.5f" % (x, v[1][i], v[0][i]) for i, x in enumerate(K[0]["what"]))))
        for lab in ("tied", "tied_near", "tied_far", "single"):
            a = np.array([k[lab] for k in K]).sum(axis=0)
            print("   bill per step, %-9s n %d: eaten %.5f, shared %+.5f, moving %.5f, without any pull %.5f, without the push inside one square %.5f, others %.2f" % (lab, a[0], *(a[1:] / a[0])))
        a = np.array([k["crowd"] for k in K]).sum(axis=0)
        print("   bill of tied ones by others on the square (0-5, 6-10, 11+): moving, without pull, without the push: %s" % np.round(a[:, 1:] / a[:, :1], 5).tolist())
