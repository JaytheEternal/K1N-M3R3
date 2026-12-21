"""Brain gate shared pieces (runs/brain_gate/GATE.md): felt-slope sample + CPU twin-test responses.

Twin test (GATE.md "Founder response"): a brain table with originals 0..n-1 and twins n..2n-1 holding the SAME weights.
Inputs mimic b_senses: slot 0 = trunc(r * noise / 127), r in -127..127; slot 3 = const; slots 1/2 = signed slope sense
min(127, |d| >> shift) with |d| drawn from the felt-slope sample (TRUE slopes, so shifts are comparable).
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "gpu")))
import brain               # noqa: E402
import globe_cpu as gc     # noqa: E402
import globe_geom          # noqa: E402

SAVES = os.path.normpath(os.path.join(HERE, "..", "saves"))
FELT_RUNS = ["c_s1_h64_s1", "c_s1_h64_s2", "c_s1_h64_s3"]
FELT_FILE = "baseline_step017200.kin"   # day 4 of Phase C S1-H64 (the gate reads day 4)


def felt_slopes():
    """|du| and |dv| of every living creature in the 3 day-4 saves, int64 1-D."""
    out, geoms = [], {}
    for run in FELT_RUNS:
        with np.load(os.path.join(SAVES, run, FELT_FILE), allow_pickle=False) as z:
            st = json.loads(str(z["settings"]))
            parts, field = z["parts"], z["field"]
        p = gc.GlobeParams(**st)
        assert p.N == 128 and p.sun_total == 6000.0, run
        g = geoms.setdefault(p.N, globe_geom.build_geom(p.N))
        nbr = np.asarray(g["nbr"], np.int64)
        alive = parts[gc.ROW_ALIVE] == 1
        sq = (parts[gc.ROW_FACE].astype(np.int64) * p.N * p.N + (parts[gc.ROW_PU].astype(np.int64) >> 16) * p.N
              + (parts[gc.ROW_PV].astype(np.int64) >> 16))[alive]
        f0 = field[0].astype(np.int64)
        out += [np.abs(f0[nbr[sq, 0]] - f0[nbr[sq, 1]]), np.abs(f0[nbr[sq, 2]] - f0[nbr[sq, 3]])]
    return np.concatenate(out)


def sense(d, shift):
    return np.minimum(127, d >> shift)


def twin_table(W, H, seed, rnd):
    """CpuBrains with originals 0..n-1 and twins n..2n-1 = copies of the weight rows W (n, BW)."""
    n = W.shape[0]
    B = brain.CpuBrains(H, 2 * n, seed, gain100=0, rnd=rnd)
    B.W[:n] = W
    B.W[n:] = W
    B.HS[:] = 0
    return B


def founder_weights(n, seed, H=64):
    B = brain.CpuBrains(H, n, seed, gain100=0)
    B.randomize(np.arange(n), key=gc.BRAIN_KEY)
    return B.W.copy()


def responses(B, n, dsamp, noise, const, shift, rng, warm=16, trials=24):
    """Per-brain response r (output units, mean over trials, half on u and half on v) and loudness
    (mean |push output| over the warm steps, sense on). Returns (r, loud) as float arrays of length n."""
    I = brain.I
    A_, T_ = np.arange(n), np.arange(n, 2 * n)

    def inputs():
        X = np.zeros((n, I), np.int64)
        r = rng.integers(-127, 128, n)
        X[:, 0] = np.trunc(r * noise / 127.0).astype(np.int64)   # WGSL i32 division cuts toward zero
        X[:, 3] = const
        for c in (1, 2):
            X[:, c] = rng.choice([-1, 1], n) * sense(rng.choice(dsamp, n), shift)
        return X

    loud = np.zeros(n)
    for _ in range(warm):
        o = B.think(A_, inputs())
        loud += (np.abs(o[:, 0]) + np.abs(o[:, 1])) / 2.0
    loud /= warm
    diffs = np.zeros((trials, n))
    for k in range(trials):
        axis = 1 + (k % 2)
        B.HS[T_] = B.HS[A_]
        X = inputs()
        s = sense(rng.choice(dsamp, n), shift)
        sg = 1 if (k // 2) % 2 == 0 else -1   # alternate so the original's own life stays unbiased
        Xp, Xm = X.copy(), X.copy()
        Xp[:, axis] = sg * s
        Xm[:, axis] = -sg * s
        oa = B.think(A_, Xp)[:, axis - 1].astype(np.int64)
        ot = B.think(T_, Xm)[:, axis - 1].astype(np.int64)
        diffs[k] = sg * (oa - ot) / 2.0
    return diffs.mean(axis=0), loud


def floor_check(B, n, dsamp, noise, const, shift, rng):
    """Identical input to both twins must give r == 0 exactly (the check that can fail)."""
    A_, T_ = np.arange(n), np.arange(n, 2 * n)
    B.HS[T_] = B.HS[A_]
    X = np.zeros((n, brain.I), np.int64)
    X[:, 0] = rng.integers(-127, 128, n)
    X[:, 1] = sense(rng.choice(dsamp, n), shift)
    return np.array_equal(B.think(A_, X), B.think(T_, X))


class _Remap:
    """Stands in for CpuBrains.W / HS so randomize(slots=ids) writes slot id k to row pos(k) of a small table."""
    def __init__(self, arr, ids):
        self.arr, self.order = arr, np.argsort(ids, kind="stable")
        self.sorted = np.asarray(ids, np.int64)[self.order]

    def __setitem__(self, key, val):
        key = np.asarray(key, np.int64)
        i = np.searchsorted(self.sorted, key)
        assert np.array_equal(self.sorted[i], key), "slot id not in the table"
        self.arr[self.order[i]] = val


def founder_rows(ids, seed, H=64):
    """Founder brain rows for ANY slot ids (in the given order) without a table as big as the largest id.
    Reuses CpuBrains.randomize unchanged: hashes use the slot id, writes go through _Remap."""
    ids = np.asarray(ids, np.int64)
    assert np.unique(ids).size == ids.size
    B = brain.CpuBrains(H, ids.size, seed, gain100=0)
    W, HS = B.W, B.HS
    B.W, B.HS = _Remap(W, ids), _Remap(HS, ids)
    B.randomize(ids, key=gc.BRAIN_KEY)
    B.W, B.HS = W, HS
    return W.copy()
