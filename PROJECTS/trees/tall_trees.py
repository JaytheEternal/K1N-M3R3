# tall_trees.py -- tall trees that cast shadows: the answer key (spec TALL). The shader must equal it, bit for bit.
# Height comes from the soil a tree has used up; the light a tree blocks goes into its store. Whole-number maths per square.
import math

import numpy as np

import field_cpu as fc
import forest_ref as fr
import globe_geom as gg

OFF, TALL, EVEN = 0, 1, 2      # EVEN: the same trees get the same extra light, taken thinly from all sunlit open ground (studies only)
TICK = fr.TICK_STEPS           # 43 steps: the shadow table is made again after every forest tick
SALT = 0x54414C4C              # the heights' own dice
LOW16, MORE16 = 1 << 16, 5 << 16   # full height of a tree: 1 square + up to 5 more; squared dice, so most are small and a few are giants
YOUNG16, GROWN16 = 52429, 26214    # soil 0.8: height 0; soil 0.4: full height
REACH = 24                     # squares: a shadow is never longer
NONE = 0xFFFFFFFF


def full_height(seed, S):
    """uint32 (S,): the full height of the tree on each square, squares * 65536. Fixed for a world: the ground decides."""
    key = np.uint64(int(fc.pcg(np.array([int(fr.fseed(seed)) ^ SALT], np.uint64))[0]))
    d = fc.pcg(np.arange(S, dtype=np.uint64) ^ key) >> np.uint64(16)               # 0..65535
    return (LOW16 + ((MORE16 * ((d * d) >> np.uint64(16))) >> np.uint64(16))).astype(np.uint32)


def height(cover, soil, full):
    """uint32 (S,): height now, squares * 65536; 0 on bare ground"""
    used = np.clip(YOUNG16 - soil.astype(np.int64), 0, YOUNG16 - GROWN16)
    return np.where(cover == fr.COVER, full.astype(np.int64) * used // (YOUNG16 - GROWN16), 0).astype(np.uint32)


class Tables:
    """made once per world size, uploaded once"""
    def __init__(self, N):
        self.N = N
        self.edge = np.round((np.tan(np.arange(N + 1) * (math.pi / 2) / N - math.pi / 4) + 1) * 32768).astype(np.int64)   # 0..65536
        self.first = np.clip(np.searchsorted(self.edge, np.arange(1025) * 64, side="right") - 1, 0, N - 1).astype(np.int64)
        self.stride = round(32768 * (math.pi / 2) / N / 2)            # half a square along the ray, /32768 globe radius
        self.per_square = round(2 ** 30 * (math.pi / 2) / N)          # one square of height, /2**30 globe radius
        self.axes = gg.FRAMES.astype(np.int64)

    def square(self, v):
        """v int64 (n, 3), any length: the square that lies under it"""
        dots = np.stack([v @ self.axes[f, 0] for f in range(6)], 1)
        f = np.argmax(dots, 1)                                         # ties: the lower face number
        den = dots[np.arange(len(v)), f]
        cell = []
        for i in (1, 2):
            r = (((v * self.axes[f, i]).sum(1) + den) << 15) // den    # 0..65536, never negative
            c = self.first[r >> 6]
            cell.append(np.minimum(c + ((c + 1 < self.N) & (r >= self.edge[np.minimum(c + 1, self.N)])), self.N - 1))
        return (f * self.N + cell[0]) * self.N + cell[1]


def limit(tab, h16):
    """how far a ray may have risen and still hit a tree this high: (1 + h / R)**2 - 1, * 2**30"""
    a = (np.asarray(h16, np.int64) * tab.per_square) >> 16
    return 2 * a + ((a * a) >> 30)


def sun_step(t):
    """the step whose sun the table of step t uses: the middle of the 43 steps between two forest ticks"""
    return ((t - 1) // TICK) * TICK + 22


def blockers(tab, nq, cover, h16, sv):
    """uint32 (S,): the tree square that stands between each open square and the sun, or NONE. sv = globe_cpu.sun_vector(p, sun_step(t))"""
    q, s = nq.astype(np.int64), np.array(sv, np.int64)
    by = np.full(len(q), NONE, np.uint32)
    i = np.flatnonzero((cover != fr.COVER) & (q @ s > 0))
    lim, top = limit(tab, h16), int(limit(tab, int(h16.max()) if len(h16) else 0))
    base = (q * q).sum(1)
    for j in range(1, 2 * REACH + 1):                                  # a straight line from the ground to the sun, half a square at a time
        v = q[i] + ((s * (j * tab.stride)) >> 15)
        rise = (v * v).sum(1) - base[i]
        keep = rise < top
        i, v, rise = i[keep], v[keep], rise[keep]
        if i.size == 0:
            break
        sq = tab.square(v)
        hit = rise < lim[sq]                                           # bare ground has limit 0; rise is never below 0 there
        by[i[hit]] = sq[hit]
        i = i[~hit]
    return by


def move(mode, light, by, cover, field, split, store, share16, smax):
    """One step, after the sun has fallen and before the forest pass. Changes light, field (F, S) and store in place, all uint64.
    split: share of plains food per square /65536. Returns dict(moved, spilled, gift)."""
    S = len(light)
    want = np.where(by != NONE, (light * np.uint64(share16)) >> np.uint64(16), 0).astype(np.uint64)
    hit = np.flatnonzero(want)
    catch = np.zeros(S, np.uint64)
    np.add.at(catch, by[hit].astype(np.int64), want[hit])
    moved, gift = int(want.sum()), 0
    take = want
    if mode == EVEN:
        open_ = cover != fr.COVER
        lit = int(light[open_].sum())
        f24 = (moved << 24) // lit if lit else 0
        take = np.where(open_, (light * np.uint64(f24)) >> np.uint64(24), 0).astype(np.uint64)
        gift = moved - int(take.sum())                                 # rounding, under one unit a square: counted as sunlight
    part = (take * split) >> np.uint64(16)
    field[2] -= part
    field[0] -= take - part
    light -= take
    room = np.where(store < np.uint64(smax), np.uint64(smax) - np.minimum(store, np.uint64(smax)), 0).astype(np.uint64)
    kept = np.minimum(catch, room)
    spill = catch - kept                                               # a full tree lets it fall on its own ground
    store += kept
    part = (spill * split) >> np.uint64(16)
    field[2] += part
    field[0] += spill - part
    return dict(moved=moved, spilled=int(spill.sum()), gift=gift)
