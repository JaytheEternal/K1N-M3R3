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
    z = np.array(rows, np.int64).reshape(-1, 6).T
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


# the very same spot, also for tiny bodies; the axis changes with slots + step
o = go([(0, M, M, 0, 0, 100)] * 2, small=1)
check(o[0, 1:3].tolist() != o[1, 1:3].tolist() and o[1, 7] > 0, "the very same spot: tiny bodies part too")
u, v = (go([(0, M, M, 0, 0, U)] * 2, small=1, slots=[4, 6], t=t) for t in (0, 1))
q = 21845 * 32768 // 131072
check(u[:, 1:3].tolist() == [[M - q, M], [M + q, M]] and v[:, 1:3].tolist() == [[M, M - q], [M, M + q]], "the very same spot: first axis on even, second on odd")

# three bodies round one cube corner: each one's way is the sum of its two bumps, worked out by hand from the distances
ok, e3 = True, (U, 3 * U, U // 2)
for f in range(6):
    for d, sgn in ((0, 1), (1, -1)):
        for w in (2, 3):
            far = lambda s, x: L - 1 - x if s in (0, 2) else x
            p0 = (far(d, 1500), far(w, 2500))                                   # on f itself
            p1 = (far(d, 0) + sgn * 1700, far(w, 900))                          # over the first side, in f's axes
            p2 = (far(d, 700), far(w, 0) + (1300 if w == 2 else -1300))         # over the other side
            at = [[int(z) for z in gg.cross(EM, f, a, b, 0, 0, L)][:3] for a, b in (p0, p1, p2)]
            o = go([(*at[k], 0, 0, e3[k]) for k in range(3)], small=1)
            r, want = [int(z) for z in sp.radius(e3)], [0, 0]
            for k, pt in ((1, p1), (2, p2)):
                x, y = pt[0] - p0[0], pt[1] - p0[1]; s = int(np.floor(np.sqrt(float(x * x + y * y))))
                give = (r[0] + r[k] - s) * ((e3[k] << 16) // (e3[0] + e3[k]))
                want = [want[0] + int(sp.cut(-x * give, 131072 * s)), want[1] + int(sp.cut(-y * give, 131072 * s))]
            want = [int(z) for z in sp.limit(np.int64(want[0]), np.int64(want[1]), 16384)]
            ok &= len({z[0] for z in at}) == 3 and o[0, 5:7].tolist() == want   # it is shoved away from the corner, so it stays on f
check(ok, "three bodies on three faces round every cube corner: the numbers worked out by hand")

# limits, by hand
x, y = sp.limit(np.array([30000, -3, 3110000000, -2 ** 45]), np.array([40000, 4, 0, 2 ** 45]), 16384)
check(x[:3].tolist() == [9830, -3, 16384] and y[:3].tolist() == [13107, 4, 0] and x[3] == -y[3] and abs(int(y[3]) - 11585) <= 1, "the limit: 3-4-5, short, and sums far past 2^31")
o = go([(0, M, M, 60000, 0, U)] + [(0, M - 3000, M, 60000, 0, 8 * U)] * 6)
check(16384 < o[0, 5] <= 8 * 16384 and o[0, 3] <= 65537, "both limits at work: the shove of each small move and the speed")
was, seen = sp.shoves, []
sp.shoves = lambda *z: [0 * z[2], 0 * z[2], 0 * z[2] + 2 ** 29]
o = go([(0, M, M, 0, 0, U)]); sp.shoves = was
check(o[0, 7] == 2 ** 31 - 1, "press is held at 2^31 - 1")
check(go(np.zeros((0, 6), np.int64)).shape == (0, 8) and go([(0, M, M, 5, 6, U)])[0].tolist() == [0, M + 5, M + 6, 5, 6, 0, 0, 0], "nobody at all, and one alone")
z = np.array([(0, M, M, 9000, -7000, U), (0, M + 9000, M, 0, 0, U)], np.int64).T
o = np.stack(sp.step(EM, gg.cross, np.arange(2), *z, L, 65536, 0, 8, on_move=lambda f, a, b, mx, my: seen.append((mx, my))), 1)
check(len(seen) == 16 and (sum(s[0] for s in seen) == o[:, 1] - z[1]).all() and (sum(s[1] for s in seen[1::2]) == o[:, 6]).all(), "on_move sees all 16 moves; the shoves among them are the touch")


# the ready answers for the card are those of today's key, and they do hold bodies on the very same spot
Z, ok = np.load("ref_spacing.npz"), True
for k in [k[:-3] for k in Z.files if k.endswith("_in")]:
    (n_, small, t), z = Z[k + "_set"], Z[k + "_in"].T
    ok &= (np.stack(sp.step(EM, gg.cross, *z, n_ * 65536, 65536, int(t), int(small)), 1) == Z[k + "_out"]).all()
z = Z["same8_in"]
check(ok and len(np.unique(z[:, 1:4], axis=0)) < len(z) / 2 and (z[:, 4:6] == 0).all(), "ref_spacing.npz is up to date and tests the very same spot")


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
on.spacing = 0; on.step(); gone = on.touch is None; on.spacing = 8; on.step(); on.reset()
check(gone and on.touch is None and on.spacing == 0, "touch is gone when spacing is off and after a reset")
print("SPACING KEY " + ("OK" if not BAD else "FAILED: %d" % len(BAD)))
sys.exit(len(BAD) > 0)
