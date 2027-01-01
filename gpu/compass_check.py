# compass_check.py -- did the compass do harm? (spec GLOBE-DIRECTIONS, part E)
# Processor only, only reads saves:
#   python -B compass_check.py OFF.kin ON.kin
# prints one table, a row per measure, a column per save. "In light" is the square's
# middle facing the sun: centre . sun > 0, as PROJECTS/lines/west.py works it out.
# Lowlands count as lit by day, though no light reaches them. Deaths in the dark are not in a save: count them during a run.
import json
import sys

import numpy as np

import globe_cpu as gc
import globe_geom as gg


def ways(a):
    """The way of life from the four diet rows, as bp_terrain.ways classes them:
    0 waste, 1 and 2 the sun foods, 3 own waste, 4 everything. Sun eaters are
    way != 0, as west.py has it."""
    a = np.asarray(a, dtype=np.int64)
    total = a.sum(axis=0)
    out = np.full(a.shape[1], 4, dtype=np.int64)
    order = np.argsort(-a, axis=0, kind="stable")
    idx = np.arange(a.shape[1])
    top1, top2 = order[0], order[1]
    pair_sum = a[top1, idx] + a[top2, idx]
    is_pair = (((top1 == 0) & (top2 == 1)) | ((top1 == 1) & (top2 == 0))
               | ((top1 == 2) & (top2 == 3)) | ((top1 == 3) & (top2 == 2)))
    out[is_pair & (100 * pair_sum >= 80 * total)] = 3
    out[100 * a[2] >= 75 * total] = 2
    out[100 * a[0] >= 75 * total] = 1
    out[100 * (a[1] + a[3]) >= 75 * total] = 0
    out[total == 0] = 4
    return out


def edge_crowding(sq, N, area, em):
    """Crowding at the edges by how much the axes turn there: the 2 squares at the
    edge over the squares 10 to 13 in, per area, as ages.py, but with 10 to 13.
    Returns ({0: ratio, 90: ratio, 180: ratio}, [the six unturned edges one by one])."""
    if N < 28:      # the strip 10 to 13 squares in would reach over the middle
        nan = float("nan")
        return {0: nan, 90: nan, 180: nan}, []
    c = (np.bincount(sq, minlength=6 * N * N)
         / (area / area.mean())).reshape(6, N, N)
    res = {0: [0.0, 0.0], 90: [0.0, 0.0], 180: [0.0, 0.0]}
    unturned = []
    for f in range(6):
        for s in range(4):
            st = lambda w: [c[f, N - 1 - w, :], c[f, w, :], c[f, :, N - 1 - w], c[f, :, w]][s]
            edge = (st(0) + st(1)).sum() / 2
            inner = sum(st(w).sum() for w in (10, 11, 12, 13)) / 4
            turn = {1: 0, 0: 90, -1: 180}[int(em[f, s, 3])]
            res[turn][0] += edge
            res[turn][1] += inner
            if turn == 0:
                unturned.append(edge / inner if inner else float("nan"))
    return ({turn: (a / b if b else float("nan")) for turn, (a, b) in res.items()},
            unturned)


def corner_pole_crowding(sq, N, area, centre):
    """Creatures per area within 8 squares of a cube corner, and less than 4, 4 to 8
    and 8 to 16 squares from a pole (1 square = 90/N degrees), each over the average
    of the globe. Returns (corner, pole<4, pole 4-8, pole 8-16)."""
    xs, ys = np.indices((6, N, N)).reshape(3, -1)[1:]
    near = np.minimum(xs, N - 1 - xs) + np.minimum(ys, N - 1 - ys)
    polar = np.degrees(np.arccos(np.clip(np.abs(centre[:, 2]), -1, 1))) / (90.0 / N)
    counts = np.bincount(sq, minlength=6 * N * N).astype(float)

    def mean(mask):
        if not mask.any() or counts.sum() == 0:
            return float("nan")
        return counts[mask].sum() / area[mask].sum() / (counts.sum() / area.sum())

    return (mean(near < 8), mean(polar < 4),
            mean((polar >= 4) & (polar < 8)), mean((polar >= 8) & (polar < 16)))


def light_shares(sq, way, centre, sun):
    """The share of sun eaters standing in light, and of all ground in light at that
    moment. In light: the square's middle faces the sun, centre . sun > 0.
    Returns (sun eaters in light, ground in light); ground is by square, unweighted."""
    lit = centre @ np.asarray(sun, float) > 0
    sun_eaters = way != 0
    share = float(lit[sq[sun_eaters]].mean()) if sun_eaters.any() else float("nan")
    return share, float(lit.mean())


def kin_distance(directions, fam, N, seed=0, most=20000):
    """Close kin: the middle distance in squares (1 square = 90/N degrees) from a
    creature to the nearest one of its family, for at most `most` creatures drawn
    with a fixed seed, families of two or more. directions: (n, 3) unit vectors."""
    directions = np.asarray(directions, float)
    fam = np.asarray(fam)
    if directions.shape[0] == 0:
        return float("nan")
    _, fam = np.unique(fam, return_inverse=True)
    sizes = np.bincount(fam)
    keep = sizes[fam] >= 2
    at = np.flatnonzero(keep)
    if at.size == 0:
        return float("nan")
    rng = np.random.default_rng(seed)
    if at.size > most:
        at = np.sort(rng.choice(at, most, replace=False))
    order = np.argsort(fam, kind="stable")
    sorted_fam = fam[order]
    starts = np.searchsorted(sorted_fam, np.arange(sizes.size), "left")
    dists = []
    for i in at:
        members = order[starts[fam[i]]:starts[fam[i]] + sizes[fam[i]]]
        members = members[members != i]
        cos = np.clip(directions[members] @ directions[i], -1, 1)
        dists.append(np.degrees(np.arccos(cos.max())) / (90.0 / N))
    return float(np.median(dists))


def read_save(path):
    with np.load(path, allow_pickle=False) as z:
        p = gc.GlobeParams(**json.loads(str(z["settings"])))
        t, parts = int(z["t"]), z["parts"]
        fam = z["fam"] if "fam" in z.files else None
    at = np.flatnonzero(parts[gc.ROW_ALIVE] == 1)
    P = parts[:, at]
    if fam is not None and fam.size != at.size:
        fam = fam[at]
    return p, t, P, fam


def measures(path):
    p, t, P, fam = read_save(path)
    N = p.N
    geom = gg.build_geom(N)
    face = P[gc.ROW_FACE].astype(np.int64)
    sq = (face * N + (P[gc.ROW_PU].astype(np.int64) >> 16)) * N \
        + (P[gc.ROW_PV].astype(np.int64) >> 16)
    edges, unturned = edge_crowding(sq, N, geom["area"], geom["EM"])
    corner, pole4, pole48, pole816 = corner_pole_crowding(
        sq, N, geom["area"], geom["centre"])
    way = ways(P[gc.ROW_A:gc.ROW_A + 4])
    sun = np.array(gc.sun_vector(p, t), float)
    sun_share, ground_share = light_shares(sq, way, geom["centre"], sun)
    kin = kin_distance(geom["centre"][sq], fam, N) if fam is not None else float("nan")
    return [
        ("crowding at edges that turn 0 degrees", edges[0]),
        ("crowding at edges that turn 90 degrees", edges[90]),
        ("crowding at edges that turn 180 degrees", edges[180]),
        ("lowest of the six unturned edges", min(unturned) if unturned else float("nan")),
        ("highest of the six unturned edges", max(unturned) if unturned else float("nan")),
        ("creatures per area within 8 squares of a corner", corner),
        ("creatures per area less than 4 squares from a pole", pole4),
        ("creatures per area 4 to 8 squares from a pole", pole48),
        ("creatures per area 8 to 16 squares from a pole", pole816),
        ("share of sun eaters standing in light", sun_share),
        ("share of all ground in light", ground_share),
        ("middle distance to nearest kin, squares", kin),
    ]


def main(argv):
    if len(argv) != 3:
        print("usage: python -B compass_check.py OFF.kin ON.kin")
        return 2
    off, on = measures(argv[1]), measures(argv[2])
    print("%-52s %14s %14s" % ("measure", "off", "on"))
    for (name, a), (_, b) in zip(off, on):
        print("%-52s %14.3f %14.3f" % (name, a, b))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
