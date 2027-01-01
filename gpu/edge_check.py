#!/usr/bin/env python3
"""Do creatures pile up along the edges of the cube the globe is built from? Reads a save, changes nothing, never touches the
graphics card.

Why: until 1/1/2027 nobody saw that brains push in the directions of the face they stand on, and that those directions turn at
six of the twelve edges (PROJECTS/lines/lines.md). This check looks for such crowds by itself.

How: creatures per area in the 2 squares on each side of an edge, divided by the strip 6 to 9 squares in on the same side. Only
places where the whole strip has one kind of ground and one kind of light count, and none within 10 squares of a corner. The edges are taken in three groups: the two
faces' directions agree, differ by a quarter turn, or by a half turn. Creatures clump anyway, so the same sum is done around lines
drawn through the inside of the faces, where nothing should happen. A group is flagged when it is at least LIMIT times as full as
the ground next to it AND fuller than 99 of 100 random sets of as many inside lines.

  python -B gpu/edge_check.py SAVE [SAVE ...]     several saves of one world: each is judged alone
Exit code 1 when any save is flagged. "too few" = not enough creatures or matched ground to tell; that is not a pass. Worlds under 64 squares a side are mostly too small for it."""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import globe_cpu as gc
import globe_geom as gg
import terrain

LIMIT = 1.2           # a group this much fuller than the ground beside it, or more (see "How LIMIT was set" in PROJECTS/lines/lines.md)
DRAWS = 4000
MIN_FAR = 200         # creatures (per area) beside a group, and
MIN_PLACES = 24       # matched places along it, before anything is said
DEEP = 10             # squares in from the edge that have to match
GROUPS = {1: "no turn", 0: "quarter turn", -1: "half turn"}


def _sums(count, ground):
    """near and far counts and matched places for strips given as arrays (..., DEEP, N): k-th row = k squares in."""
    ok = (ground == ground[..., :1, :]).all(-2)
    ok[..., :DEEP] = ok[..., -DEEP:] = False   # a crowd at one edge spills round the corner into the ends of the next
    near = (count[..., 0, :] + count[..., 1, :]) / 2
    far = count[..., 6:10, :].mean(-2)
    return np.stack([(near * ok).sum(-1), (far * ok).sum(-1), ok.sum(-1)], -1)


def measure(count, ground, EM, seed=0):
    """count = creatures per area, ground = whole numbers (kind of ground and light), both (6, N, N).
    -> {group: dict(ratio, near, far, places, usual99, verdict)}"""
    N = count.shape[1]
    groups = {k: np.zeros(3) for k in GROUPS}
    sizes = {k: 0 for k in GROUPS}
    for f in range(6):
        for s in range(4):
            def strip(a):
                return [a[f, ::-1, :], a[f], a[f, :, ::-1].T, a[f].T][s][:DEEP]
            k = int(EM[f, s, 3])
            groups[k] += _sums(strip(count), strip(ground))
            sizes[k] += 1                      # sides, two to an edge
    lines = []                                 # inside lines: both sides, as at an edge, clear of the edges themselves
    for f in range(6):
        for c, g in ((count[f], ground[f]), (count[f].T, ground[f].T)):
            for m in range(2 * DEEP, N - 2 * DEEP + 1, 2):
                lines.append(_sums(c[m:m + DEEP], g[m:m + DEEP]) + _sums(c[m - DEEP:m][::-1], g[m - DEEP:m][::-1]))
    lines = np.array(lines).reshape(-1, 3)
    lines = lines[lines[:, 2] > 0]
    rng = np.random.default_rng(seed)
    out = {}
    for k, name in GROUPS.items():
        near, far, places = groups[k]
        r = dict(near=near, far=far, places=int(places), ratio=near / far if far > 0 else float("nan"), usual99=float("nan"))
        if far < MIN_FAR or places < MIN_PLACES or len(lines) < 20:
            r["verdict"] = "too few"
        else:
            pick = lines[rng.integers(0, len(lines), (DRAWS, sizes[k] // 2))].sum(1)
            pick = pick[pick[:, 1] > 0]
            if len(pick) < DRAWS / 2:          # hardly anybody lives inside the faces: nothing to compare with
                r["verdict"] = "too few"
            else:
                r["usual99"] = float(np.quantile(pick[:, 0] / pick[:, 1], 0.99))
                r["verdict"] = "PILED UP" if r["ratio"] >= LIMIT and r["ratio"] > r["usual99"] else "ok"
        out[name] = r
    return out


def read(path):
    """-> (step, N, creatures alive, count per area, ground, edge map) of a save. Brains and genes are not read."""
    with np.load(path, allow_pickle=False) as z:
        p = gc.GlobeParams(**json.loads(str(z["settings"])))
        t, P = int(z["t"]), z["parts"]
        kind = terrain.unpack(z["tmap"])[2] if "tmap" in z.files else np.zeros(6 * p.N * p.N, np.int64)
    N = p.N
    at = np.flatnonzero(P[gc.ROW_ALIVE] == 1)
    sq = (P[gc.ROW_FACE][at].astype(np.int64) * N + (P[gc.ROW_PU][at] >> 16)) * N + (P[gc.ROW_PV][at] >> 16)
    g = gg.build_geom(N)
    light = (g["centre"] @ (np.array(gc.sun_vector(p, t), float) / 32768)) > 0
    count = np.bincount(sq, minlength=6 * N * N) / (g["area"] / g["area"].mean())
    ground = np.asarray(kind, np.int64) * 2 + light
    return t, N, at.size, count.reshape(6, N, N), ground.reshape(6, N, N), g["EM"]


def check(path):
    t, N, alive, count, ground, EM = read(path)
    return dict(step=t, N=N, alive=alive, groups=measure(count, ground, EM))


def words(r):
    bad = [k for k, g in r["groups"].items() if g["verdict"] == "PILED UP"]
    few = [k for k, g in r["groups"].items() if g["verdict"] == "too few"]
    head = "PILED UP at edges with " + " and ".join(bad) if bad else "ok" if not few else "too few everywhere" if len(few) == len(GROUPS) else "ok where it can tell; too few at " + ", ".join(few)
    return "cube edges, step %d: %s | " % (r["step"], head) + "  ".join(
        "%s %.2f (usual up to %.2f)" % (k, g["ratio"], g["usual99"]) for k, g in r["groups"].items())


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    flagged = False
    for path in sys.argv[1:]:
        r = check(path)
        flagged |= any(g["verdict"] == "PILED UP" for g in r["groups"].values())
        print(os.path.basename(path), "|", words(r), flush=True)
    sys.exit(1 if flagged else 0)
