# night_state.py -- who are the sun eaters on the dark side? From films (body sizes) and from end saves (bonds, energy, food). Reads only.
# Usage: python -B proofwork/night_state.py RUN [RUN ...]   (paths without -film.bin / -world.npz)
import json
import os
import sys
import types
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gpu"))
import numpy as np
import bp_terrain
import film
import globe_cpu as gc
import night_groups as ng


def sun(hd, t):
    return np.array(gc.sun_vector(types.SimpleNamespace(**hd["sun"]), int(t)), float) / 32768.0


def from_films(run):
    """squares where every creature is of one way: the body sizes there are the sizes of that way. {(way, dark): tied, all}"""
    hd = film.head(run + "-film.bin")
    d, seen = ng.directions(hd["N"])
    got = {}
    for (t, c), (t2, b) in zip(film.looks(run + "-film.bin"), film.looks(run + "-bodies-film.bin")):
        assert t == t2
        if t == hd["t0"]:
            continue
        c, b = np.asarray(c).reshape(5, -1).astype(np.int64), np.asarray(b).reshape(4, -1).astype(np.int64)
        up, n = d @ sun(hd, t), c.sum(0)
        for w in (1, 2):
            only = (c[w] == n) & (n > 0) & seen
            for name, m in (("dark", up < -0.25), ("light", up > 0.25)):
                k = got.setdefault((w, name), np.zeros(3))
                k += (b[1:, only & m].sum(), b[3, only & m].sum(), n[only & m].sum())
    return got


def from_save(run):
    hd = film.head(run + "-film.bin")
    d, _ = ng.directions(hd["N"])
    with np.load(run + "-world.npz") as z:
        P, F, t = z["parts"], z["field"].astype(np.int64), int(z["t"])
        bond = z["bond"] if "bond" in z.files else None
        Q = json.loads(str(z["settings"]))["Q"]
    live = np.flatnonzero(P[gc.ROW_ALIVE] == 1)
    N = hd["N"]
    sq = (P[gc.ROW_FACE, live].astype(np.int64) * N + (P[gc.ROW_PU, live] >> 16)) * N + (P[gc.ROW_PV, live] >> 16)
    way = bp_terrain.ways(P[gc.ROW_A:gc.ROW_A + 4][:, live])
    tied = np.zeros(live.size, bool)
    if bond is not None:
        tied = (bond[live] != 0xFFFFFFFF).any(1) if bond.shape[0] == P.shape[1] else (bond != 0xFFFFFFFF).any(1)
    up = d @ sun(hd, t)
    E = P[gc.ROW_E, live] / Q
    crowd = np.bincount(sq, minlength=6 * N * N)
    out = []
    for w, food in ((1, 0), (2, 2)):
        for name, m in (("dark", up < -0.25), ("light", up > 0.25)):
            q = (way == w) & m[sq]
            home = m & (np.bincount(sq[way == w], minlength=6 * N * N) == 0)
            out.append((w, name, int(q.sum()), 100 * tied[q].mean(), E[q & tied].mean() if (q & tied).any() else np.nan, E[q & ~tied].mean(),
                        F[food][sq[q]].mean() / Q, F[food][home].mean() / Q))
    return out


if __name__ == "__main__":
    W = {1: "grass", 2: "plains"}
    for run in sys.argv[1:]:
        print(os.path.basename(run))
        if os.path.exists(run + "-bodies-film.bin"):
            for (w, name), k in sorted(from_films(run).items()):
                print("  films, all days  %-6s %-5s  tied %4.1f %%  in bodies of 9 or more %4.1f %%  (%d creature looks)" % (W[w], name, 100 * k[0] / k[2], 100 * k[1] / k[2], k[2]))
        if os.path.exists(run + "-world.npz"):
            for w, name, n, tied, et, es, f1, f0 in from_save(run):
                print("  end save         %-6s %-5s  %6d creatures  tied %4.1f %%  energy tied %.2f single %.2f  own food on their squares %.3f, on squares without them %.3f" % (W[w], name, n, tied, et, es, f1, f0))
