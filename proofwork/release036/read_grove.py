import sys; sys.path.insert(0, "gpu")
import numpy as np, globe_geom as gg, globe_cpu as gc, recipe
d = np.load("F:/Kinmere-data/release036/grove.npz"); f = d["falls"]; t = d["t"]; who = d["who"]; W = d["waste"]; low = d["low"]
p = recipe.lowlands_params(64, 1); geom = gc.build_geometry(p) if hasattr(gc, "build_geometry") else None
N = 64; s = np.arange(6 * N * N); C = gg.pos_to_dir(s // (N * N), (s // N) % N, s % N, N)
split = float(d["split_q"]); print("split energy", split, "alive", d["led"][[0, -1], 1])
print("typical waste a square: land %.4f low %.4f of a split" % (np.median(W[0][~low]) / split, np.median(W[0][low]) / split))
# groups of squares that fell in the same tick and touch
ev = []
for T in np.unique(f[:, 0]):
    q = f[f[:, 0] == T]; left = set(range(len(q)))
    while left:
        g = [left.pop()]; i = 0
        while i < len(g):
            near = [k for k in left if C[q[k, 1]] @ C[q[g[i], 1]] > np.cos(1.6 * np.pi / 2 / N)]
            left -= set(near); g += near; i += 1
        ev.append((int(T), len(g), int(q[g, 2].sum()), q[g, 1], int(q[g, 3].sum())))
print("falls", len(f), "groups", len(ev), "largest sizes", sorted([e[1] for e in ev])[-10:])
ev.sort(key=lambda e: -e[2])
near_of = lambda c, r: np.flatnonzero(C @ c > np.cos(r * np.pi / 2 / N))
for T, n, dump, q, nl in ev[:14] + sorted([e for e in ev if 28950 < e[0] < 29150], key=lambda e: -e[2])[:6]:
    c = C[q].mean(0); c /= np.linalg.norm(c); a = near_of(c, 5); i = np.searchsorted(t, T); at = lambda x: who[min(max(x, 0), len(t) - 1)][:, a].sum(1)
    sun = np.array(gc.sun_vector(p, T), float); sun /= np.linalg.norm(sun)
    dl = min(np.arccos(np.clip(C[low] @ c, -1, 1))) / (np.pi / 2 / N)
    print("t %d squares %d on low %d waste %.1f splits, lat %.0f lon %.0f, sun height %.2f, to low %.1f sq | who near before %s +100 %s +300 %s +800 %s" % (
        T, n, nl, dump / split, np.degrees(np.arcsin(c[2])), np.degrees(np.arctan2(c[1], c[0])), sun @ c, dl, at(i - 2), at(i + 20), at(i + 60), at(i + 160)))
