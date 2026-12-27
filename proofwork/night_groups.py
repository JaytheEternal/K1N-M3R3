# night_groups.py -- are there sun eaters on the dark side, and how bunched up are they? From whole-world films, day by day. Reads only.
# Usage: python -B proofwork/night_groups.py FILM [FILM ...]   (names without -film.bin)
import os
import sys
import types
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gpu"))
import numpy as np
import film
import globe_cpu as gc

B = 4   # blocks of 4 x 4 squares


def directions(N):
    W = 2048
    sq = film.pixels(N, W)
    lon = -np.pi + (np.arange(W) + 0.5) * 2 * np.pi / W
    lat = np.pi / 2 - (np.arange(W // 2) + 0.5) * np.pi / (W / 2)
    d = (np.cos(lat)[:, None] * np.cos(lon), np.cos(lat)[:, None] * np.sin(lon), np.broadcast_to(np.sin(lat)[:, None], sq.shape))
    n = np.bincount(sq.ravel(), minlength=6 * N * N)
    return np.stack([np.bincount(sq.ravel(), x.ravel(), minlength=6 * N * N) / np.maximum(n, 1) for x in d], 1), n > 0


def patchy(c):
    """how much more uneven than chance, whatever the number of creatures: 0 = scattered at random, 1 = spread as large as the mean"""
    m = c.mean()
    return (c.var() - m) / m ** 2 if m > 0 else np.nan


def pool(x, N):
    return x.reshape(6, N // B, B, N // B, B).sum((2, 4)).ravel()


def read(path):
    """day x (way 1, way 2) x (share of them deep in the night, patchiness there)"""
    hd = film.head(path)
    N = hd["N"]
    d, seen = directions(N)
    days = {}
    for t, c in film.looks(path):
        day = (t - hd["t0"]) / hd["day"]
        if day == 0:
            continue
        s = np.array(gc.sun_vector(types.SimpleNamespace(**hd["sun"]), int(t)), float) / 32768.0
        dark = pool(((d @ s < -0.25) & seen).astype(int), N) == B * B   # well past sunset, whole blocks
        c = np.asarray(c).reshape(5, -1).astype(float)
        row = []
        for w in (1, 2):
            q = pool(c[w], N)
            row.append((q[dark].sum() / q.sum(), patchy(q[dark])))
        days.setdefault(int(np.ceil(day)), []).append(row)
    return {k: np.array(v).mean(0) for k, v in days.items()}


if __name__ == "__main__":
    rng = np.random.default_rng(1)
    print("made-up: scattered %.2f and %.2f (rare), in clumps of 20 %.2f" % (patchy(rng.poisson(8, 6000)), patchy(rng.poisson(0.5, 60000)), patchy(20 * rng.poisson(0.4, 6000))))
    R = {os.path.basename(p): read(p + "-film.bin") for p in sys.argv[1:]}
    for w, name in enumerate(("grass eaters", "plains eaters")):
        print(name, "-- share deep in the night %, patchiness there")
        for k in (1, 2, 3, 4, 6, 8, 12, 16):
            print("  day %2d  " % k + "   ".join("%s %4.1f %5.2f" % (n, 100 * r[k][w, 0], r[k][w, 1]) for n, r in R.items() if k in r))
