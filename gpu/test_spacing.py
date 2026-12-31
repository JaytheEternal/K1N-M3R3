# test_spacing.py -- the slow answer key of spec SPACING against hand-worked cases and laws. Prints SPACING KEY OK.
import sys
import numpy as np
import globe_cpu as gc
import globe_geom as gg
import spacing as sp

EM, N = gg.build_edge_map(), 16
L, U, BAD = N * 65536, 1 << 20, []


def check(ok, name):
    print("OK  " if ok else "FAIL", name, flush=True)
    if not ok:
        BAD.append(name)


def go(rows, small=8, r16=sp.R16, slots=None, t=0):
    """rows = (face, a, b, wx, wy, energy)"""
    z = np.array(rows, np.int64).T
    s = np.arange(z.shape[1]) if slots is None else np.array(slots)
    return np.stack(sp.step(EM, gg.cross, s, z[0], z[1], z[2], z[3], z[4], z[5], L, 65536, t, small, r16), 1)


M = L // 2
check(sp.radius([U, 4 * U, U // 4, 2 ** 31]).tolist() == [10923, 21846, 5461, 32767], "radius: 1, 4 and a quarter unit, and the largest")
# one small move, two equal bodies standing 10000 apart: gap = 21846 - 10000 = 11846, each gives a quarter of it... twice halved
o = go([(0, M, M, 0, 0, U), (0, M + 10000, M, 0, 0, U)], small=1)
g = 11846 * 32768 * 10000 // (10000 * 131072)
check(o[:, 1].tolist() == [M - g, M + 10000 + g] and o[0, 3] == -g and o[1, 5] == g and o[0, 7] == g, "two equal bodies share the way (%d each)" % g)
o = go([(0, M, M, 0, 0, 3 * U), (0, M + 10000, M, 0, 0, U)], small=1)
check(abs((o[1, 1] - M - 10000) - 3 * (M - o[0, 1])) <= 3, "three times the energy gives a third of the way")
o = go([(0, M, M, 0, 0, U)] * 2, small=1)
check(o[0, 1] + o[0, 2] < o[1, 1] + o[1, 2] and (o[0, 3:5] == -o[1, 3:5]).all(), "the very same spot: they part, exactly opposite")
o = go([(0, M, M, 7001, -5003, U), (0, M + 3 * 65536, M, -9, 11, U)])
check(o[0].tolist() == [0, M + 7001, M - 5003, 7001, -5003, 0, 0, 0], "nobody near: the wanted way, exactly, and no touch")

# across every cube edge: the pair in the middle of a face and the same pair astride an edge do the same
rng, ok, far = np.random.default_rng(1), True, 0
for f in range(6):
    for d in range(4):
        for _ in range(20):
            ea, eb = (int(x) for x in rng.integers(U // 4, 6 * U, 2))
            dx, dy = (int(x) for x in rng.integers(1000, 15000, 2)); wx, wy, vx, vy = (int(x) for x in rng.integers(-20000, 20000, 4))
            out = -(dx // 2) - 1
            base = {0: (L + out, M), 1: (-out - dx, M), 2: (M, L + out), 3: (M, -out - dy)}[d]
            if d in (2, 3):
                base = (M, L - 1 - dy // 2 if d == 2 else -(dy // 2) - 1 + 0)
            pts = [(base[0], base[1], wx, wy, ea), (base[0] + dx, base[1] + dy, vx, vy, eb)]
            rows = []
            for a, b, p, q, e in pts:
                rows.append([int(z) for z in gg.cross(EM, f, a, b, p, q, L)] + [e])
            real = go(rows)
            flat = go([(0, M, M, wx, wy, ea), (0, M + dx, M + dy, vx, vy, eb)])
            for k in (0, 1):   # the flat result, carried over the edge, must be the real one
                w = [int(z) for z in gg.cross(EM, f, base[0] + flat[k, 1] - M, base[1] + flat[k, 2] - M, flat[k, 3], flat[k, 4], L)]
                tt = [int(z) for z in gg.cross(EM, f, base[0] + flat[k, 1] - M, base[1] + flat[k, 2] - M, flat[k, 5], flat[k, 6], L)]
                same = w == real[k, :5].tolist() and tt[3:] == real[k, 5:7].tolist() and flat[k, 7] == real[k, 7]
                ok &= same
            far += rows[0][0] != rows[1][0]
check(ok and far > 400, "the same bump astride each of the 24 sides of edges, number for number (%d pairs on two faces)" % far)

# a crowd, also round all 8 corners: the order of the list doesn't matter, the sides of each pair agree
n = 3000
fc = rng.integers(0, 6, n); cor = rng.integers(0, 2, (2, n)); off = (rng.random((2, n)) ** 2 * 2.5 * 65536).astype(np.int64)
a, b = [np.where(cor[k] == 1, L - 1 - off[k], off[k]) for k in (0, 1)]
rows = np.stack([fc, a, b, *rng.integers(-40000, 40000, (2, n)), rng.integers(1, 8 * U, n)], 1)
o = go(rows); q = rng.permutation(n)
check((go(rows[q], slots=q) == o[q]).all(), "a crowd at the corners: any order of the list gives the same")
i, j, dx, dy = sp.pairs(EM, rows[:, 0], rows[:, 1], rows[:, 2], L)
one = set(zip(i.tolist(), j.tolist(), (dx * dx + dy * dy).tolist()))
check(len(one) == len(i) and all((y, x, z) in one for x, y, z in one), "each pair is seen once from both sides at the same distance (%d)" % len(i))
check((o[:, 1:3] >= 0).all() and (o[:, 1:3] < L).all() and (o[:, 3] ** 2 + o[:, 4] ** 2 <= 65538 ** 2).all(), "everybody stays on the globe, below the speed limit")   # the cut may leave one unit over, as in scale_v


def world(spacing, r16=sp.R16, steps=150):
    p = gc.GlobeParams(N=N, sun_total=6000 * (N / 128) ** 2, n0=2 * N * N, capacity=40 * N * N, taxis_gain=0.0, seed=3)
    w = gc.CpuGlobe(p); w.spacing, w.body_r16 = spacing, r16; err = 0
    for _ in range(steps):
        err += abs(w.step()["error"])
    return w, err


on, e2 = world(8)
check(e2 == 0, "the energy books balance on every step")
# bodies of size 0 must be today's world. Only a way over a cube corner may end elsewhere: small moves turn earlier.
off, _ = world(0, steps=0); dot, _ = world(8, 0, steps=0); odd = bad = 0
for _ in range(150):
    dot.parts, dot.field, dot.t = off.parts.copy(), off.field.copy(), off.t
    was = off.parts[[gc.ROW_PU, gc.ROW_PV]].astype(np.int64)
    off.step(); dot.step()
    k = np.flatnonzero((off.parts != dot.parts).any(0)); odd += k.size
    bad += int((np.minimum(was[:, k], L - was[:, k]).max(0) > 65536).sum()) if k.size else 0
check(bad == 0 and odd < 150, "bodies of size 0: today's world, but for %d ways over a corner in 150 steps" % odd)
check((on.touch[on.parts[gc.ROW_ALIVE] != 1] == 0).all() and (on.touch[:, 2] > 0).any(), "touch: felt by the living, 0 for the dead")
print("SPACING KEY " + ("OK" if not BAD else "FAILED: %d" % len(BAD)))
sys.exit(len(BAD) > 0)
