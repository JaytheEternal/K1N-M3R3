# test_cloud_count.py -- spec CLOUDS B3, B4, C: made-up creatures with answers worked out by hand. No graphics card. Prints CLOUD COUNT OK.
import os
import tempfile
import traceback
import kin_tmp; kin_tmp.use()

import numpy as np

import film
import globe_cpu as gc
import globe_geom as gg

BAD = []
N, S, F = 32, 6 * 32 * 32, 4
GEOM = gg.build_geom(N)
NBR = np.asarray(GEOM["nbr"]).reshape(S, 4)


def want(name, ok, why=""):
    print("ok  " if ok else "FAIL", name, "" if ok else why, flush=True)
    if not ok:
        BAD.append(name)


def close(name, got, right):
    want(name, abs(float(got) - right) < 1e-9, "got %r, right is %r" % (got, right))


def sq(face, a, b):
    return (face * N + a) * N + b


def put(*blocks):
    """creatures per square: (square inside a block of 8 by 8, how many stand on that one square)"""
    c = np.zeros(S, np.int64)
    for q, n in blocks:
        c[q] += n
    return c


def g_swarm():
    import cloud_count as cc
    lit = np.ones(S, bool)
    A, right, corner, far = sq(0, 9, 9), sq(0, 9, 17), sq(0, 17, 17), sq(0, 25, 25)
    close("one swarm", cc.swarm(put((A, 640)), lit, NBR, N), 1.0)
    close("two swarms: the larger one", cc.swarm(put((A, 300), (far, 100)), lit, NBR, N), 0.75)
    close("neighbours are one swarm", cc.swarm(put((A, 300), (right, 100), (far, 400)), lit, NBR, N), 0.5)
    close("corners do not touch", cc.swarm(put((A, 300), (corner, 100)), lit, NBR, N), 0.75)
    chain = [(sq(0, 1, b), 100) for b in (1, 9, 17, 25)] + [(sq(0, a, 25), 100) for a in (9, 17, 25)]
    close("a long bent swarm", cc.swarm(put(*chain, (sq(3, 9, 9), 300)), lit, NBR, N), 0.7)
    face = np.arange(S) // (N * N)
    edge = next((q, int(NBR[q, k])) for q in range(S) for k in range(4) if face[NBR[q, k]] != face[q] and q % 8 == 3)
    close("across a cube edge", cc.swarm(put((edge[0], 200), (edge[1], 200), (sq(face[edge[0]], 9, 9), 0)), lit, NBR, N), 1.0)
    close("full = more than the average", cc.swarm(np.where(np.arange(S) == A, 2, 1), lit, NBR, N), (64 + 1) / (S + 1))
    close("no creatures", cc.swarm(np.zeros(S, np.int64), lit, NBR, N), 0.0)
    close("all blocks equally full", cc.swarm(np.ones(S, np.int64), lit, NBR, N), 0.0)
    close("no sunlit land", cc.swarm(put((A, 5)), np.zeros(S, bool), NBR, N), 0.0)
    for n, right_ in ((15, 1.0), (16, 0.75)):   # the block of `far` has n sunlit squares: 15 do not count, 16 do
        some = lit.copy()
        some[[sq(0, a, b) for a in range(24, 32) for b in range(24, 32)]] = False
        some[[sq(0, 24 + i // 8, 24 + i % 8) for i in range(n)]] = True
        close("%d sunlit squares" % n, cc.swarm(put((A, 300), (sq(0, 24, 24), 100)), some, NBR, N), right_)
    dark = lit.copy()
    dark[A] = False
    close("creatures in the dark do not count", cc.swarm(put((A, 900), (far, 100)), dark, NBR, N), 1.0)
    # per sunlit square: 40 creatures on 16 lit squares are fuller than 100 on 64
    thin = lit.copy()
    thin[[sq(0, a, b) for a in range(24, 32) for b in range(24, 32)]] = False
    thin[[sq(0, 24 + i // 8, 24 + i % 8) for i in range(16)]] = True
    base = np.ones(S, np.int64)
    base[sq(0, 24, 24)] = 40 - 15
    base[~thin] = 0
    close("fullness is per sunlit square", cc.swarm(base, thin, NBR, N), 40 / base.sum())


def g_film():
    import cloud_count as cc
    import tr1_world
    p = tr1_world.params()
    K, day, t0 = gc.sun_K(p, GEOM), 100, 1000
    path = os.path.join(tempfile.gettempdir(), "test_cloud_count-film.bin")
    r = film.Recorder(path, N, ["waste", "grass", "plains", "own", "broad"], [[0, 0, 0]] * 5, day, t0)
    light = np.full(S, 65536, np.uint32)
    looks, right = (1100, 1101, 1150, 1200, 1300, 1301), []
    for i, t in enumerate(looks):
        sun = gc.sun_light(p, GEOM, K, gc.sun_vector(p, t)) > 0
        q = np.flatnonzero(sun)
        blk = (q // (N * N)) * 16 + (q // N % N // 8) * 4 + q % N // 8
        full = [b for b in range(96) if (blk == b).sum() == 64]
        one, two = q[blk == full[0]][0], q[blk == full[-1]][0]
        r.add(t, np.repeat([one, one, two, two], [30, 10 * i, 10, 50]), np.repeat([1, 2, 2, 0], [30, 10 * i, 10, 50]))   # 50 waste eaters do not count
        right.append((30 + 10 * i) / (40 + 10 * i))
    r.close()
    m, n = cc.film_swarm(path, p, GEOM, K, light, 2, 3)      # day 2 and 3: after 1100, up to and with 1300
    want("film: which looks belong to days 2 and 3", n == 4, "got %r, right is 4" % (n,))
    close("film: the mean", m, float(np.mean(right[1:5])))
    m, n = cc.film_swarm(path, p, GEOM, K, np.zeros(S, np.uint32), 2, 3)
    want("film: no land gets light", n == 4 and m == 0.0, repr((m, n)))
    m, n = cc.film_swarm(path, p, GEOM, K, light, 9, 9)
    want("film: no look of that day", n == 0 and m == 0.0, repr((m, n)))
    os.remove(path)


def g_places():
    import cloud_count as cc
    #            lowland by day, lowland by night, night, shade, just below 0.7, 0.7 rounded up, 0.95 rounded down, just above, full sun
    light = np.array([0, 0, 65536, 65536, 65536, 65536, 9, 65536, 65536], np.uint32)
    sun = np.array([5, 0, 0, 1, 7, 7, 7, 7, 7], np.uint64)
    shade = np.array([65536, 26214, 65536, 26214, 45875, 45876, 62259, 62260, 65536], np.uint32)
    got = np.asarray(cc.places(light, sun, shade))
    want("places", got.tolist() == [0, 0, 1, 2, 2, 3, 3, 4, 4], "got %s" % got.tolist())
    want("names", (len(cc.PLACES), len(cc.KINDS)) == (5, 5))


def table(rows, cap=12):
    """creatures: slot -> dict(alive, vu, vv, food)"""
    P = np.zeros((gc.row_gr(F) + F, cap), np.uint32)
    for i, d in rows.items():
        P[gc.ROW_ALIVE, i] = d.get("alive", 1)
        P[gc.ROW_VU, i] = np.uint32(d.get("vu", 0) & 0xFFFFFFFF)
        P[gc.ROW_VV, i] = np.uint32(d.get("vv", 0) & 0xFFFFFFFF)
        P[gc.row_gr(F):gc.row_gr(F) + F, i] = d.get("food", (0, 0, 0, 0))
    return P


def g_deaths():
    import cloud_count as cc
    rest, cm16 = 1000, 65536      # moving costs (vu*vu + vv*vv) * cm16 >> 28: 4096, 0 -> 4096
    fast = dict(alive=0, vu=-4096)
    before = table({i: {} for i in range(10)})
    after = table({0: dict(fast, food=(0, 99, 0, 0)), 1: dict(fast, food=(25, 25, 25, 25)), 2: dict(fast, food=(999, 0, 0, 0)), 3: dict(fast, food=(0, 0, 1000, 0)),
                   4: dict(fast, food=(5095, 0, 0, 0)), 5: dict(fast, food=(5096, 0, 0, 0)), 6: dict(food=(1, 0, 0, 0)), 7: dict(food=(9, 9, 9, 9)), 8: {}, 9: {},
                   10: dict(food=(3, 0, 0, 0))})
    way = np.array([0, 0, 1, 1, 2, 2, 3, 4, 0, 1, 2, 2])
    place = np.array([0, 1, 2, 3, 4, 4, 1, 0, 0, 0, 0, 0])
    got = np.asarray(cc.count_deaths(before, after, np.array([6, 7, 10]), way, place, rest, cm16, F))
    right = np.zeros((5, 5, 5), np.int64)     # way, place, kind; slot 10 was empty: a birth, no death; 8 and 9 live on
    for w, p, k in ((0, 0, 0), (0, 1, 1), (1, 2, 1), (1, 3, 2), (2, 4, 2), (2, 4, 3), (3, 1, 4), (4, 0, 4)):
        right[w, p, k] += 1
    want("each kind and each place", got.shape == right.shape and np.array_equal(got, right),
         "way, place, kind: too many %s, missing %s" % (np.argwhere(got > right).tolist(), np.argwhere(got < right).tolist()) if got.shape == right.shape else "shape %s" % (got.shape,))
    none = np.asarray(cc.count_deaths(before, before, np.zeros(0, np.int64), way, place, rest, cm16, F))
    want("nobody dies", none.shape == (5, 5, 5) and none.sum() == 0)
    big = table({0: dict(alive=0, vu=65536, vv=-65536, food=(2 ** 32 - 1, 2 ** 32 - 1, 0, 0))})
    got = np.asarray(cc.count_deaths(table({0: {}}), big, np.zeros(0, np.int64), way, place, rest, cm16, F))
    want("big numbers do not run over", got[0, 0, 3] == 1 and got.sum() == 1, str(np.argwhere(got).tolist()))


def g_speed():
    import cloud_count as cc
    before = table({i: dict(vu=65536 * 9) for i in range(9)})
    after = table({0: dict(vu=3 * 65536, vv=-4 * 65536), 1: dict(vu=-65536), 2: dict(vv=2 * 65536), 3: dict(vv=65536), 4: dict(vu=65536), 5: dict(vu=65536),
                   6: dict(vu=65536), 7: dict(alive=0, vu=65536), 8: dict(vu=65536), 9: dict(vu=65536)})
    way = np.array([1, 2, 1, 0, 3, 1, 2, 1, 2, 1, 1, 1])        # only 1 and 2 count
    place = np.array([2, 2, 4, 2, 4, 3, 1, 2, 4, 2, 2, 2])      # only 2 (shade) and 4 (bright sun) count
    got = np.asarray(cc.speed_sums(before, after, np.array([8, 9]), way, place), float)      # 8 died and was born again, 9 was born
    want("speeds", got.shape == (2, 2) and np.allclose(got, [[2, 6.0], [1, 2.0]]), "got %s, right is [[2, 6], [1, 2]]: how many, sum of speeds" % got.tolist())


if __name__ == "__main__":
    for g in (g_swarm, g_film, g_places, g_deaths, g_speed):
        try:
            g()
        except Exception:
            BAD.append(g.__name__)
            print("FAIL", g.__name__, "stopped:", "\n     ".join(traceback.format_exc().strip().splitlines()[-3:]), flush=True)
    print("CLOUD COUNT OK" if not BAD else "CLOUD COUNT FAILED %d" % len(BAD))
    raise SystemExit(1 if BAD else 0)
