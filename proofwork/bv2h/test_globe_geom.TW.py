# test_globe_geom.py -- fixed G1 geometry tests (SPEC-G1-globe.md section 8a).
# Plain Python 3.13 + numpy, no pytest. Layout as gpu\test_world.py.

import math
import sys
import time

import numpy as np

import globe_geom as gg

FAILS = 0

U = 65536


def check(name, ok, reason=""):
    global FAILS
    if ok:
        print(f"PASS {name}")
    else:
        print(f"FAIL {name}: {reason}")
        FAILS += 1


cache = {}


def geom(N):
    if N not in cache:
        cache[N] = gg.build_geom(N)
    return cache[N]


def ang(p, q):
    # great-circle angle between unit-vector rows
    return np.arctan2(np.linalg.norm(np.cross(p, q), axis=-1), np.sum(p * q, axis=-1))


def single_points(rng, Lr, unit, n):
    # shared random draw for T4 single round trips (returns f, a, b, vu, vv)
    f = rng.integers(0, 6, n)
    d = rng.integers(0, 4, n)
    s0 = rng.integers(0, Lr, n)
    top = (d == 0) | (d == 2)
    hi_k = rng.integers(Lr - 3 * unit, Lr, n)
    lo_k = rng.integers(0, 3 * unit, n)
    k0 = np.where(top, hi_k, lo_k)
    o = rng.integers(0, 2 * unit + 1, n)
    m = np.where(top, (Lr - k0) + o, -(k0 + 1 + o))
    t = rng.integers(-2 * unit, 2 * unit + 1, n)
    keep = (s0 + t >= 0) & (s0 + t < Lr)
    f = f[keep]
    d = d[keep]
    s0 = s0[keep]
    k0 = k0[keep]
    m = m[keep]
    t = t[keep]
    ab = (d == 0) | (d == 1)
    a = np.where(ab, k0, s0)
    b = np.where(ab, s0, k0)
    vu = np.where(ab, m, t)
    vv = np.where(ab, t, m)
    return f, a, b, vu, vv


# ---------------------------------------------------------------- parts


def part_T1_areas():
    for N in (16, 320):
        g = geom(N)
        area = g["area"]
        print(f"info area_ratio N={N} {g['area_ratio']:.6f}")
        check(f"T1 area_sum N={N}", abs(g["area_sum"] - 1) < 1e-9,
              f"area_sum={g['area_sum']!r}")
        check(f"T1 areas_positive N={N}", bool(np.all(area > 0)), "some area <= 0")
        check(f"T1 sum_4pi N={N}", abs(float(area.sum()) - 4 * math.pi) < 1e-9 * 4 * math.pi,
              f"sum={float(area.sum())!r}")
        if N == 320:
            check("T1 area_ratio_range N=320", 1.39 < g["area_ratio"] < 1.43,
                  f"area_ratio={g['area_ratio']!r}")


def part_T2_symmetry():
    for N in (16, 320):
        g = geom(N)
        S = g["S"]
        nbr = g["nbr"]
        rdir = g["rdir"]
        check(f"T2 nbr_in_range N={N}", bool(np.all(nbr < S)), "some nbr >= S")
        check(f"T2 rdir_range N={N}", bool(np.all(rdir <= 3)), "some rdir > 3")
        back = nbr[nbr, rdir]
        check(f"T2 nbr back-link N={N}",
              bool(np.all(back == np.arange(S, dtype=nbr.dtype)[:, None])),
              "nbr[nbr[s,d], rdir[s,d]] != s somewhere")
        xs = np.arange(1, N - 1)
        X, Y = np.meshgrid(xs, xs, indexing="ij")
        s = np.stack([f * N * N + X * N + Y for f in range(6)])
        exp_nbr = np.stack([s + N, s - N, s + 1, s - 1], axis=-1).astype(np.int64)
        exp_rdir = np.broadcast_to(np.array([1, 0, 3, 2]), s.shape + (4,)).astype(np.int64)
        got_nbr = g["nbr"][s].astype(np.int64)
        got_rdir = g["rdir"][s].astype(np.int64)
        check(f"T2 interior_nbr N={N}", np.array_equal(got_nbr, exp_nbr),
              "interior square nbr rows differ")
        check(f"T2 interior_rdir N={N}", np.array_equal(got_rdir, exp_rdir),
              "interior square rdir rows differ")


def part_T3_neighbours():
    for N in (16, 320):
        g = geom(N)
        S = g["S"]
        nb = g["nbr"]
        centre = g["centre"]
        srt = np.sort(nb.astype(np.int64), axis=1)
        distinct = np.all(np.diff(srt, axis=1) != 0, axis=1)
        ne = np.all(nb != np.arange(S, dtype=nb.dtype)[:, None], axis=1)
        check(f"T3 distinct_nbr N={N}", bool(np.all(distinct & ne)),
              "a square has a duplicate or self neighbour")
        dist = ang(centre[:, None, :], centre[nb])
        mean = float(dist.mean())
        okb = bool(np.all((0.5 * mean < dist) & (dist < 1.6 * mean)))
        check(f"T3 dist_bounds N={N}", okb,
              f"mean={mean:.6f} min={float(dist.min()):.6f} max={float(dist.max()):.6f}")
        print(f"info T3 N={N} min/mean={float(dist.min()) / mean:.3f} "
              f"max/mean={float(dist.max()) / mean:.3f}")


def part_T4_edge_map():
    EM = gg.build_edge_map()
    check("T4 em_shape", EM.shape == (6, 4, 7) and EM.dtype == np.int32,
          f"shape={EM.shape} dtype={EM.dtype}")
    F = gg.FRAMES
    bad = None
    pairs = set()
    for f in range(6):
        for d in range(4):
            row = [int(v) for v in EM[f, d]]
            nf, dp, rev = row[0], row[1], row[2]
            R = np.array(row[3:7], dtype=np.int64).reshape(2, 2)
            pairs.add((nf, dp))
            conds = [
                np.array_equal(F[nf, 0], gg.side_axis(f, d)),
                np.array_equal(gg.side_axis(nf, dp), F[f, 0]),
                rev in (0, 1),
                bool(np.all(np.isin(R, (-1, 0, 1)))),
                int(R[0, 0] * R[1, 1] - R[0, 1] * R[1, 0]) == 1,
                int(EM[nf, dp, 0]) == f and int(EM[nf, dp, 1]) == d,
            ]
            if not all(conds):
                bad = (f, d)
                break
        if bad is not None:
            break
    check("T4 em_consistent", bad is None, f"bad at (f,d)={bad}")
    check("T4 em_pairs_distinct", len(pairs) == 24, f"{len(pairs)} distinct (nf,dp) pairs")

    rng = np.random.default_rng(3)
    for Lr, unit in ((16 * U, U), (16, 1)):
        f, a, b, vu, vv = single_points(rng, Lr, unit, 20000)
        f2, a2, b2, u2, v2 = gg.cross(EM, f, a + vu, b + vv, vu, vv, Lr)
        okf = bool(np.all(f2 != f))
        okr = bool(np.all((a2 >= 0) & (a2 < Lr) & (b2 >= 0) & (b2 < Lr)))
        check(f"T4 single_forward Lr={Lr}", okf and okr, f"forward ok: changed_face={okf} in_range={okr}")
        f3, a3, b3, u3, v3 = gg.cross(EM, f2, a2 - u2, b2 - v2, -u2, -v2, Lr)
        okb = bool(np.all(f3 == f) and np.all(a3 == a) and np.all(b3 == b)
                   and np.all(u3 == -vu) and np.all(v3 == -vv))
        check(f"T4 single_back Lr={Lr}", okb, "back step does not return exactly")

        n2 = 2000
        sA = rng.integers(0, 2, n2)
        i = rng.integers(0, 2 * unit, n2)
        sB = rng.integers(0, 2, n2)
        j = rng.integers(0, 2 * unit, n2)
        fd = rng.integers(0, 6, n2)
        a = np.where(sA == 1, Lr + i, -1 - i).astype(np.int64)
        b = np.where(sB == 1, Lr + j, -1 - j).astype(np.int64)
        vu = np.zeros(n2, dtype=np.int64)
        vv = np.zeros(n2, dtype=np.int64)
        o1 = gg.cross(EM, fd, a, b, vu, vv, Lr)
        o2 = gg.cross(EM, fd, a, b, vu, vv, Lr)
        inr = bool(np.all((o1[1] >= 0) & (o1[1] < Lr) & (o1[2] >= 0) & (o1[2] < Lr)))
        ok = bool(inr and np.all(o1[0] != fd) and np.array_equal(o1, o2))
        check(f"T4 double Lr={Lr}", ok, f"in_range={inr} face_changed/deterministic={ok}")


def part_T5_continuation():
    for N in (16, 320):
        g = geom(N)
        Lr = N * U
        rng = np.random.default_rng(5)
        n = 5000
        f = rng.integers(0, 6, n)
        d = rng.integers(0, 4, n)
        s0 = rng.integers(2 * U, Lr - 2 * U, n)
        top = (d == 0) | (d == 2)
        hi_k = rng.integers(Lr - U, Lr, n)
        lo_k = rng.integers(0, U, n)
        k0 = np.where(top, hi_k, lo_k)
        o = rng.integers(0, U, n)
        m = np.where(top, (Lr - k0) + o, -(k0 + 1 + o))
        t = rng.integers(-(U // 2), U // 2 + 1, n)
        ab = (d == 0) | (d == 1)
        a = np.where(ab, k0, s0)
        b = np.where(ab, s0, k0)
        vu = np.where(ab, m, t)
        vv = np.where(ab, t, m)
        f2, a2, b2, u2, v2 = gg.cross(g["EM"], f, a + vu, b + vv, vu, vv, Lr)
        landing = gg.pos_to_dir(f2, a2, b2, Lr)
        cont = gg.pos_to_dir(f, a + vu, b + vv, Lr)
        angv = ang(landing, cont)
        lim = 1.5 * (math.pi / 2) / N
        check(f"T5 continuation N={N}", bool(np.all(angv <= lim)),
              f"max angle {float(angv.max()):.9f} > {lim:.9f}")
        print(f"info T5 N={N} max_in_squares={float(angv.max() / ((math.pi / 2) / N)):.3f}")


def part_T6_poles_net():
    N = 16
    g = geom(N)
    F = gg.FRAMES
    m = N // 2
    for f in range(6):
        sqs = [f * N * N + x * N + y for x in (m - 1, m) for y in (m - 1, m)]
        v = g["centre"][sqs].mean(axis=0)
        v = v / np.linalg.norm(v)
        dev = float(np.max(np.abs(v - F[f, 0])))
        check(f"T6 pole f={f}", dev < 1e-12, f"max deviation {dev:.3e}")
    EM = g["EM"]
    for f in range(4):
        want = ((f + 1) % 4, 1, 0, 1, 0, 0, 1)
        got = tuple(int(v) for v in EM[f, 0])
        check(f"T6 net f={f} d=0", got == want, f"got {got}, want {want}")
    got2 = tuple(int(v) for v in EM[0, 2])
    check("T6 net f=0 d=2", got2 == (4, 3, 0, 1, 0, 0, 1), f"got {got2}")
    got3 = tuple(int(v) for v in EM[0, 3])
    check("T6 net f=0 d=3", got3 == (5, 2, 0, 1, 0, 0, 1), f"got {got3}")


def part_T6b_tables():
    for N in (16, 320):
        g = geom(N)
        S = 6 * N * N
        want_keys = {"N", "S", "EM", "area", "centre", "Ce", "nbr", "rdir",
                     "wself", "win", "nq", "aq", "init_q", "area_ratio", "area_sum"}
        check(f"T6b keys N={N}", set(g.keys()) == want_keys,
              f"missing {want_keys - set(g.keys())}, extra {set(g.keys()) - want_keys}")
        specs = {
            "EM": (np.int32, (6, 4, 7)), "area": (np.float64, (S,)),
            "centre": (np.float64, (S, 3)), "Ce": (np.float64, (S, 4)),
            "nbr": (np.uint32, (S, 4)), "rdir": (np.uint32, (S, 4)),
            "wself": (np.uint32, (S, 4)), "win": (np.uint32, (S, 4)),
            "nq": (np.int32, (S, 3)), "aq": (np.uint32, (S,)),
            "init_q": (np.uint32, (S,)),
        }
        okdt = True
        badk = ""
        for k, (dt, sh) in specs.items():
            v = g.get(k)
            if not (hasattr(v, "dtype") and v.dtype == dt and tuple(v.shape) == sh):
                okdt = False
                badk = f"{k}: dtype={getattr(v, 'dtype', type(v))} shape={getattr(v, 'shape', None)}"
                break
        oksc = (isinstance(g.get("N"), int) and g.get("N") == N
                and isinstance(g.get("S"), int) and g.get("S") == S
                and isinstance(g.get("area_ratio"), float)
                and isinstance(g.get("area_sum"), float))
        check(f"T6b dtypes_shapes N={N}", okdt and oksc, badk or "scalar keys wrong")
        check(f"T6b win_matches N={N}",
              np.array_equal(g["win"], g["wself"][g["nbr"], g["rdir"]]),
              "win != wself[nbr, rdir]")
        check(f"T6b wself_sum N={N}",
              int(g["wself"].sum(axis=1).max()) <= 65536,
              f"max row sum {int(g['wself'].sum(axis=1).max())}")
        Abar = 4 * math.pi / S
        amount = g["area"] / Abar * float(2**28)
        out = amount * (g["wself"].sum(axis=1, dtype=np.float64)) / float(65536)
        inn = (amount[g["nbr"]] * g["win"].astype(np.float64)).sum(axis=1) / float(65536)
        rel = float(np.max(np.abs(inn - out) / amount))
        check(f"T6b uniform N={N}", rel < 1e-3, f"max rel error {rel:.6f}")
        check(f"T6b aq_range N={N}",
              bool(np.all((g["aq"] >= 0.8 * 4096) & (g["aq"] <= 1.2 * 4096))),
              "aq outside [0.8, 1.2] * 4096")
        norms = np.linalg.norm(g["nq"].astype(np.float64), axis=1)
        check(f"T6b nq_norm N={N}", float(np.max(np.abs(norms - 32768))) < 2,
              f"max norm deviation {float(np.max(np.abs(norms - 32768))):.3f}")
        A = 0.01 * 2**20
        sqsum = int(g["init_q"].sum())
        check(f"T6b init_q_sum N={N}", abs(sqsum - A * S) < 1e-3 * A * S,
              f"sum={sqsum}, want {A * S}")


PARTS = [
    ("T1_areas", part_T1_areas),
    ("T2_symmetry", part_T2_symmetry),
    ("T3_neighbours", part_T3_neighbours),
    ("T4_edge_map", part_T4_edge_map),
    ("T5_continuation", part_T5_continuation),
    ("T6_poles_net", part_T6_poles_net),
    ("T6b_tables", part_T6b_tables),
]


def main():
    for name, fn in PARTS:
        t0 = time.perf_counter()
        try:
            fn()
        except Exception as e:
            check(name, False, f"{type(e).__name__}: {e}")
        print(f"time {name} {time.perf_counter() - t0:.1f}s")
    print("ALL TESTS PASSED" if FAILS == 0 else f"FAILS: {FAILS}")
    sys.exit(0 if FAILS == 0 else 1)


if __name__ == "__main__":
    main()
