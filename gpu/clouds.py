# clouds.py -- the cloud table of a world: how much sunlight each square gets, as a whole number /65536 (spec CLOUDS).
# Reference for the graphics card: table() is what the shader must equal, bit for bit. Pure function of the settings and the step.
# The host rounds each wave to whole numbers (as globe_cpu.sun_vector does); everything per square is whole-number maths.
import math

import numpy as np

import field_cpu as fc

OFF, DRIFT, FROZEN = 0, 1, 2
TICK = 43              # steps between two updates: 100 a day
WAVES = 24
WIDTH_DEG = 20.0       # half a wave = one cloud
TURN_DAYS = 4.0        # one trip round the globe, eastward
LIFE_DAYS = 1.5        # how slowly the shapes change
THRU16 = 26214         # 0.4: light that gets through the middle of a cloud
LO, HI = 0, 50          # hundredths of the wave sum's spread where shade begins and is full (about 40 % of the sky is shaded)
STRENGTH16 = 86389     # 1.318: the sun's strength with drifting clouds, set once (24 seeds, 64 days each, natural map)
SALT = 0x434C4F55      # the clouds' own dice
SIN = np.round(16384 * np.sin(2 * np.pi * np.arange(1024) / 1024)).astype(np.int64)   # uploaded once, never computed on the card


def _dice(seed, n):
    """n numbers in (0, 1), from pcg like every other die in the world"""
    base = np.uint64(int(fc.pcg(np.array([(int(seed) ^ SALT) & 0xFFFFFFFF], np.uint64))[0]))
    return (fc.pcg(np.arange(n, dtype=np.uint64) ^ base).astype(np.float64) + 0.5) / 2.0 ** 32


def waves(seed):
    """the sky of one seed: direction and length (turns per globe radius), start (turns), change of start (turns a day)"""
    u = _dice(seed, 6 * WAVES).reshape(6, WAVES)
    z, a = 2 * u[0] - 1, 2 * np.pi * u[1]
    r = np.sqrt(1 - z * z)
    size = (0.7 + 0.6 * u[2]) * 90.0 / (np.pi * WIDTH_DEG)      # = pi / radians(WIDTH) / (2 pi) turns
    k = np.stack([r * np.cos(a), r * np.sin(a), z], 1) * size[:, None]
    rate = np.sqrt(-2 * np.log(u[4])) * np.cos(2 * np.pi * u[5]) / LIFE_DAYS / (2 * np.pi)
    return k, u[3], rate


def words(seed, mode, step, day_steps):
    """(k int64 (WAVES, 3) in turns * 65536 per radius, start int64 (WAVES,) in 0..65535): the uniform of one update"""
    k, start, rate = waves(seed)
    t = 0.0 if mode == FROZEN else (step // TICK) * TICK / day_steps
    a = 2 * math.pi * ((t / TURN_DAYS) % 1.0)
    c, s = math.cos(a), math.sin(a)
    k = np.stack([c * k[:, 0] - s * k[:, 1], s * k[:, 0] + c * k[:, 1], k[:, 2]], 1)     # turning the waves turns the sky
    return np.round(k * 65536).astype(np.int64), np.round(((start + rate * t) % 1.0) * 65536).astype(np.int64) & 65535


def shade(nq, kq, start):
    """uint32 (S,): light let through /65536, before the sun's strength. nq = geom['nq'] (normals * 32768)."""
    total = np.zeros(len(nq), np.int64)
    for i in range(WAVES):
        turn = ((nq.astype(np.int64) @ kq[i]) >> 15) + start[i]        # i64: up to 2^33
        total += SIN[(turn & 65535) >> 6]
    spread = 56756                                                     # round(16384 * sqrt(WAVES / 2))
    lo, hi = LO * spread // 100, HI * spread // 100
    x = (np.clip(total - lo, 0, hi - lo) << 16) // (hi - lo)            # 0..65536
    x = (((x * x) >> 16) * (3 * 65536 - 2 * x)) >> 16                   # soft edges
    return (65536 - (((65536 - THRU16) * x) >> 16)).astype(np.uint32)


def table(nq, seed, mode, step, day_steps, strength16):
    """uint32 (S,): what the light of each square is multiplied by, /65536."""
    if mode == OFF:
        return np.full(len(nq), 65536, np.uint32)
    return ((shade(nq, *words(seed, mode, step, day_steps)).astype(np.int64) * strength16) >> 16).astype(np.uint32)


def strength_frozen(p, geom, K, light_map, seed):
    """A frozen sky's own strength /65536: one day of light with the map, without clouds over with them."""
    import globe_cpu as gc
    m, a, b = shade(geom["nq"], *words(seed, FROZEN, 0, p.day_steps)).astype(np.uint64), 0, 0
    for t in range(0, p.day_steps, TICK):
        x = (gc.sun_light(p, geom, K, gc.sun_vector(p, t)) * light_map.astype(np.uint64)) >> np.uint64(16)
        a, b = a + int(x.sum()), b + int(((x * m) >> np.uint64(16)).sum())
    return 65536 if b == 0 else (2 * a * 65536 + b) // (2 * b)      # no light at all: nothing to make up for
