# globe_walkers.py -- the toy of walkers.py with directions from the globe: does the repair move the crowds somewhere else?
# Arms: A the push stays in face directions (today), T exact east and north by table, R only a turn (right angles kept, wrong near corners).
# python -B PROJECTS/lines/globe_walkers.py SAVE.kin [steps ...]     (processor only; the save only supplies the families' headings)
import sys

import numpy as np

from lines import gg, read


def table(geom):
    """(S, 2, 2): a step in squares (u, v) -> (east, north), its determinant 1, so the way back is exact."""
    N = geom["N"]
    f, x, y = np.indices((6, N, N)).reshape(3, -1)
    X, Y = np.tan(gg.angles(x, N)), np.tan(gg.angles(y, N))
    d = geom["centre"]
    eu, ev = gg.FRAMES[f, 1].astype(float), gg.FRAMES[f, 2].astype(float)
    east = np.stack([-d[:, 1], d[:, 0], np.zeros(len(d))], 1) / np.hypot(d[:, 0], d[:, 1])[:, None]
    north = np.cross(d, east)
    tu = (1 + X * X)[:, None] * (eu - d * (d * eu).sum(1)[:, None])
    tv = (1 + Y * Y)[:, None] * (ev - d * (d * ev).sum(1)[:, None])
    J = np.stack([np.stack([(tu * east).sum(1), (tv * east).sum(1)], 1), np.stack([(tu * north).sum(1), (tv * north).sum(1)], 1)], 1)
    return J / np.sqrt(np.linalg.det(J))[:, None, None]


def main():
    d = read(sys.argv[1])
    steps = [int(s) for s in sys.argv[2:]] or [456]
    p, N, L = d["p"], d["p"].N, d["p"].N << 16
    EM, geom = gg.build_edge_map(), gg.build_geom(N)
    J = table(geom)
    print("table: largest entry %.3f, longest step %.3f times, skew at most %.1f degrees" % (np.abs(J).max(), np.linalg.norm(J, 2, axis=(1, 2)).max(),
          np.degrees(np.arcsin(np.abs((J[:, :, 0] * J[:, :, 1]).sum(1) / np.linalg.norm(J[:, :, 0], axis=1) / np.linalg.norm(J[:, :, 1], axis=1)).max()))))
    U, _, Vt = np.linalg.svd(J)
    back = dict(T=np.linalg.inv(J), R=np.swapaxes(U @ Vt, 1, 2), A=np.broadcast_to(np.eye(2), J.shape))
    x, y = d["pu"] >> 16, d["pv"] >> 16
    inner = (np.minimum(np.minimum(x, N - 1 - x), np.minimum(y, N - 1 - y)) >= 10) & (d["face"] < 4)     # side faces: u is about east
    with np.load(sys.argv[1]) as z:
        _, fam = np.unique(z["fam"], return_inverse=True)
    k = np.bincount(fam[inner], minlength=fam.max() + 1)
    h = np.stack([np.bincount(fam[inner], d[c][inner], k.size) for c in ("vu", "vv")], 1) / np.maximum(k, 1)[:, None]
    a = geom["area"] / geom["area"].mean()
    xs, ys = np.indices((6, N, N)).reshape(3, -1)[1:]
    near = np.minimum(xs, N - 1 - xs) + np.minimum(ys, N - 1 - ys)
    polar = np.degrees(np.arccos(np.abs(geom["centre"][:, 2]))) / (90.0 / N)                         # squares from a pole
    n, damp = 100000, p.vd16 / 65536
    for arm in "ATR":
        rng = np.random.default_rng(2)
        push = h[rng.choice(fam[k[fam] >= 30], n)] * (1 - damp)
        start = rng.choice(6 * N * N, n, p=geom["area"] / geom["area"].sum())
        f, pu, pv = start // (N * N), ((start // N % N) << 16) + 32768, ((start % N) << 16) + 32768
        v = np.zeros((n, 2), np.int64)
        for t in range(1, max(steps) + 1):
            sq = (f * N + (pu >> 16)) * N + (pv >> 16)
            go = np.einsum("nij,nj->ni", back[arm][sq], push)
            v = (v * damp + go + rng.normal(0, p.n16, (n, 2))).astype(np.int64)
            sp = np.hypot(v[:, 0], v[:, 1])
            v = np.where((sp > p.vmax16)[:, None], v * (p.vmax16 / np.maximum(sp, 1))[:, None], v).astype(np.int64)
            f, pu, pv, vu, vv = gg.cross(EM, f, pu + v[:, 0], pv + v[:, 1], v[:, 0], v[:, 1], L)
            v = np.stack([vu, vv], 1)
            if t not in steps:
                continue
            c = np.bincount((f * N + (pu >> 16)) * N + (pv >> 16), minlength=6 * N * N)
            g, q = (c / a).reshape(6, N, N), {0: [0, 0], 90: [0, 0], 180: [0, 0]}
            for ff in range(6):
                for s in range(4):
                    st = lambda w: [g[ff, N - 1 - w, :], g[ff, w, :], g[ff, :, N - 1 - w], g[ff, :, w]][s]
                    r = q[{1: 0, 0: 90, -1: 180}[int(EM[ff, s, 3])]]
                    r[0] += (st(0) + st(1)).sum() / 2
                    r[1] += sum(st(w).sum() for w in (10, 11, 12, 13)) / 4
            mean = lambda m: c[m].sum() / a[m].sum() / (n / a.sum())
            print("%s step %5d  edges %s | corners %.2f | poles <4: %.2f  4-8: %.2f  8-16: %.2f" % (
                arm, t, "  ".join("%d: %.2f" % (w, r[0] / r[1]) for w, r in q.items()), mean(near < 8),
                mean(polar < 4), mean((polar >= 4) & (polar < 8)), mean((polar >= 8) & (polar < 16))), flush=True)


main()
