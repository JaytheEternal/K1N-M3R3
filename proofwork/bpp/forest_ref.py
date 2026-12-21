# forest_ref.py - the integer forest answer key for the Kinmere sim (job FA-CODE).
# Slow living layer of trees on the globe's ground squares. Numpy only, CPU only.
# Fixed point: Q16 = 65536 means 1.0, Q32 = 2**32 means 1.0.
# All maths in numpy uint64 / int64, never floats, except light16 (computed once, then uploaded).
import numpy as np
import field_cpu as fc

# CONSTANTS (setting W; one forest tick = dt = 0.01 day = 43 sim steps)
TICK_STEPS = 43        # sim steps in one forest tick
A16      = 5243        # round(dt * c 8 * 2**16)              spread
B32      = 4295        # round(dt * sp 1e-4 * 2**32)          sprout
S_GROW16 = 52429       # round(0.8 * 2**16)                   no seedling below this soil
S_DIE16  = 19661       # round(0.3 * 2**16)                   trees may die below this soil
P_DIE32  = 85899346    # round(dt * m0 2 * 2**32)             death chance per tick
U32      = 10737418    # round(dt * u 0.25 * 2**32)           soil use under trees
K32      = 8589935     # round(dt * k 0.2 * 2**32)            soil refill on bare ground
DIS16    = 19661       # round(0.3 * 2**16)                   +-30% disorder on the refill
SEEDS    = 12          # starting forest squares
COVER    = 255         # a forest square's cover value (bare = 0)


def fseed(seed):
    """Own hash stream seed: pcg(seed ^ 0xF0E57)."""
    return fc.pcg(np.array([seed ^ 0xF0E57]))[0]


def init_key(seed, salt):
    """Per-init key: pcg(fseed(seed) ^ (0x80000000 | salt)); salt 1 soil, 2 seeds, 3 disorder."""
    return fc.pcg(np.array([int(fseed(seed)) ^ (0x80000000 | salt)]))[0]


def tick_key(seed, t):
    """Per-tick key: pcg(fseed(seed) ^ t); t is the forest tick number, 0 <= t < 2**31."""
    return fc.pcg(np.array([int(fseed(seed)) ^ int(t)]))[0]


def init_state(seed, S, seeds=SEEDS):
    """Initial world -> (cover uint32 (S,), soil uint32 (S,), kq32 uint64 (S,))."""
    sq = np.arange(S, dtype=np.uint64)
    soil = (fc.pcg(sq ^ np.uint64(init_key(seed, 1))) >> np.uint64(16)).astype(np.uint32)
    cover = np.zeros(S, dtype=np.uint32)
    h2 = fc.pcg(sq ^ np.uint64(init_key(seed, 2)))
    first = np.lexsort((np.arange(S), h2))[:seeds]      # smallest hashes, ties -> lower sq
    cover[first] = COVER
    x = 2 * (fc.pcg(sq ^ np.uint64(init_key(seed, 3))) >> np.uint64(16)).astype(np.int64) - 65535
    kq32 = (np.int64(K32) + ((np.int64(K32) * np.int64(DIS16) * x) >> np.int64(32))).astype(np.uint64)
    return cover, soil, kq32


def light16(centre):
    """Daily mean sun, tilt 0: c = centre/|centre|; light16 = round(cosl / mean(cosl) * 65536) as uint32."""
    centre = np.asarray(centre, dtype=np.float64)
    c = centre / np.linalg.norm(centre, axis=1, keepdims=True)
    cosl = np.sqrt(np.maximum(0.0, 1.0 - c[:, 2] ** 2))
    return np.round(cosl / cosl.mean() * 65536.0).astype(np.uint32)


def probabilities(cover, soil, light16, nbr):
    """-> (p_grow uint64 (S,), p_die uint64 (S,)), both Q32. nbr: geom['nbr'], shape (S, 4)."""
    nb = np.asarray(nbr).astype(np.int64)
    su = soil.astype(np.uint64)
    lu = light16.astype(np.uint64)
    n = (cover[nb] == COVER).sum(axis=1).astype(np.uint64)          # forested neighbours, 0..4
    a = (np.uint64(A16) * su * lu) >> np.uint64(16)
    p_spread = (a * n * n) >> np.uint64(4)
    s2 = (su * su) >> np.uint64(16)
    s4 = (s2 * s2) >> np.uint64(16)
    p_sprout = (np.uint64(B32) * s4) >> np.uint64(16)
    p_grow = np.minimum(p_spread + p_sprout, np.uint64(0xFFFFFFFF))
    p_grow = np.where(su < np.uint64(S_GROW16), np.uint64(0), p_grow)
    p_die = np.where(su < np.uint64(S_DIE16), np.uint64(P_DIE32), np.uint64(0))
    return p_grow.astype(np.uint64), p_die.astype(np.uint64)


def tick(cover, soil, light16, kq32, nbr, seed, t):
    """One forest tick on the OLD cover/soil (all squares update at once) -> (new cover, new soil) uint32."""
    S = cover.shape[0]
    p_grow, p_die = probabilities(cover, soil, light16, nbr)
    r = fc.pcg(np.arange(S, dtype=np.uint64) ^ np.uint64(tick_key(seed, t)))
    born = (cover == 0) & (r < p_grow)
    died = (cover == COVER) & (r < p_die)
    su = soil.astype(np.uint64)
    ku = kq32.astype(np.uint64)
    new_soil = np.where(cover == COVER,
                        su - ((np.uint64(U32) * su) >> np.uint64(32)),
                        su + ((ku * (np.uint64(65536) - su)) >> np.uint64(32)))
    new_cover = np.where(((cover == COVER) & ~died) | born, np.uint32(COVER), np.uint32(0))
    return new_cover.astype(np.uint32), new_soil.astype(np.uint32)


def run(cover, soil, light16, kq32, nbr, seed, t0, n_ticks):
    """Ticks t0 .. t0 + n_ticks - 1 -> (cover, soil, cover_share list of n_ticks floats)."""
    shares = []
    for t in range(t0, t0 + n_ticks):
        cover, soil = tick(cover, soil, light16, kq32, nbr, seed, t)
        shares.append(float((cover == COVER).mean()))
    return cover, soil, shares
