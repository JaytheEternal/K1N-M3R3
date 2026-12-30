# rings_lib.py -- shared pieces of the ring study: geometry, night, and the forest's clock per square.
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "gpu"))
import globe_cpu as gc
import globe_geom as gg
import terrain

DATA = "F:/Kinmere-data/rings-1230"
P = gc.GlobeParams(N=200, F=4, sun_total=14648.4, day_steps=4300)
PHASES = ["young trees", "older trees", "oldest trees", "just died", "resting", "ready to grow"]


def geom():
    path = os.path.join(DATA, "geom200.npz")
    if not os.path.exists(path):
        g = gg.build_geom(200)
        np.savez(path, nbr=np.asarray(g["nbr"]), centre=g["centre"], area=g["area"])
    z = np.load(path)
    c = z["centre"]
    return z["nbr"].astype(np.int64), c / np.linalg.norm(c, axis=1, keepdims=True), z["area"]


def ground(tmap):
    """0 grass (first food), 1 dry plains (second food), 2 lowland"""
    split, _, kind = terrain.unpack(tmap)
    return np.where(kind == terrain.LOW, 2, np.where(split > 32768, 1, 0))


def height(t, centre):
    """height of the sun over every square, sine: below 0 is night"""
    s = np.array(gc.sun_vector(P, int(t)), float) / 32768
    return centre @ s


def phase(cover, soil):
    """the forest's clock: 0..2 trees by soil left, 3 just died, 4 soil refilling, 5 soil rich enough again"""
    s = soil / 65536
    return np.where(cover > 0, np.where(s > .6, 0, np.where(s > .4, 1, 2)), np.where(s < .45, 3, np.where(s < .8, 4, 5)))


def dist(src, nbr, top=40):
    d = np.full(src.size, top, np.int32)
    d[src] = 0
    for k in range(1, top):
        d[(d == top) & (d[nbr] == k - 1).any(axis=1)] = k
    return d
