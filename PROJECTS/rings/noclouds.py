# noclouds.py SAVE [SAVE ...] -- the night count of gather.py for worlds of any size, read only, no graphics card. Skips worlds with clouds
# or without a forest. One line per save: creatures per square, 1.00 = the average land on the night side.
import json
import os
import sys

import numpy as np

import rings_lib as r

GEOM = {}
rows = []
for f in sys.argv[1:]:
    with np.load(f, allow_pickle=False) as z:
        p = json.loads(str(z["settings"]))
        clouds = p.get("clouds", 0) or any(c[1] == "clouds" and c[2] for c in json.loads(str(z["record"]))["changes"]) if "record" in z.files else p.get("clouds", 0)
        if "fcover" not in z.files or clouds:
            print("%-46s skipped (%s)" % (os.path.basename(f), "clouds" if clouds else "no forest"))
            continue
        P, t, N = z["parts"], int(z["t"]), p["N"]
        cover, soil = z["fcover"] > 0, z["fsoil"]
        tmap = z["tmap"] if "tmap" in z.files else np.zeros(cover.size, np.uint32)
    if N not in GEOM:
        g = r.gg.build_geom(N)
        c = g["centre"]
        GEOM[N] = np.asarray(g["nbr"]).astype(np.int64), c / np.linalg.norm(c, axis=1, keepdims=True), g["area"] / g["area"].mean()
    nbr, cen, area = GEOM[N]
    at = P[r.gc.ROW_ALIVE] == 1
    sq = (P[r.gc.ROW_FACE][at].astype(np.int64) * N + (P[r.gc.ROW_PU][at] >> 16)) * N + (P[r.gc.ROW_PV][at] >> 16)
    n = np.bincount(sq, minlength=cover.size)
    land = r.ground(tmap) < 2
    assert p["day_steps"] == 4300 and p["tilt_deg"] == 0
    h, tree = r.height(t, cen), cover & land
    d = r.dist(tree, nbr)
    out = []
    for side in (h < -.1, h > .1):
        m = side & land
        den = lambda k: n[k].sum() / max(area[k].sum(), 1e-9)
        out += [den(m & tree) / den(m), den(m & ~tree & (d <= 8)) / den(m), den(m & (d > 8)) / den(m)]
    rows.append(out)
    print("%-46s N %d day %6.2f trees %2.0f%% lowlands %-3s | night: on trees %.2f near %.2f far %.2f | day: on trees %.2f" % (
        "/".join(f.replace("\\", "/").split("/")[-2:])[-46:], N, t / 4300, 100 * tree[land].mean(), "yes" if (~land).any() else "no", *out[:4]), flush=True)
a = np.array(rows)
print(len(a), "saves; night on trees: middle %.2f, lowest %.2f, highest %.2f; more than average in %d; more than far in %d" % (
    np.median(a[:, 0]), a[:, 0].min(), a[:, 0].max(), (a[:, 0] > 1).sum(), (a[:, 0] > a[:, 2]).sum()))
