# terrain.py -- the TR1 map of a world with lowlands: kinds, light multiplier,
# edge distance, packed words, and the full map dict. CPU only, numpy only.
# Every part below follows spec TR1.

import sys
import zlib
import dataclasses
from fractions import Fraction

import numpy as np

import globe_cpu as gc
import globe_geom as gg
import bp_detect as bd

LAND = 0
LOW = 1
PAT = (1, 3, 0, 2)          # lowland band j for block row i (spec TR1)
NAT_LOW, NAT_FOOD = 288, 1017  # the natural map (spec NATURAL); picked on geometry alone


def _uv(N):
    """u, v of every square: sq = (face * N + u) * N + v (spec TR1)."""
    sq = np.arange(6 * N * N, dtype=np.int64)
    return (sq // N) % N, sq % N


def kinds(N):
    """uint8 (S,): 1 on a lowland band, 0 elsewhere (spec TR1). N % 4 must be 0."""
    if N % 4 != 0:
        raise ValueError("N must be divisible by 4")
    b = N // 4
    u, v = _uv(N)
    kind = np.zeros(6 * N * N, dtype=np.uint8)
    kind[v // b == np.array(PAT, dtype=np.int64)[u // b]] = LOW
    return kind


def _hills(seed, centre):
    """float64 (S,): a smooth random height on the globe, 80 plane waves, 15 to 45 degrees long
    (spec NATURAL). It is a function of the direction only, so shapes cross face edges and N does not change them."""
    r = np.random.RandomState(seed)      # RandomState: its stream never changes between numpy versions
    d = r.standard_normal((80, 3))
    d /= np.linalg.norm(d, axis=1)[:, None]
    k = r.uniform(8.0, 24.0, 80)
    ph = r.uniform(0.0, 2.0 * np.pi, 80)
    c = np.asarray(centre, dtype=np.float64).reshape(-1, 3)
    return np.cos(c @ (d * k[:, None]).T + ph) @ (1.0 / k)


def natural_kinds(geom):
    """uint8 (S,) (spec NATURAL): the lowest quarter of the hills is lowland, exactly S // 4 squares."""
    h = _hills(NAT_LOW, geom["centre"])
    if h.size % 4 != 0:
        raise ValueError("the squares must divide by 4")
    kind = np.zeros(h.size, dtype=np.uint8)
    kind[np.argsort(h, kind="stable")[:h.size // 4]] = LOW
    return kind


def natural_second(p, geom, K, kind):
    """bool (S,) (spec NATURAL): the land that grows the second sun food. Cut where both foods get half the daily
    light of the land."""
    day = day_light(p, geom, K)
    land = np.flatnonzero(kind == LAND)
    land = land[np.argsort(_hills(NAT_FOOD, geom["centre"])[land], kind="stable")]
    run = np.cumsum(day[land])
    second = np.zeros(kind.size, dtype=bool)
    second[land[2 * run > run[-1]]] = True
    return second


def day_light(p, geom, K):
    """uint64 (S,): the light of every square summed over t in range(0, p.day_steps, 43)."""
    tot = np.zeros(6 * p.N * p.N, dtype=np.uint64)
    for t in range(0, p.day_steps, 43):
        tot += gc.sun_light(p, geom, K, gc.sun_vector(p, t)).astype(np.uint64)
    return tot


def light_mult(p, geom, K, kind):
    """int (spec TR1): one day of sunlight over ALL squares over the sunlight of
    the squares that are not LOW, times 65536, rounded. The day is summed over
    t in range(0, p.day_steps, 43)."""
    notlow = kind != LOW
    tot_all = 0
    tot_keep = 0
    for t in range(0, p.day_steps, 43):
        light = gc.sun_light(p, geom, K, gc.sun_vector(p, t))
        tot_all += int(light.sum(dtype=np.uint64))
        tot_keep += int(light[notlow].sum(dtype=np.uint64))
    return int(round(Fraction(tot_all * 65536, tot_keep)))


def _bfs_from(src, nbr, S):
    """Whole array BFS (spec TR1): dist from the squares in src over the nbr
    links, one step per round, no Python loop over squares."""
    BIG = 1 << 30
    dist = np.full(S, BIG, dtype=np.int64)
    dist[src] = 0
    d = 0
    front = src.copy()
    while front.any():
        d += 1
        nb = nbr[front].reshape(-1)
        reach = np.zeros(S, dtype=bool)
        reach[np.unique(nb[dist[nb] == BIG])] = True
        reach &= dist == BIG
        dist[reach] = d
        front = reach
    return dist


def edge_dist(kind, nbr):
    """int32 (S,) (spec TR1): for every square the steps over nbr to the nearest
    square of the other sort, MINUS 1; a square touching the edge gets 0."""
    S = kind.shape[0]
    d_low = _bfs_from(kind == LOW, nbr, S)
    d_land = _bfs_from(kind == LAND, nbr, S)
    return (np.where(kind == LAND, d_low, d_land) - 1).astype(np.int32)


def pack(split, sink, kind):
    """uint32 (S,) (spec TR1): bits 0-16 split, bit 17 sink, bits 24-31 kind."""
    split = np.asarray(split, dtype=np.uint64)
    sink = np.asarray(sink, dtype=np.uint64)
    kind = np.asarray(kind, dtype=np.uint64)
    if bool((split > 65536).any()):
        raise ValueError("split must be <= 65536")
    if bool((sink > 1).any()):
        raise ValueError("sink must be 0 or 1")
    if bool((kind > 255).any()):
        raise ValueError("kind must be <= 255")
    return ((kind << 24) | (sink << 17) | split).astype(np.uint32)


def unpack(m):
    """(split uint32, sink uint32, kind uint8) of a packed word (spec TR1)."""
    m = np.asarray(m, dtype=np.uint32)
    return (m & 0x1FFFF).astype(np.uint32), ((m >> 17) & 1).astype(np.uint32), \
        ((m >> 24) & 0xFF).astype(np.uint8)


def build(p, geom, K, regions=False, sham=False, natural=False):
    """dict of the TR1 map arrays; sham changes ONLY sink and n_sink (spec TR1). natural: irregular shapes in place
    of blocks, the rest by the same rules (spec NATURAL)."""
    N = p.N
    S = 6 * N * N
    kind = natural_kinds(geom) if natural else kinds(N)
    mult = light_mult(p, geom, K, kind)
    light = np.where(kind == LOW, 0, mult).astype(np.uint32)
    if regions:
        if natural:
            odd = natural_second(p, geom, K, kind)
        else:
            b = N // 4
            u, v = _uv(N)
            odd = ((u // b) + (v // b)) & 1
        split = np.where(kind == LOW, 32768, np.where(odd == 0, 0, 65536))
    else:
        split = np.full(S, p.sun_split16)
    split = split.astype(np.uint32)
    if sham:
        sink = np.ones(S, dtype=np.uint32)
    else:
        sink = (kind == LOW).astype(np.uint32)
    edge = edge_dist(kind, geom["nbr"])
    return dict(kind=kind, light=light, split=split, sink=sink, edge=edge,
                n_sink=int(sink.sum()))


def flat(p):
    """dict for a world without terrain (spec TR1)."""
    S = 6 * p.N * p.N
    return dict(kind=np.zeros(S, dtype=np.uint8),
                light=np.full(S, 65536, dtype=np.uint32),
                split=np.full(S, p.sun_split16, dtype=np.uint32),
                sink=np.ones(S, dtype=np.uint32),
                edge=np.zeros(S, dtype=np.int32),
                n_sink=S)


def _patches(mask, nbr):
    """Sizes of the connected components of mask over nbr (selftest b, g)."""
    S = mask.shape[0]
    left = mask.copy()
    sizes = []
    while left.any():
        seed = int(np.flatnonzero(left)[0])
        seen = np.zeros(S, dtype=bool)
        seen[seed] = True
        front = np.array([seed], dtype=np.int64)
        while front.size:
            nb = nbr[front].reshape(-1)
            nb = nb[left[nb] & ~seen[nb]]
            if not nb.size:
                break
            seen[nb] = True
            front = np.unique(nb)
        left &= ~seen
        sizes.append(int(seen.sum()))
    return sizes


def selftest():
    p = bd.world_params("B", False, 1000)
    geom = gg.build_geom(p.N, d16=p.d16)
    K = gc.sun_K(p, geom)
    N = p.N
    S = 6 * N * N
    kind = kinds(N)
    notlow = kind != LOW
    res = []

    def check(name, cond):
        res.append(bool(cond))
        print(("PASS " if cond else "FAIL ") + name)

    # a: 24576 lowland squares, 4096 on each face
    per_face = [int((kind[f * N * N:(f + 1) * N * N] == LOW).sum()) for f in range(6)]
    check("a lowland count 24576, 4096 per face",
          int((kind == LOW).sum()) == 24576 and per_face == [4096] * 6)

    # b: lowland squares joined through nbr form 24 patches of 1024
    sizes = _patches(kind == LOW, geom["nbr"])
    check("b 24 patches of 1024", len(sizes) == 24 and all(s == 1024 for s in sizes))

    # c: light_mult is 86906
    mult = light_mult(p, geom, K, kind)
    check("c light_mult 86906", mult == 86906)

    # d: the sum over squares of (light * mult) >> 16 is within 0.5 % of the sum
    # of light, where light is the day summed over t in range(0, p.day_steps, 43)
    # and the scaled sum runs over the squares that carry map light (0 on lowland,
    # spec TR1: light_mult is calibrated on exactly those squares)
    m = build(p, geom, K)
    tot = np.zeros(S, dtype=np.uint64)
    for t in range(0, p.day_steps, 43):
        tot += gc.sun_light(p, geom, K, gc.sun_vector(p, t)).astype(np.uint64)
    sca = int(((tot[notlow] * np.uint64(mult)) >> np.uint64(16)).sum(dtype=np.uint64))
    alls = int(tot.sum(dtype=np.uint64))
    check("d scaled daily light within 0.5% of light",
          abs(sca - alls) * 200 <= alls)

    # e: edge on lowland squares: 10752 with 0-3, 7680 with 4-7, 6144 with 8-15,
    # none above 15; on land none is negative
    e = m["edge"]
    lo = kind == LOW
    n03 = int((lo & (e >= 0) & (e <= 3)).sum())
    n47 = int((lo & (e >= 4) & (e <= 7)).sum())
    n815 = int((lo & (e >= 8) & (e <= 15)).sum())
    check("e lowland edge histogram 10752/7680/6144",
          n03 == 10752 and n47 == 7680 and n815 == 6144 and int((lo & (e > 15)).sum()) == 0)
    check("e land edge not negative", int(((kind == LAND) & (e < 0)).sum()) == 0)

    # f: unpack(pack(...)) gives the same three arrays back, and the limits hold
    sh = build(p, geom, K, sham=True)
    rg = build(p, geom, K, regions=True)
    fl = flat(p)
    for tag, mm in (("real", m), ("sham", sh), ("regions", rg), ("flat", fl)):
        s2, k2, n2 = unpack(pack(mm["split"], mm["sink"], mm["kind"]))
        check("f roundtrip " + tag,
              bool((s2 == mm["split"]).all()) and bool((k2 == mm["sink"]).all())
              and bool((n2 == mm["kind"]).all()))
    s2, k2, n2 = unpack(pack(np.array([65536], np.uint32), np.array([1], np.uint32),
                             np.array([255], np.uint32)))
    check("f extremes 65536/1/255",
          int(s2[0]) == 65536 and int(k2[0]) == 1 and int(n2[0]) == 255)
    for key in ("split", "sink", "kind"):
        bad = np.array([65537 if key == "split" else (2 if key == "sink" else 256)],
                       np.uint32)
        args = [np.array([0], np.uint32), np.array([0], np.uint32), np.array([0], np.uint32)]
        args[("split", "sink", "kind").index(key)] = bad
        try:
            pack(*args)
            raised = False
        except ValueError:
            raised = True
        check("f ValueError " + key, raised)

    # g: regions: 36 land blocks with split 0 and 36 with split 65536 (36864
    # squares each), lowland 32768; a block is one 1024 square band rectangle
    # (face, i, j), spec TR1
    land = kind == LAND
    b = N // 4
    s0 = int((land & (rg["split"] == 0)).sum())
    s1 = int((land & (rg["split"] == 65536)).sum())
    s2g = int((~land & (rg["split"] == 32768)).sum())
    nblk0 = 0
    nblk1 = 0
    for f in range(6):
        for i in range(4):
            for j in range(4):
                rows = f * N * N + (i * b + np.arange(b)) * N + (j * b + np.arange(b))
                vals = rg["split"][rows.reshape(-1)]
                if (vals == 0).all():
                    nblk0 += 1
                elif (vals == 65536).all():
                    nblk1 += 1
    check("g regions 36/36 blocks of 1024, lowland 32768",
          s0 == 36864 and s1 == 36864 and s2g == 24576
          and nblk0 == 36 and nblk1 == 36)

    # h: sham and real maps differ only in sink and n_sink
    same = all(bool((m[k] == sh[k]).all()) for k in ("kind", "light", "split", "edge"))
    check("h sham differs only in sink and n_sink",
          same and m["n_sink"] == 24576 and sh["n_sink"] == 98304)

    # i: the same calls work for N = 32: 1536 lowland squares
    p2 = dataclasses.replace(p, N=32)
    geom2 = gg.build_geom(p2.N, d16=p2.d16)
    K2 = gc.sun_K(p2, geom2)
    kind2 = kinds(p2.N)
    m2 = build(p2, geom2, K2)
    check("i N=32: 1536 lowland squares",
          int((kind2 == LOW).sum()) == 1536 and m2["n_sink"] == 1536)

    # j: the natural map (spec NATURAL): the same quarter of lowland, spread over all faces, one piece of land, no
    # specks, half the land's light for each sun food, and exactly this map (extend rebuilds it and compares)
    na = build(p, geom, K, regions=True, natural=True)
    lo = na["kind"] == LOW
    per = lo.reshape(6, -1).sum(1)
    check("j natural: 24576 lowland squares, 3500 to 4500 per face",
          int(lo.sum()) == 24576 and na["n_sink"] == 24576 and per.min() >= 3500 and per.max() <= 4500)
    check("j natural: lowlands of 74 squares or more, land in one piece",
          min(_patches(lo, geom["nbr"])) >= 74 and len(_patches(~lo, geom["nbr"])) == 1)
    day = day_light(p, geom, K).astype(np.float64)
    second = float(day[na["split"] == 65536].sum() / day[~lo].sum())
    check("j natural: half the light for each food", abs(second - 0.5) < 0.001)
    check("j natural: scaled daily light within 0.5% of light",
          abs(day[~lo].sum() * int(na["light"].max()) / 65536.0 / day.sum() - 1.0) < 0.005)
    check("j natural: the map is the registered one",
          zlib.crc32(pack(na["split"], na["sink"], na["kind"]).astype("<u4").tobytes()) == 3637241368)

    print("TERRAIN SELFTEST OK" if all(res) else "TERRAIN SELFTEST FAIL")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
