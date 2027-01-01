# tie_checks.py FILE-ties.npz...: the free checks Claude-Null asked for in answer 43, on the counts tie_count.py saved. Births of day 2.
import sys
import numpy as np
DAY, H = 4300, 2150
W5 = ("waste", "grass", "plains", "own", "everything")


def toss(y, w, p, fam):
    """tied minus single among equal stay genes, and its error with whole families (everyone from one creature of the list before the births) kept together"""
    b = np.minimum((p * 50).astype(int), 49)
    d, n = w - p, np.maximum(np.bincount(b, minlength=50), 1)
    r = y - (np.bincount(b, y, 50) / n)[b]
    k = (d * d).sum()
    e = (d * r).sum() / k
    u = np.bincount(fam, d * (r - e * d))
    h = p * (1 - w)
    m = (h * y).sum() / h.sum()
    return e, np.sqrt((u * u).sum()) / k, m


for f in sys.argv[1:]:
    z = np.load(f)
    par, born, died, coin, full, deep = (z[k] for k in ("par", "born", "died", "coin", "full", "deep"))
    p = z["stay"] / 65536
    n, ids = len(par), np.arange(len(par))
    print("\n==", f.replace("\\", "/").split("/")[-1])
    marks = z["marks"].tolist()
    kid = ids[par >= 0]
    o = np.lexsort((kid, par[kid]))
    ko, po = kid[o], par[kid][o]
    first = np.r_[True, po[1:] != po[:-1]]
    rank = np.zeros(n, np.int32)
    rank[ko] = np.arange(len(ko)) - np.maximum.accumulate(np.where(first, np.arange(len(ko)), 0))    # children the parent had before this one
    t1 = np.full(n, 32000, np.int32)
    t1[po[first]] = born[ko[first]]
    t1 = t1 - born                                                                                 # steps from the own birth to the first child
    good = (coin >= 0) & (full == 0) & (p > 0) & (p < 1)
    res = {}
    for i, s0 in enumerate(marks):
        s = s0 + marks[1]
        if s0 < DAY or s + H > 2 * DAY:
            continue
        q = np.flatnonzero(good & (born > s0) & (born <= s))
        a = q.copy()
        while True:
            up = born[a] > s0
            if not up.any():
                break
            a[up] = par[a[up]]
        slot = np.full(n, -1, np.int32)
        L = z["m%02d_id" % i]
        slot[L] = np.arange(len(L))
        mum = par[q]
        there = slot[mum]                                                                          # parents that were on the list
        kids = np.bincount(par[kid][born[kid] <= s + H], minlength=n)
        w = coin[q].astype(float)
        Y = {"before the birth: parent's earlier children": rank[q], "before the birth: parent's age": born[q] - born[mum], "before the birth: others on the square": z["crowd"][q],
             "child: own children": kids[q], "parent: later children": kids[mum] - rank[q] - 1}
        for lab, y in Y.items():
            res.setdefault(lab, []).append(toss(y.astype(float), w, p[q], a))
        y = np.minimum(t1[q], died[q].astype(np.int64) - born[q] + 40000 * (died[q] < 0))
        for c in (100, 200, 300, 500):
            res.setdefault("child: first child within %d steps" % c, []).append(toss((t1[q] <= c).astype(float), w, p[q], a))
        had = t1[q] <= H
        res.setdefault("child: steps to the first child (those with one)", []).append(toss(t1[q][had].astype(float), w[had], p[q][had], a[had]))
        k = there >= 0
        en, ti = z["m%02d_energy" % i] / 2 ** 20, z["m%02d_ties" % i]
        res.setdefault("before the birth: parent's energy on the list", []).append(toss(en[there[k]], w[k], p[q][k], a[k]))
        for lo, hi in ((0, 0), (1, 1), (2, 2), (3, 5)):
            m = k & (ti[np.maximum(there, 0)] >= lo) & (ti[np.maximum(there, 0)] <= hi)
            for what, yy in (("child: own children", kids[q]), ("parent: later children", kids[mum] - rank[q] - 1)):
                res.setdefault("parent had %d-%d ties, %s" % (lo, hi, what), []).append(toss(yy[m].astype(float), w[m], p[q][m], a[m]))
    for lab, r in res.items():
        r = np.array(r)
        print("   %-52s single %8.4f  tied - single %+.4f = %+.1f %% (error by family %.1f)" % (lab, r[:, 2].mean(), r[:, 0].mean(), 100 * r[:, 0].mean() / r[:, 2].mean(), 100 * np.sqrt((r[:, 1] ** 2).sum()) / len(r) / r[:, 2].mean()))
    # does the share tied follow the stay gene alone? and does selection on the gene give the fall that is seen?
    b = np.r_[0, .05, .1, .2, .3, .4, .5, .6, .7, .8, .9, 1.0001]
    for i in (0, 9, 19):
        g, ti = z["m%02d_genes" % i][:, 0], z["m%02d_ties" % i] > 0
        h = np.digitize(g, b) - 1
        print("   mark %d, tied %% by stay (%s): %s" % (marks[i], " ".join("%.2f" % x for x in b[:-1]), np.round(100 * np.bincount(h, ti, 11) / np.bincount(h, minlength=11), 0).astype(int).tolist()))
    S = z["sums"]
    for lab, a, c in (("day 1", 0, DAY), ("day 2", DAY, 2 * DAY)):
        x = S[a:c].sum(axis=0)
        print("   %s: of 100 children tied at birth %.1f; ties made %d, ended by death %d, snapped %d" % (lab, 100 * x[2] / x[0], x[2], x[3], x[4]))
    levels = [q for q in np.split(kid[np.argsort(deep[kid], kind="stable")], np.flatnonzero(np.diff(np.sort(deep[kid]))) + 1)]
    for i in range(0, 20, 5):
        s, e = marks[i], min(marks[i] + H, marks[-1])
        k = ((born <= e) & ((died < 0) | (died > e))).astype(np.int64)
        for q in reversed(levels):
            q = q[(born[q] <= e) & (born[q] > s)]
            np.add.at(k, par[q], k[q])
        L, G, wy = z["m%02d_id" % i], z["m%02d_genes" % i], z["m%02d_way" % i]
        end = z["m%02d_genes" % marks.index(e)]
        y = k[L] / k[L].mean()
        out = [float((y * (G[:, c] - G[:, c].mean())).mean()) for c in (0, 2, 3, 4, 5, 6, 7, 8, 9)]
        print("   steps %d to %d: stay %.3f -> %.3f; of that, lines with more stay leaving fewer or more: %+.3f (eight idle genes: %s)" % (s, e, G[:, 0].mean(), end[:, 0].mean(), out[0], " ".join("%+.3f" % v for v in out[1:])))
