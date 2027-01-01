# lines.py -- what the dense lines in the dark lowlands follow. Reads a save on the processor only; the brains are never read.
# python -B PROJECTS/lines/lines.py SAVE.kin OUT_FOLDER
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "gpu"))
import globe_cpu as gc
import globe_geom as gg
import json
import terrain
from bp_terrain import ways


def read(path):
    with np.load(path, allow_pickle=False) as z:
        p = gc.GlobeParams(**json.loads(str(z["settings"])))
        P = z["parts"]
        at = np.flatnonzero(P[gc.ROW_ALIVE] == 1)
        P = P[:, at]
        d = dict(p=p, t=int(z["t"]), field=z["field"].astype(float), cover=z["fcover"], kind=terrain.unpack(z["tmap"])[2],
                 spacing=z["spacing"] if "spacing" in z.files else None)
    N = p.N
    d["face"], d["pu"], d["pv"] = (P[r].astype(np.int64) for r in (gc.ROW_FACE, gc.ROW_PU, gc.ROW_PV))
    d["vu"], d["vv"] = (P[r].view(np.int32).astype(np.int64) for r in (gc.ROW_VU, gc.ROW_VV))
    d["sq"] = (d["face"] * N + (d["pu"] >> 16)) * N + (d["pv"] >> 16)
    d["way"] = ways(P[gc.ROW_A:gc.ROW_A + 4])
    d["energy"] = P[gc.ROW_E]
    return d


if __name__ == "__main__":
    d = read(sys.argv[1])
    out = sys.argv[2]
    p, N, S = d["p"], d["p"].N, 6 * d["p"].N ** 2
    g = gg.build_geom(N)
    c, nbr = g["centre"], g["nbr"].astype(np.int64)
    low = d["kind"] == terrain.LOW
    sun = c @ (np.array(gc.sun_vector(p, d["t"]), float) / 32768)
    n = np.bincount(d["sq"], minlength=S)
    f, x, y = np.indices((6, N, N)).reshape(3, -1)
    seam = np.minimum(np.minimum(x, N - 1 - x), np.minimum(y, N - 1 - y))
    print("step", d["t"], "alive", d["sq"].size, "spacing", d["spacing"])
    print("\ncreatures a square by rings from the face edge (0 = at the seam)")
    groups = dict(low_night=low & (sun < 0), low_day=low & (sun >= 0), land_night=~low & (sun < 0), land_day=~low & (sun >= 0))
    bins = [(0, 0), (1, 1), (2, 2), (3, 3), (4, 5), (6, 8), (9, 12), (13, 20), (21, 40), (41, 63)]
    print("%-11s" % "ring", *["%7s" % ("%d-%d" % b) for b in bins])
    for name, m in groups.items():
        print("%-11s" % name, *["%7.2f" % n[m & (seam >= a) & (seam <= b)].mean() for a, b in bins], " squares", m.sum())
    print("\nground in the dark lowland by ring (share of its mean): channels 0 grass 1 grass waste 2 plains 3 plains waste")
    m = groups["low_night"]
    for ch in range(4):
        print("%-11d" % ch, *["%7.2f" % (d["field"][ch][m & (seam >= a) & (seam <= b)].mean() / d["field"][ch][m].mean()) for a, b in bins])
    print("way x ring, dark lowland, creatures a square: 0 waste 1 grass 2 plains 3 own waste 4 everything")
    for w in range(5):
        nw = np.bincount(d["sq"][d["way"] == w], minlength=S)
        print("%-11d" % w, *["%7.3f" % nw[m & (seam >= a) & (seam <= b)].mean() for a, b in bins])
    # flat map like the viewer's: longitude across, latitude down
    W, H = 2048, 1024
    lon, lat = np.meshgrid((np.arange(W) + .5) / W * 2 * np.pi - np.pi, np.pi / 2 - (np.arange(H) + .5) / H * np.pi)
    v = np.stack([np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)], -1).reshape(-1, 3)
    pr = v @ gg.FRAMES[:, 0].T
    fa = pr.argmax(1)
    F = gg.FRAMES[fa]
    dn = pr.max(1)
    sqof = [np.clip(((np.arctan((v * F[:, k]).sum(1) / dn) + np.pi / 4) / (np.pi / 2) * N).astype(int), 0, N - 1) for k in (1, 2)]
    sm = (fa * N + sqof[0]) * N + sqof[1]
    np.savez(os.path.join(out, "map-%d.npz" % d["t"]), n=n, low=low, sun=sun, seam=seam, sm=sm.astype(np.int32), field=d["field"], cover=d["cover"])
    img = np.zeros((S, 3))
    img[low] = (0, 0, 60)
    img[~low] = (45, 45, 35)
    img[(d["cover"] > 0)] += (0, 30, 0)
    for w, col in enumerate([(255, 60, 60), (60, 255, 60), (255, 220, 40), (255, 0, 255), (0, 255, 255)]):
        img += np.minimum(np.bincount(d["sq"][d["way"] == w], minlength=S), 6)[:, None] * np.array(col) / 6
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)[sm].reshape(H, W, 3)).save(os.path.join(out, "map-%d.png" % d["t"]))
    img[seam == 0] = (255, 255, 255)
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)[sm].reshape(H, W, 3)).save(os.path.join(out, "map-%d-seams.png" % d["t"]))
