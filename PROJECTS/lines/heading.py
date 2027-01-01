# heading.py -- is the crowd at the cube's edges made by creatures that keep "the same way" in the face's own axes?
# A family's usual heading is read ONLY from members far from every edge. Then, edge by edge, families whose heading points INTO the
# edge from both sides are compared with families that should pass or leave.
# python -B PROJECTS/lines/heading.py SAVE.kin [SAVE.kin ...]
import sys

import numpy as np

from lines import gc, gg, read

OUT = np.array([[1, 0], [-1, 0], [0, 1], [0, -1]], float)   # outward of side d in the face's own (u, v)


def main(path):
    d = read(path)
    N = d["p"].N
    S = 6 * N * N
    g = gg.build_geom(N)
    EM, area = g["EM"], g["area"] / g["area"].mean()
    with np.load(path) as z:
        fam = z["fam"].astype(np.int64)
    V = np.stack([d["vu"], d["vv"]], 1) / 65536.0
    x, y = d["pu"] >> 16, d["pv"] >> 16
    rim = np.minimum(np.minimum(x, N - 1 - x), np.minimum(y, N - 1 - y))
    _, fam = np.unique(fam, return_inverse=True)
    nf = fam.max() + 1
    inner = rim >= 10
    print("\n%s step %d alive %d families %d" % (path[-34:], d["t"], fam.size, nf))

    def mean(m):
        k = np.bincount(fam[m], minlength=nf)
        return np.stack([np.bincount(fam[m], V[m, a], nf) for a in (0, 1)], 1) / np.maximum(k, 1)[:, None], k

    # 1. the same family on two halves of the world: does its heading agree in face axes?
    hs, ks = zip(*[mean(inner & (d["face"] == f)) for f in range(6)])
    for name, turn in (("same way in face axes", False), ("same way on the globe (edge rotation applied)", True)):
        num = den = 0.0
        for f in range(6):
            for s in range(4):
                o = EM[f, s, 0]
                ok = (ks[f] >= 20) & (ks[o] >= 20)
                a = hs[f][ok]
                R = EM[f, s, 3:].reshape(2, 2)
                if np.array_equal(R, np.eye(2, dtype=int)):
                    continue                      # no turn: the two ideas say the same there
                if turn:
                    a = a @ R.T
                b = hs[o][ok]
                w = np.minimum(ks[f], ks[o])[ok]
                num += (w * (a * b).sum(1)).sum()
                den += (w * np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1)).sum()
        print("  agreement across turned edges, %-46s %.2f" % (name, num / den))
    h, k = mean(inner)
    good = k >= 30
    speed = np.linalg.norm(h, axis=1)
    # 2. crowding at each edge, split by what the heading predicts
    want = {}
    for f in range(6):
        for s in range(4):
            of, os_ = EM[f, s, 0], EM[f, s, 1]
            if (of, os_) < (f, s):
                continue
            R = EM[f, s, 3]
            a, b = h @ OUT[s], h @ OUT[os_]
            cls = np.where(a * b < 0, 1, np.where(a > 0, 0, 2))      # 0 into the edge from both sides, 1 passes, 2 away from both
            cls[~good] = 9
            line = "  edge %d%s-%d%s turn %-3d" % (f, "+u -u +v -v".split()[s], of, "+u -u +v -v".split()[os_], {1: 0, 0: 90, -1: 180}[int(R)])
            dist = np.full(fam.size, 99)
            for ff, ss in ((f, s), (of, os_)):
                m = d["face"] == ff
                dd = (N - 1 - x, x, N - 1 - y, y)[ss]
                other = (np.minimum(y, N - 1 - y) if ss < 2 else np.minimum(x, N - 1 - x)) >= 10
                dist[m & other] = np.minimum(dist, dd)[m & other]
            ar = area.reshape(6, N, N)
            near_a = np.mean([ar[f, q, N // 2] for q in (0, 1)])
            far_a = np.mean([ar[f, q, N // 2] for q in (10, 11, 12, 13)])
            n, r = (dist <= 1), (dist >= 10) & (dist <= 13)
            tot = (n.sum() / 2 / near_a) / max(r.sum() / 4 / far_a, 1)
            line += " all %5.2f |" % tot
            for c, nm in ((0, "into"), (1, "pass"), (2, "away")):
                sel = cls[fam] == c
                A, B = (n & sel).sum(), (r & sel).sum()
                line += " %s %5.2f (%d/%d)" % (nm, (A / 2 / near_a) / max(B / 4 / far_a, 1e-9) if B else 0, A, B)
                q = want.setdefault(({1: 0, 0: 90, -1: 180}[int(R)], nm), [0, 0])
                q[0] += A / 2 / near_a
                q[1] += B / 4 / far_a
            print(line)
    print("  together:", "  ".join("turn %d %s %.2f" % (t, nm, v[0] / max(v[1], 1e-9)) for (t, nm), v in sorted(want.items())))
    print("  share of creatures within 2 squares of a turned edge: %.1f %%" % (100 * np.mean(
        (rim <= 1) & ((d["face"] >= 4) | (np.minimum(y, N - 1 - y) <= 1)))), " (share of squares there: %.1f %%)" % (100 * (4 * 2 * 2 * N + 2 * 4 * 2 * N) / S))


if __name__ == "__main__":
    for path in sys.argv[1:]:
        main(path)
