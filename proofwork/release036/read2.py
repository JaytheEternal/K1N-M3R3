import sys; sys.path.insert(0, "gpu")
import numpy as np, globe_geom as gg, globe_cpu as gc, recipe
d = np.load("F:/Kinmere-data/release036/grove.npz"); f = d["falls"]; t = d["t"]; who = d["who"].astype(int); W = d["waste"].astype(np.int64); low = d["low"]; cov = d["cover"]; led = d["led"]
p = recipe.lowlands_params(64, 1); N = 64; s = np.arange(6 * N * N); C = gg.pos_to_dir(s // (N * N), (s // N) % N, s % N, N); sp = float(d["split_q"]); u = np.pi / 2 / N
ll = lambda c: "lat %.0f lon %.0f" % (np.degrees(np.arcsin(c[2])), np.degrees(np.arctan2(c[1], c[0])))
print("forest squares in the world: start %d end %d" % (cov[0].sum(), cov[-1].sum()))
i0 = np.searchsorted(t, 29020); left = set(np.flatnonzero(cov[i0]).tolist()); comp = []
while left:
    g = [left.pop()]; k = 0
    while k < len(g):
        near = [q for q in left if C[q] @ C[g[k]] > np.cos(1.6 * u)]; left -= set(near); g += near; k += 1
    comp.append(np.array(g))
print("forests at 29,020:", len(comp), "sizes", sorted(map(len, comp))[::-1][:12])
print("all falls 29,021 to 29,030:")
for T, q, e, l in f[(f[:, 0] > 29020) & (f[:, 0] < 29031)]:
    g = [x for x in comp if q in x][0]
    print(" t", T, "sq", q, ll(C[q]), "waste %.0f splits" % (e / sp), "forest of", len(g), "sun", round(float(np.array(gc.sun_vector(p, int(T))) @ C[q] / np.linalg.norm(gc.sun_vector(p, int(T)))), 2), "| trees of it left at +500 +1000 end:", *[int(cov[min(np.searchsorted(t, T + x), len(t) - 1)][g].sum()) for x in (500, 1000, 9999)], "| that square covered again:", bool(cov[-1][q]))
for q in f[(f[:, 0] == 29025)][np.argsort(-f[f[:, 0] == 29025][:, 2])][:3, 1]:
    r = {k: np.flatnonzero(C @ C[q] > np.cos((k + .5) * u)) for k in (0, 1, 3)}
    print("square", q, ll(C[q]))
    for T in (29020, 29025, 29030, 29035, 29040, 29050, 29060, 29080, 29100, 29150, 29200, 29300, 29500):
        i = np.searchsorted(t, T); print("  %d waste here %.1f within 1 %.1f within 3 %.1f splits | creatures (waste grass plains own all) here %s within 1 %s within 3 %s" % (t[i], W[i][r[0]].sum() / sp, W[i][r[1]].sum() / sp, W[i][r[3]].sum() / sp, who[i][:, r[0]].sum(1), who[i][:, r[1]].sum(1), who[i][:, r[3]].sum(1)))
b = led[:, 2]; k = led[:, 4] > 0; print("births a step: usual %.0f, one to four steps after a fall %.0f, largest %d at %d" % (np.median(b), np.mean([b[i + 1:i + 5].max() for i in np.flatnonzero(k)[:-5]]), b.max(), led[b.argmax(), 0]))
i = np.flatnonzero(led[:, 0] == 29025)[0]; print("births 29,020 to 29,040", b[i - 5:i + 15], "dumped", led[i, 4] / sp)
print("share of steps with fallen trees %.3f" % k.mean(), "median waste a fall %.0f splits" % np.median(f[:, 2] / sp), "waste from trees per step vs births", round(led[:, 4].sum() / sp / len(led), 1), round(b.mean(), 1))
