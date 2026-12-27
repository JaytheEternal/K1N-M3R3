# sightings.py -- Jay's four sightings in stage 1's second world, checked in the films and tables of every run. Reads only.
# Usage: python -B proofwork/sightings.py RUN [RUN ...]   (paths without -film.bin)
import csv
import os
import sys
import types
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gpu"))
import numpy as np
import film
import globe_cpu as gc
import night_groups as ng


def nights(run):
    """plains eaters and all creatures per block, averaged over the looks of a day in which the block lies deep in the night: day x block"""
    hd = film.head(run + "-film.bin")
    N = hd["N"]
    d, seen = ng.directions(N)
    A, B, C, spread = np.zeros((17, 6 * (N // 4) ** 2)), np.zeros((17, 6 * (N // 4) ** 2)), np.zeros((17, 6 * (N // 4) ** 2)), []
    for t, c in film.looks(run + "-film.bin"):
        k = int(np.ceil((t - hd["t0"]) / hd["day"]))
        if k == 0:
            continue
        up = d @ (np.array(gc.sun_vector(types.SimpleNamespace(**hd["sun"]), int(t)), float) / 32768.0)
        dark = ng.pool(((up < -0.25) & seen).astype(int), N) == 16
        c = np.asarray(c).reshape(5, -1).astype(float)
        A[k, dark] += ng.pool(c[2], N)[dark]
        B[k, dark] += ng.pool(c.sum(0), N)[dark]
        C[k, dark] += 1
        n = c.sum(0)
        spread.append((ng.patchy(n[up > 0.25]), ng.patchy(n[up < -0.25])))
    g = np.asarray(hd["ground"]).reshape(-1)
    kind = np.stack([ng.pool((g == v).astype(int), N) for v in range(4)]).argmax(0)
    return A[1:] / np.maximum(C[1:], 1), B[1:] / np.maximum(C[1:], 1), (C[1:] > 0).all(0), kind, np.array(spread)


def same_places(A, ok, kind, gap):
    """how alike the night maps of plains eaters are, gap days apart, within one kind of ground (1 = the same places, 0 = no relation)"""
    X = np.sqrt(A[:, ok])
    for v in np.unique(kind[ok]):
        m = kind[ok] == v
        X[:, m] -= X[:, m].mean(1, keepdims=True)
    return np.mean([np.corrcoef(X[i], X[i + gap])[0, 1] for i in range(1, 16 - gap)])


def after(A, B, ok):
    """the fullest 1 % of blocks of plains eaters in the nights of days 2 and 3: their share of plains eaters then, on days 5 to 8 and 9 to 16"""
    s = A[1:3].mean(0) * ok
    top = s >= np.quantile(s[ok], 0.99)
    f = lambda q: 100 * A[q][:, top].sum() / max(B[q][:, top].sum(), 1)
    n = lambda q: A[q][:, top].mean()
    return [(f(q), n(q)) for q in (slice(1, 3), slice(4, 8), slice(8, 16))]


for run in sys.argv[1:]:
    A, B, ok, kind, spread = nights(run)
    print(os.path.basename(run))
    print("  1 same places next night %.3f, 4 nights later %.3f" % (same_places(A, ok, kind, 1), same_places(A, ok, kind, 4)))
    print("  2 the patches of days 2-3, plains eaters %% of all there (number per block): days 2-3 %.0f (%.1f), days 5-8 %.0f (%.1f), days 9-16 %.0f (%.1f)" % tuple(x for p in after(A, B, ok) for x in p))
    R = [r for r in csv.DictReader(open(run + ".csv"))][24:]
    keys = ("g0", "g1", "g2", "g3", "gen")
    n = np.array([[float(r["n_" + k]) for k in keys] for r in R])
    v = np.array([[float(r["spd_" + k]) for k in keys] for r in R])
    print("  3 mean speed %.4f  by table group %s" % (np.nansum(n * v) / n.sum(), np.round(np.nanmean(v, 0), 4)))
    print("  4 unevenness of all creatures per square, lit side %.3f, dark side %.3f (0 = scattered at random)" % tuple(spread[24:].mean(0)))
    if os.path.exists(run + "-bodies.csv"):
        T = [r for r in csv.DictReader(open(run + "-bodies.csv")) if int(r["t"]) > int(R[0]["t"])]
        s = {k: sum(float(r[k]) for r in T) for k in ("n", "s1", "s2", "s9", "s17", "s33")}
        print("    days 2-16: alone %.1f %%, in bodies of 9 or more %.1f %%" % (100 * s["s1"] / s["n"], 100 * (s["s9"] + s["s17"] + s["s33"]) / s["n"]))
