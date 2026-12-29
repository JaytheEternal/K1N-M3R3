# cloud_count.py -- counting for the cloud study (spec CLOUDS B3, B4, C): swarms, places, kinds of death, speeds. numpy only; changes nothing.
import numpy as np

import film
import globe_cpu as gc

PLACES = ["lowland", "night", "shade", "cloud edge", "bright sun"]
KINDS = ["nothing to eat", "too little to eat", "enough to rest, not to move", "other", "not seen"]


def swarm(count, lit, nbr, N, k=8):
    """spec CLOUDS B3: the share of all creatures on counting blocks that belongs to the largest swarm, 0..1.
    count: creatures per square; lit: sunlit land; nbr: the four neighbours of every square."""
    if N % k:
        raise ValueError("N must divide by %d" % k)
    sq = np.arange(6 * N * N)
    block = sq // (N * N) * (N // k) ** 2 + sq // N % N // k * (N // k) + sq % N // k
    blocks = 6 * (N // k) ** 2
    u = np.bincount(block[lit], minlength=blocks)
    c = np.zeros(blocks, np.int64)
    np.add.at(c, block[lit], np.asarray(count, np.int64)[lit])
    ok = u * 4 >= k * k
    U, C = int(u[ok].sum()), int(c[ok].sum())
    full = ok & (c * U > C * u)
    if not full.any():
        return 0.0
    a, b = np.repeat(block, 4), block[np.asarray(nbr, np.int64).reshape(-1)]
    touch = (a != b) & full[a] & full[b]
    a, b = a[touch], b[touch]
    name = np.arange(blocks)     # every full block takes the lowest number among its neighbours, until nothing changes
    while True:
        new = name.copy()
        np.minimum.at(new, a, name[b])
        if np.array_equal(new, name):
            break
        name = new
    size = np.zeros(blocks, np.int64)
    np.add.at(size, name[full], c[full])
    return int(size.max()) / C


def film_swarm(path, p, geom, K, light_mult, first, last):
    """spec CLOUDS B3: (mean of swarm() over the film's looks of days first..last, how many looks). Grass and plains eaters together."""
    head = film.head(path)
    land, nbr = np.asarray(light_mult) > 0, np.asarray(geom["nbr"]).reshape(-1, 4)
    got = []
    for t, counts in film.looks(path):
        if (first - 1) * head["day"] < t - head["t0"] <= last * head["day"]:
            lit = land & (gc.sun_light(p, geom, K, gc.sun_vector(p, t)) > 0)
            got.append(swarm(counts[1].astype(np.int64) + counts[2], lit, nbr, head["N"]))
    return (float(np.mean(got)) if got else 0.0), len(got)


def places(light_mult, sun, shade):
    """spec CLOUDS C: the place of every square, a number into PLACES; the first that fits. sun: before map and clouds;
    shade: clouds.shade(), never clouds.table()."""
    shade = np.asarray(shade, np.int64)
    return np.select([np.asarray(light_mult) == 0, np.asarray(sun) == 0, shade * 10 < 7 * 65536, shade * 100 <= 95 * 65536], [0, 1, 2, 3], 4)


def _speed2(P):
    vu, vv = (P[row].astype(np.int32).astype(np.int64) for row in (gc.ROW_VU, gc.ROW_VV))
    return vu * vu + vv * vv


def _born(P, children):
    born = np.zeros(P.shape[1], bool)
    born[np.asarray(children, np.int64)] = True
    return born


def count_deaths(P0, P1, children, way, place, rest, cm16, F):
    """spec CLOUDS C: deaths of one step as (way of life, place, kind). P0, P1: the creatures just before and after it;
    children: slots that got a newborn; way, place: per slot, read before the step. A dead slot keeps its last food and speed."""
    born = _born(P1, children)
    died = (P0[gc.ROW_ALIVE] == 1) & (born | (P1[gc.ROW_ALIVE] != 1))
    food = P1[gc.row_gr(F):gc.row_gr(F) + F].sum(axis=0, dtype=np.int64)
    move = (_speed2(P1) * int(cm16)) >> 28
    kind = np.select([born, 10 * food < rest, food < rest, food < rest + move], [4, 0, 1, 2], 3)
    out = np.zeros((5, 5, 5), np.int64)
    np.add.at(out, (np.asarray(way)[died], np.asarray(place)[died], kind[died]), 1)
    return out


def speed_sums(P0, P1, children, way, place):
    """spec CLOUDS B4: [[how many, sum of speeds] under shade, [the same] in bright sun], in squares a step, for grass and plains
    eaters alive before and after the step."""
    stay = (P0[gc.ROW_ALIVE] == 1) & (P1[gc.ROW_ALIVE] == 1) & ~_born(P1, children) & np.isin(way, (1, 2))
    speed = np.sqrt(_speed2(P1).astype(np.float64)) / 65536
    here = [stay & (np.asarray(place) == k) for k in (2, 4)]
    return np.array([[m.sum(), speed[m].sum()] for m in here], np.float64)
