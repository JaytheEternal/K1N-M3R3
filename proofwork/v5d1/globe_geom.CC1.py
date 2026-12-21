# globe_geom.py -- G1 cube-sphere geometry (SPEC-G1-globe.md sections 3, 3a).
# Builds everything ONCE in float64 numpy, then rounds to the integer tables the
# sim uses.  numpy + math only.

import argparse
import math
import sys
import time

import numpy as np

DEBUG = "--ggdebug" in sys.argv

# Face frames, right handed (e_u x e_v = n).  FRAMES[f, 0] = n, [f, 1] = e_u, [f, 2] = e_v.
FRAMES = np.array([
    # f0  n=+x : u = +y (east), v = +z (north)
    [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
    # f1  n=+y : u = -x
    [[0, 1, 0], [-1, 0, 0], [0, 0, 1]],
    # f2  n=-x
    [[-1, 0, 0], [0, -1, 0], [0, 0, 1]],
    # f3  n=-y
    [[0, -1, 0], [1, 0, 0], [0, 0, 1]],
    # f4  n=+z (north pole face)
    [[0, 0, 1], [0, 1, 0], [-1, 0, 0]],
    # f5  n=-z (south pole face)
    [[0, 0, -1], [0, 1, 0], [1, 0, 0]],
], dtype=np.int64)


def side_axis(f, d):
    """Outward axis of side d (0=+u, 1=-u, 2=+v, 3=-v) of face f: +e_u, -e_u, +e_v, -e_v."""
    d = int(d)
    if d == 0:
        return FRAMES[int(f), 1]
    if d == 1:
        return -FRAMES[int(f), 1]
    if d == 2:
        return FRAMES[int(f), 2]
    return -FRAMES[int(f), 2]


def build_edge_map():
    """EM[6, 4, 7] int32: EM[f, d] = (nf, d', rev, R00, R01, R10, R11), found from FRAMES."""
    EM = np.zeros((6, 4, 7), dtype=np.int32)
    for f in range(6):
        for d in range(4):
            a = side_axis(f, d)
            nf = int(np.flatnonzero(np.all(FRAMES[:, 0] == a, axis=1))[0])
            dp = [dd for dd in range(4) if np.array_equal(side_axis(nf, dd), FRAMES[f, 0])][0]
            t = FRAMES[f, 2] if d in (0, 1) else FRAMES[f, 1]
            tp = FRAMES[nf, 2] if dp in (0, 1) else FRAMES[nf, 1]
            assert np.array_equal(tp, t) or np.array_equal(tp, -t)
            rev = int(np.array_equal(tp, -t))

            def img(b):
                if np.array_equal(b, t) or np.array_equal(b, -t):
                    return b
                if np.array_equal(b, a):
                    return -FRAMES[f, 0]
                if np.array_equal(b, -a):
                    return FRAMES[f, 0]
                raise ValueError("basis vector is neither +-t nor +-a")

            iu = img(FRAMES[f, 1])
            iv = img(FRAMES[f, 2])
            eu, ev = FRAMES[nf, 1], FRAMES[nf, 2]
            R = np.array([[float(np.dot(iu, eu)), float(np.dot(iv, eu))],
                          [float(np.dot(iu, ev)), float(np.dot(iv, ev))]])
            assert np.all(np.isin(R, (-1, 0, 1))) and int(round(np.linalg.det(R))) == 1
            EM[f, d] = (nf, dp, rev, R[0, 0], R[0, 1], R[1, 0], R[1, 1])
    return EM


def _cross_side(EM, f, d, a, b, vu, vv, Lr, mask):
    """One crossing round for the masked points (arrays broadcast to one shape)."""
    nf = EM[f, d, 0]
    dp = EM[f, d, 1]
    rev = EM[f, d, 2]
    R00, R01, R10, R11 = EM[f, d, 3], EM[f, d, 4], EM[f, d, 5], EM[f, d, 6]
    vside = (d == 2) | (d == 3)                 # v sides: out coord is b, along is a
    k = np.where(vside, b, a)                   # out coordinate
    s = np.where(vside, a, b)                   # along coordinate
    o = np.where(k >= Lr, k - Lr, -1 - k)       # overflow >= 0
    inward = np.where((dp == 1) | (dp == 3), o, Lr - 1 - o)
    along = np.where(rev == 1, Lr - 1 - s, s)
    u_in = (dp == 0) | (dp == 1)                # inward axis is nf's u?
    na = np.where(u_in, inward, along)
    nb = np.where(u_in, along, inward)
    nvu = R00 * vu + R01 * vv
    nvv = R10 * vu + R11 * vv
    return (np.where(mask, nf, f), np.where(mask, na, a), np.where(mask, nb, b),
            np.where(mask, nvu, vu), np.where(mask, nvv, vv))


def cross(EM, f, a, b, vu, vv, Lr):
    """Crossing map: (f, a, b, vu, vv) int64 arrays of one shape; inputs copied, never modified."""
    f, a, b, vu, vv = np.broadcast_arrays(np.asarray(f, np.int64), np.asarray(a, np.int64),
                                          np.asarray(b, np.int64), np.asarray(vu, np.int64),
                                          np.asarray(vv, np.int64))
    f = np.array(f); a = np.array(a); b = np.array(b); vu = np.array(vu); vv = np.array(vv)
    for _ in range(3):                          # at most 2 crossings, plus a safety pass
        mu = (a < 0) | (a >= Lr)                # u side first
        if mu.any():
            d = np.where(a >= Lr, 0, 1)
            f, a, b, vu, vv = _cross_side(EM, f, d, a, b, vu, vv, Lr, mu)
        mv = (~mu) & ((b < 0) | (b >= Lr))      # then the v side
        if mv.any():
            d = np.where(b >= Lr, 2, 3)
            f, a, b, vu, vv = _cross_side(EM, f, d, a, b, vu, vv, Lr, mv)
    ok = (a >= 0) & (a < Lr) & (b >= 0) & (b < Lr)
    if not ok.all():
        i = int(np.flatnonzero(~ok)[0])
        raise AssertionError(f"cross out of range at {i}: f={f[i]} a={a[i]} b={b[i]} Lr={Lr}")
    return f, a, b, vu, vv


def angles(k, Lr):
    """Square centre angles: (k + 0.5) * (pi/2) / Lr - pi/4 (k may be outside [0, Lr))."""
    return (np.asarray(k, dtype=np.float64) + 0.5) * (math.pi / 2) / float(Lr) - math.pi / 4


def pos_to_dir(f, a, b, Lr):
    """Unit directions of the points (f, a, b) on the equiangular grid (f may be an array)."""
    f, a, b = np.broadcast_arrays(np.asarray(f, np.int64), np.asarray(a, np.int64),
                                  np.asarray(b, np.int64))
    fi = np.asarray(f, dtype=np.int64)
    n, eu, ev = FRAMES[fi][..., 0], FRAMES[fi][..., 1], FRAMES[fi][..., 2]
    p = (n + np.tan(angles(a, Lr))[..., None] * eu + np.tan(angles(b, Lr))[..., None] * ev)
    return p / np.linalg.norm(p, axis=-1, keepdims=True)


def _gc_angle(p, q):
    """Great-circle angle between unit-vector rows: atan2(|p x q|, p . q)."""
    return np.arctan2(np.linalg.norm(np.cross(p, q, axis=-1), axis=-1),
                      np.sum(p * q, axis=-1))


def build_geom(N, d16=6554, init_amount=0.01 * 2 ** 20, verbose=False):
    t0 = time.perf_counter()
    S = 6 * N * N
    EM = build_edge_map()
    Abar = 4.0 * math.pi / S

    # square indices in sq order: sq = f*N*N + x*N + y
    f, x, y = np.indices((6, N, N)).reshape(3, -1)

    # boundary angles / tangents (boundary index i -> angle i*(pi/2)/N - pi/4)
    bi = np.arange(N + 1, dtype=np.float64) * (math.pi / 2) / N - math.pi / 4
    Tb = np.tan(bi)
    X0, X1, Y0, Y1 = Tb[:N], Tb[1:], Tb[:N], Tb[1:]

    def C(X, Y):
        return np.arctan(X * Y / np.sqrt(1.0 + X * X + Y * Y))

    area = (C(X1[x], Y1[y]) - C(X0[x], Y1[y]) - C(X1[x], Y0[y]) + C(X0[x], Y0[y]))
    area_sum = float(area.sum() / (4.0 * math.pi))
    area_ratio = float(area.max() / area.min())
    centre = pos_to_dir(f, x, y, N)

    # neighbours (crossing of the 4 offsets, velocity 0) and the side that points back
    base = np.array([1, 0, 3, 2], dtype=np.int64)
    nbr = np.empty((S, 4), dtype=np.int64)
    rdir = np.empty((S, 4), dtype=np.int64)
    zero = np.zeros(S, dtype=np.int64)
    for d, (oa, ob) in enumerate(((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1))):
        nf, na, nb = cross(EM, f, oa, ob, zero, zero, N)[:3]
        nbr[:, d] = nf * N * N + na * N + nb
        rdir[:, d] = np.where(nf != f, EM[f, d, 1], base[d])
        if N == 16:
            land = pos_to_dir(nf, na, nb, N)
            cont = pos_to_dir(f, oa, ob, N)
            dev = _gc_angle(land, cont)
            i = int(np.argmax(dev))
            print(f"DBG d={d} maxdev={float(dev[i]):.4f} i={i} f={int(f[i])} x={int(x[i])} "
                  f"y={int(y[i])} oa={int(oa[i])} ob={int(ob[i])} nf={int(nf[i])} "
                  f"na={int(na[i])} nb={int(nb[i])} nchg={int((nf != f).sum())}")

    if N == 16:
        mm = N // 2
        for fi in range(6):
            sqs = [fi * N * N + xx * N + yy for xx in (mm - 1, mm) for yy in (mm - 1, mm)]
            v = centre[sqs].mean(axis=0)
            v = v / np.linalg.norm(v)
            print(f"DBGP f={fi} v={v.round(4)} want={FRAMES[fi, 0]} sqs={sqs}")

    # Ce = Le / de per directed side, then symmetrise from the lower square index
    def dir_at(fi, i, j):
        n, eu, ev = FRAMES[fi][..., 0], FRAMES[fi][..., 1], FRAMES[fi][..., 2]
        p = n + Tb[i][..., None] * eu + Tb[j][..., None] * ev
        return p / np.linalg.norm(p, axis=-1, keepdims=True)

    sides = (((x + 1, y), (x + 1, y + 1)), ((x, y), (x, y + 1)),
             ((x, y + 1), (x + 1, y + 1)), ((x, y), (x + 1, y)))
    Ce = np.empty((S, 4), dtype=np.float64)
    for d, ((i1, j1), (i2, j2)) in enumerate(sides):
        p1, p2 = dir_at(f, i1, j1), dir_at(f, i2, j2)
        c1 = centre[nbr[:, d]]
        Le = _gc_angle(p1, p2)
        de = _gc_angle(centre, c1)
        Ce[:, d] = Le / de
    sym = Ce.copy()
    rows = np.arange(S)
    for d in range(4):
        t = nbr[:, d]
        lo = t < rows
        sym[lo, d] = Ce[t[lo], rdir[lo, d]]
    Ce = sym
    Cbar = float(Ce.mean())

    # integer tables
    wself = np.rint(d16 * (Ce / Cbar) * (Abar / area)[:, None]).astype(np.uint32)
    win = wself[nbr, rdir]
    nq = np.rint(32768.0 * centre).astype(np.int32)
    aq = np.rint(4096.0 * area / Abar).astype(np.uint32)
    init_q = np.rint(init_amount * area / Abar).astype(np.uint32)

    if verbose:
        print(f"geom N={N} S={S} area_ratio={area_ratio:.6f} area_sum={area_sum:.12f} "
              f"wself_max_sum={int(wself.sum(axis=1).max())} secs={time.perf_counter() - t0:.1f}")

    return {"N": int(N), "S": int(S), "EM": EM, "area": area, "centre": centre, "Ce": Ce,
            "nbr": nbr.astype(np.uint32), "rdir": rdir.astype(np.uint32),
            "wself": wself, "win": win, "nq": nq, "aq": aq, "init_q": init_q,
            "area_ratio": area_ratio, "area_sum": area_sum}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--N", type=int, default=320)
    args = ap.parse_args()
    build_geom(args.N, verbose=True)
