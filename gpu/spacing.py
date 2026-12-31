"""Spacing: bodies that can't pass through each other. The slow answer key (whole numbers, numpy) of spec-SPACING.md.

step() is part A of the spec: after p_move_death, before births. The card (spacing.wgsl) must give the same numbers.
How the pairs are found does not matter: every sum is over whole numbers, so the order can't change it.
"""
import numpy as np

ONE = 65536            # one square
R16 = 10923            # radius of a body with one unit of energy: a sixth of a square, so a third of a square wide
RMAX = 32767           # largest radius: two bodies never reach farther than one square
SMALL = 8              # small moves per step
TOP = 2 ** 31 - 1       # most that press can hold
SMAX = 16384           # most a creature is shoved after one small move: a quarter of a square


def isqrt(x):
    """floor(sqrt(x)) of whole numbers below 2^62, exact."""
    x = np.asarray(x, np.int64)
    r = np.sqrt(x.astype(np.float64)).astype(np.int64)
    r = np.where(r * r > x, r - 1, r)
    return np.where((r + 1) * (r + 1) <= x, r + 1, r)


def cut(x, n):
    """x / n cut toward zero (n > 0), as WGSL's / on i64."""
    x = np.asarray(x, np.int64)
    return np.sign(x) * (np.abs(x) // n)


def radius(e, r16=R16):
    """A1. e = stored energy, 2^20 = one unit."""
    return np.minimum(isqrt((np.asarray(e, np.int64) * (r16 * r16)) >> 20), RMAX)


def limit(x, y, most):
    """The vector (x, y), shortened to `most` if it is longer."""
    big = np.maximum(np.abs(x), np.abs(y)) >= 2 ** 30         # a huge pile: scale down first, or the squares pass 2^63
    x, y = np.where(big, cut(x, ONE), x), np.where(big, cut(y, ONE), y)
    s2 = x * x + y * y
    s = np.maximum(isqrt(s2), 1)
    over = s2 > most * most
    return np.where(over, cut(x * most, s), x), np.where(over, cut(y * most, s), y)


def seen_from(EM, f, d, p, q, L):
    """Points (p, q) of the face across side d of face f, in f's own axes (the crossing undone, as in spec BOND P2)."""
    _, dp, rev = (int(z) for z in EM[f, d, :3])
    inward, along = (p, q) if dp in (0, 1) else (q, p)
    o = inward if dp in (1, 3) else L - 1 - inward
    s = L - 1 - along if rev == 1 else along
    out = L + o if d in (0, 2) else -1 - o
    return (out, s) if d in (0, 1) else (s, out)


def pairs(EM, f, a, b, L, reach=ONE):
    """All directed pairs (i, j) with |j - i| <= reach, and D = j - i in i's axes. Faces that touch are looked across."""
    from scipy.spatial import cKDTree   # only the slow answer key needs scipy
    I, J, X, Y = [], [], [], []
    for g in range(6):
        own = np.flatnonzero(f == g)
        if own.size == 0:
            continue
        idx, xs, ys = [own], [a[own]], [b[own]]
        for d in range(4):
            far = np.flatnonzero(f == EM[g, d, 0])
            x, y = seen_from(EM, g, d, a[far], b[far], L)
            near = (x >= -reach) & (x < L + reach) & (y >= -reach) & (y < L + reach)
            idx.append(far[near]); xs.append(x[near]); ys.append(y[near])
        idx, xs, ys = (np.concatenate(z) for z in (idx, xs, ys))
        t = cKDTree(np.c_[xs, ys].astype(np.float64))
        k = t.query_pairs(reach + 1, output_type="ndarray")
        k = np.concatenate([k, k[:, ::-1]])
        k = k[k[:, 0] < own.size]                     # i stands on this face; j may be seen across a side
        I.append(idx[k[:, 0]]); J.append(idx[k[:, 1]])
        X.append(xs[k[:, 1]] - xs[k[:, 0]]); Y.append(ys[k[:, 1]] - ys[k[:, 0]])
    if not I:
        z = np.zeros(0, np.int64)
        return z, z, z, z
    return tuple(np.concatenate(z) for z in (I, J, X, Y))


def shoves(EM, slot, f, a, b, r, e, L, turn):
    """A4. (Sx, Sy) = the way each creature gives, before the limit; press = how hard it is pressed. turn = t + k."""
    i, j, dx, dy = pairs(EM, f, a, b, L, 2 * int(r.max()) if len(r) else 0)
    d2 = dx * dx + dy * dy
    k = d2 < (r[i] + r[j]) ** 2
    i, j, dx, dy, d2 = i[k], j[k], dx[k], dy[k], d2[k]
    d = isqrt(d2)
    same = d == 0                                      # the very same spot: the lower slot goes to the minus side
    side = np.where(slot[i] < slot[j], 1, -1)
    on_v = ((slot[i] + slot[j] + turn) & 1) == 1
    dx = np.where(same & ~on_v, side, dx)
    dy = np.where(same & on_v, side, dy)
    d = np.where(same, 1, d)
    gap = np.maximum(r[i] + r[j] - d, 0)
    give = gap * ((e[j] << 16) // (e[i] + e[j]))       # my share is the other one's part of the weight
    n = len(f)
    S = [np.zeros(n, np.int64) for _ in range(3)]
    np.add.at(S[0], i, cut(-dx * give, d * 2 * ONE))
    np.add.at(S[1], i, cut(-dy * give, d * 2 * ONE))
    np.add.at(S[2], i, give // (2 * ONE))
    return S


def step(EM, cross, slot, f, a, b, wx, wy, e, L, vmax16, t, small=SMALL, r16=R16, on_move=None):
    """Part A for the living creatures (int64 arrays): slot number, face, place, wanted speed, energy after paying.
    Gives (f, a, b, vx, vy, tu, tv, press). on_move(f, a, b, mx, my) is called before every move (for counting)."""
    r = radius(e, r16)
    ax = ay = tu = tv = press = np.zeros(len(f), np.int64)

    def go(mx, my):
        nonlocal f, a, b, wx, wy, ax, ay, tu, tv
        if on_move is not None:
            on_move(f, a, b, mx, my)
        x, y, g = a + mx, b + my, f
        f, a, b, wx, wy = cross(EM, g, x, y, wx, wy, L)          # all vectors turn with the axes at a cube edge
        _, _, _, ax, ay = cross(EM, g, x, y, ax + mx, ay + my, L)
        _, _, _, tu, tv = cross(EM, g, x, y, tu, tv, L)

    for k in range(small):
        go(cut(wx * (k + 1), small) - cut(wx * k, small), cut(wy * (k + 1), small) - cut(wy * k, small))   # A3
        sx, sy, pr = shoves(EM, slot, f, a, b, r, e, L, t + k)                                             # A4
        sx, sy = limit(sx, sy, SMAX)
        tu, tv, press = tu + sx, tv + sy, np.minimum(press + pr, TOP)
        go(sx, sy)                                                                                        # A5
    vx, vy = limit(ax, ay, vmax16)                                                                         # A6
    return f, a, b, vx, vy, tu, tv, press
