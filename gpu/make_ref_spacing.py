# make_ref_spacing.py -- writes ref_spacing.npz: worlds just before the spacing passes, and the answers of spacing.py.
import sys
import numpy as np
import globe_geom as gg
import spacing as sp

EM, U = gg.build_edge_map(), 1 << 20


def case(N, n, kind, small, t, seed):
    L, g = N * 65536, np.random.default_rng(seed)
    f = g.integers(0, 6, n); a, b = g.integers(0, L, (2, n))
    if kind == "corners":
        c = g.integers(0, 2, (2, n)); o = (g.random((2, n)) ** 2 * 2.5 * 65536).astype(np.int64)
        a, b = [np.where(c[k] == 1, L - 1 - o[k], o[k]) for k in (0, 1)]
    if kind == "pile":
        f[:] = 2; a, b = 5 * 65536 + g.integers(0, 3000, (2, n)); a[:40] = a[0]; b[:40] = b[0]
    e = np.clip(g.normal(1.2, .6, n) * U, 1, 8 * U).astype(np.int64)
    if kind == "even":
        e[: n // 50] = 2 ** 32 - 1 - g.integers(0, 9, n // 50); e[n // 50: n // 25] = 1   # the extremes
    wx, wy = g.integers(-46000, 46000, (2, n))
    if kind == "same":   # nobody wants to move, up to five on the very same spot, tiny bodies among them
        k = np.arange(n) // g.integers(3, 6); f, a, b = f[k], a[k], b[k]; wx[:] = wy[:] = 0; e[::3] = g.integers(1, 200, len(e[::3]))
    slot = np.sort(g.choice(4 * n, n, replace=False))
    out = np.stack(sp.step(EM, gg.cross, slot, f, a, b, wx, wy, e, L, 65536, t, small), 1)
    return np.array([N, small, t], np.int64), np.stack([slot, f, a, b, wx, wy, e], 1), out


if __name__ == "__main__":
    d = {}
    for name, x in dict(even8=(10, 4000, "even", 8, 5, 1), even4=(10, 4000, "even", 4, 6, 2), corners8=(8, 1200, "corners", 8, 7, 3),
                        corners1=(8, 1200, "corners", 1, 8, 4), pile8=(16, 600, "pile", 8, 9, 5), alone=(16, 1, "even", 8, 10, 6), same8=(6, 900, "same", 8, 11, 7), same1=(6, 900, "same", 1, 12, 8)).items():
        d[name + "_set"], d[name + "_in"], d[name + "_out"] = case(*x)
    d["in_columns"] = np.array(["slot", "face", "a", "b", "wanted_u", "wanted_v", "energy"])
    d["out_columns"] = np.array(["face", "a", "b", "speed_u", "speed_v", "tu", "tv", "press"])
    np.savez_compressed(sys.argv[1] if len(sys.argv) > 1 else "ref_spacing.npz", **d)
