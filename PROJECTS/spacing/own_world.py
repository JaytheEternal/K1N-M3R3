# own_world.py SAVE...: ties, the "stay" gene against the idle genes, and the crowd at the poles, read from viewer saves. No world is made, no card.
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "gpu"))
import bp_terrain, globe_cpu as gc, globe_geom as gg
WAYS = ("waste", "grass", "plains", "own waste", "everything")
for f in sys.argv[1:]:
    z = np.load(f, allow_pickle=False)
    s = json.loads(str(z["settings"]))
    N, t = s["N"], int(z["t"])
    P = z["parts"].reshape(-1, s["capacity"])
    q = np.flatnonzero(P[gc.ROW_ALIVE] == 1)
    G, way = z["bgen"] / 65536, bp_terrain.ways(P[gc.ROW_A:gc.ROW_A + 4][:, q])
    tied = (z["bond"] != 0xFFFFFFFF).any(axis=1)
    assert len(G) == len(tied) == q.size
    d = gg.pos_to_dir(P[gc.ROW_FACE, q], P[gc.ROW_PU, q], P[gc.ROW_PV, q], N * 65536)
    sq = (P[gc.ROW_FACE, q].astype(np.int64) * N + (P[gc.ROW_PU, q] >> 16)) * N + (P[gc.ROW_PV, q] >> 16)
    print("\n== %s  day %.2f  alive %d  tied %.1f %%  spacing %s  same directions %s  clouds %s" % (os.path.basename(f), t / s["day_steps"], q.size,
          100 * tied.mean(), z["spacing"].tolist() if "spacing" in z.files else 0, "compass" in z.files, s.get("clouds")))

    def line(lab, m):
        if not m.any():
            return
        g, idle = G[m].mean(axis=0), G[m][:, 2:].mean(axis=0)
        b = np.digitize(G[m][:, 0], (.1, .3, .5, .7, .9))
        print("  %-11s %7d = %4.1f %%  tied %4.1f %%  stay %.3f valve %.3f  idle genes: mean %.3f, spread %.3f, from %.3f to %.3f | tied %% by stay (<.1 .1 .3 .5 .7 .9+) %s" % (
            lab, m.sum(), 100 * m.mean(), 100 * tied[m].mean(), g[0], g[1], idle.mean(), idle.std(ddof=1), idle.min(), idle.max(),
            [round(100 * float(tied[m][b == k].mean())) if (b == k).any() else None for k in range(6)]))
    line("all", np.ones(q.size, bool))
    for k, lab in enumerate(WAYS):
        line(lab, way == k)
    away = np.arccos(np.clip(np.abs(d[:, 2]), 0, 1)) * 2 * N / np.pi        # squares to the nearer pole
    x = gg.build_geom(N, d16=gc.GlobeParams().d16, init_amount=0)["centre"]
    ground = np.arccos(np.clip(np.abs(x[:, 2]), 0, 1)) * 2 * N / np.pi
    for lab, c, g in (("north", d[:, 2] > 0, x[:, 2] > 0), ("south", d[:, 2] < 0, x[:, 2] < 0)):
        for r in (4, 12):
            m, a = c & (away < r), (g & (ground < r)).sum()
            print("  within %2d squares of the %s pole: %d creatures on %d squares = %.2f times the world's mean per square; tied %.0f %%; ways %s" % (
                r, lab, m.sum(), a, m.sum() / a / (q.size / len(x)), 100 * tied[m].mean() if m.any() else 0,
                [int((m & (way == k)).sum()) for k in range(5)]))
