# west.py -- Claude-Null's two checks (note 44). 1: do sun eaters drift with the sun (west), and only on the faces whose own
# directions happen to follow east and west? 2: a family that leans "plus v" on face 2 should crowd one of its two half-turn edges
# and be missing at the other. Saves only, processor only. python -B PROJECTS/lines/west.py SAVE [SAVE ...]
import sys

import numpy as np

from lines import gc, gg, read
from bp_terrain import ways  # noqa: F401  (read() uses it)


def frame(p, t, N):
    """Per square: unit vectors of u, v on the sphere, and west = the way the sun's point travels."""
    c = gg.build_geom(N)["centre"].reshape(6, N, N, 3)
    u, v = np.gradient(c, axis=1), np.gradient(c, axis=2)
    s0, s1 = (np.array(gc.sun_vector(p, q), float) for q in (t, t + 400))
    axis = np.cross(s0, s1); axis /= np.linalg.norm(axis)
    west = np.cross(axis, c); west /= np.maximum(np.linalg.norm(west, axis=-1, keepdims=True), 1e-9)
    unit = lambda q: q / np.linalg.norm(q, axis=-1, keepdims=True)
    return unit(u).reshape(-1, 3), unit(v).reshape(-1, 3), west.reshape(-1, 3), (c.reshape(-1, 3) @ s0 > 0), axis, c


for path in sys.argv[1:]:
    d = read(path)
    p, N = d["p"], d["p"].N
    U, V, W, day, axis, c = frame(p, d["t"], N)
    x, y = d["pu"] >> 16, d["pv"] >> 16
    deep = np.minimum(np.minimum(x, N - 1 - x), np.minimum(y, N - 1 - y)) >= min(20, N // 5)
    sq = d["sq"]
    vel = d["vu"][:, None] * U[sq] + d["vv"][:, None] * V[sq]
    north = np.cross(W[sq], c.reshape(-1, 3)[sq])   # sign checked below
    north *= np.sign((north @ axis).mean())
    speed = np.hypot(d["vu"], d["vv"]).mean()
    wv, nv = (vel * W[sq]).sum(1) / speed, (vel * north).sum(1) / speed
    top = np.abs(c[:, N // 2, N // 2] @ axis) > 0.7       # faces over the poles: u is no compass direction there
    sun = d["way"] != 0
    print("\n%s step %d" % (path.replace("\\", "/").split("/")[-1], d["t"]))
    for name, mask in (("sun eaters", sun), ("waste eaters", ~sun)):
        for where, f in (("side faces", ~top[d["face"]]), ("top, bottom", top[d["face"]])):
            txt = "  %-13s%-12s" % (name, where)
            for light, l in (("day", day[sq]), ("night", ~day[sq])):
                m = mask & f & deep & l
                if m.sum() < 300:
                    txt += " %s: too few;" % light
                    continue
                # each square-block's own mean, so that the error allows for neighbours that move together
                b = (d["face"][m] * 64 + (x[m] * 8 // N) * 8 + y[m] * 8 // N)
                k = np.bincount(b, minlength=384)
                bw = np.bincount(b, wv[m], 384)[k > 0] / k[k > 0]
                w = k[k > 0] / k.sum()
                se = np.sqrt((w ** 2 * (bw - (w * bw).sum()) ** 2).sum())
                ang = np.arctan2(nv[m], wv[m])
                q = [np.mean(np.abs((ang - a + np.pi) % (2 * np.pi) - np.pi) < np.pi / 4) for a in (0, np.pi, np.pi / 2, -np.pi / 2)]
                txt += " %s n %6d west drift %+.2f (+-%.2f) W/E/N/S %s;" % (light, m.sum(), (w * bw).sum(), se, " ".join("%2.0f" % (100 * z) for z in q))
            print(txt)
    on2 = d["face"] == 2                                   # check 2
    with np.load(path, allow_pickle=False) as z:
        if "fam" not in z.files:
            continue
        fam = z["fam"]
    if fam.size != sq.size:
        fam = fam[np.flatnonzero(np.load(path)["parts"][gc.ROW_ALIVE] == 1)]
    _, fam = np.unique(fam, return_inverse=True)
    m = on2 & deep
    n = np.bincount(fam[m], minlength=fam.max() + 1)
    lean = np.bincount(fam[m], d["vv"][m], n.size) / np.maximum(n, 1) / speed
    EM = gg.build_edge_map()
    for s in (0, 1, 2, 3):
        if EM[2, s, 3] != -1:
            continue
        line = [N - 1 - x, x, N - 1 - y, y][s]
        out = [None, None]
        for j, sign in enumerate((1, -1)):
            pick = (n[fam] >= 30) & (lean[fam] * sign > 0.25) & on2
            out[j] = "%s: near %5d, further in %5d" % ("plus v " if sign > 0 else "minus v", (pick & (line < 2)).sum(), (pick & (line >= 6) & (line < 8)).sum())
        print("  face 2, half-turn side %s | families leaning %s | %s" % (["+u", "-u", "+v", "-v"][s], *out))
