# lowlands_look.py SAVE...: who is in the lowlands, in daylight and in the dark, and who is tied, by way of life. Reads the files only: no world is made.
import json, math, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "gpu"))
import bp_terrain, globe_cpu as gc, globe_geom as gg, terrain
WAYS = ("waste", "grass", "plains", "own waste", "everything")
geoms = {}


def table(lab, way, tied, m):
    n = max(int(m.sum()), 1)
    return "%-34s %7d  %s" % (lab, m.sum(), "  ".join("%s %4.1f%% (tied %2.0f)" % (WAYS[g], 100 * (m & (way == g)).sum() / n, 100 * tied[m & (way == g)].mean() if (m & (way == g)).any() else 0) for g in range(5)))


for f in sys.argv[1:]:
    z = np.load(f, allow_pickle=False)
    s = json.loads(str(z["settings"]))
    N, t = s["N"], int(z["t"])
    p = gc.GlobeParams(**{k: v for k, v in s.items() if k in gc.GlobeParams.__dataclass_fields__})
    P = z["parts"].reshape(-1, s["capacity"])
    q = np.flatnonzero(P[gc.ROW_ALIVE] == 1)
    if N not in geoms:
        geoms[N] = gg.build_geom(N, d16=p.d16, init_amount=p.field_init * p.Q)
    geom = geoms[N]
    kind = np.asarray(terrain.unpack(z["tmap"])[2]) if "tmap" in z.files else None
    low = kind == terrain.LOW
    S = low.size
    sun = (geom["nq"].astype(np.int64) * np.array(gc.sun_vector(p, t), np.int64)).sum(axis=1)
    lit = sun > 0
    sq = (P[gc.ROW_FACE, q].astype(np.int64) * N + (P[gc.ROW_PU, q] >> 16)) * N + (P[gc.ROW_PV, q] >> 16)
    way = bp_terrain.ways(P[gc.ROW_A:gc.ROW_A + 4][:, q])
    tied = np.zeros(q.size, bool)
    if "bond" in z.files:
        b = (z["bond"] != 0xFFFFFFFF).any(axis=1)
        full = np.zeros(s["capacity"], bool)
        at = z["bslots"].astype(np.int64) if "bslots" in z.files and len(z["bslots"]) == len(b) else np.arange(len(b))
        full[at] = b
        tied = full[q]
    spac = z["spacing"].tolist() if "spacing" in z.files else 0
    print("\n== %s  N %d step %d (day %.2f) alive %d  spacing %s clouds %s/%s ties %s  tied %.1f%%" % (os.path.basename(f), N, t, t / s["day_steps"], q.size, spac, s.get("clouds"), s.get("cloud_strength16"), "bond" in z.files, 100 * tied.mean()))
    L, D = low[sq], lit[sq]
    print("  lowlands %.1f%% of the ground; squares lit: lowlands %d, land %d; dark: %d, %d" % (100 * low.mean(), (low & lit).sum(), (~low & lit).sum(), (low & ~lit).sum(), (~low & ~lit).sum()))
    for lab, m in (("everybody", L | ~L), ("lowlands, day", L & D), ("lowlands, night", L & ~D), ("land, day", ~L & D), ("land, night", ~L & ~D)):
        k = {"lowlands, day": low & lit, "lowlands, night": low & ~lit, "land, day": ~low & lit, "land, night": ~low & ~lit}.get(lab, np.ones(S, bool)).sum()
        print("  " + table(lab, way, tied, m), " per square %.2f" % (m.sum() / k))
    for g in range(5):
        m = way == g
        if m.sum():
            print("    of all %-10s: lowlands day %.1f%%, lowlands night %.1f%%, land day %.1f%%, land night %.1f%%" % (WAYS[g], *(100 * (m & x).sum() / m.sum() for x in (L & D, L & ~D, ~L & D, ~L & ~D))))
    far = np.asarray(terrain.edge_dist(kind, geom["nbr"]))[sq]
    dist = far
    for a, b in ((0, 1), (1, 3), (3, 6), (6, 999)):
        for lab, c in (("day", D), ("night", ~D)):
            m = L & c & (dist >= a) & (dist < b)
            if m.any():
                print("  " + table("low %s, %d-%d squares from the edge" % (lab, a, b - 1), way, tied, m))
