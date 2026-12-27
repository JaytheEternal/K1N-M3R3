# body_stats.py -- the measurements of bodies: creatures tied together by bonds (spec BONDS; the exact list is in
# briefs/task-BODY-STATS.txt). Whole numbers only. A body of one is a single creature; "in a body" means two or more.
import csv
import os

import numpy as np

NONE = 0xFFFFFFFF
FIELDS = ("t", "way", "low", "n", "n_body", "s1", "s2", "s3", "s5", "s9", "s17", "s33", "largest", "sum_stay", "sum_valve",
          "sum_stay_body", "sum_valve_body", "gave", "got", "crowd_body", "crowd_single", "mixed", "span",
          "born_body", "born_single", "died_body", "died_single")
FROM = (1, 2, 3, 5, 9, 17, 33)   # the size groups start here


def bodies(bond, alive):
    """(body, size), int64 per slot: the lowest slot of the creature's body (-1 for a dead slot), creatures in it (0)."""
    alive = np.asarray(alive) == 1
    i, k = np.nonzero(bond != NONE)
    j = bond[i, k].astype(np.int64)
    once = i < j
    u, v = i[once], j[once]
    root = np.arange(alive.size, dtype=np.int64)
    while u.size:   # every round each group joins its lowest neighbour group, so the number of groups at least halves
        a, b = root[u], root[v]
        open_ = a != b
        u, v, a, b = u[open_], v[open_], a[open_], b[open_]
        np.minimum.at(root, np.maximum(a, b), np.minimum(a, b))
        while True:
            up = root[root]
            if np.array_equal(up, root):
                break
            root = up
    size = np.bincount(root[alive], minlength=alive.size)[root].astype(np.int64)
    return np.where(alive, root, -1), np.where(alive, size, 0)


def measure(t, bond, alive, way, low, square, stay, valve, before, after, births, deaths):
    """Ten dicts, one per way of life 0..4 and ground (0, then 1)."""
    body, size = bodies(bond, alive)
    at = np.flatnonzero(np.asarray(alive) == 1)
    w, g, s, b = (np.asarray(x)[at].astype(np.int64) for x in (way, low, size, body))
    group, tied = 2 * w + g, s > 1

    def total(value, where=None):
        out = np.zeros(10, np.int64)   # np.add.at stays in whole numbers; bincount with weights would not
        if where is None:
            np.add.at(out, group, value)
        else:
            np.add.at(out, group[where], value[where])
        return out

    def differs(x):   # does the creature's body hold more than one value of x?
        lo, hi = np.full(size.size, 99, np.int64), np.full(size.size, -1, np.int64)
        np.minimum.at(lo, b, x)
        np.maximum.at(hi, b, x)
        return (lo != hi)[b]

    def count(where):
        return np.bincount(group[where], minlength=10)

    def by(table, mark):   # events (way, ground, in a body) with that mark
        return np.bincount((2 * table[:, 0] + table[:, 1])[table[:, 2] == mark], minlength=10)

    sq = np.asarray(square)[at].astype(np.int64)
    crowd = (np.bincount(sq)[sq] - 1).astype(np.int64) if at.size else sq
    st, va, e0, e1 = (np.asarray(x)[at].astype(np.int64) for x in (stay, valve, before, after))
    largest = np.zeros(10, np.int64)
    np.maximum.at(largest, group, s)
    kid = np.asarray(births)[:, 0].astype(np.int64)
    born = np.stack([np.asarray(way)[kid].astype(np.int64), np.asarray(low)[kid].astype(np.int64), (size[kid] > 1).astype(np.int64)], 1)
    kind = np.searchsorted(FROM, s, side="right") - 1
    cols = dict(n=np.bincount(group, minlength=10), n_body=count(tied), largest=largest, sum_stay=total(st), sum_valve=total(va),
                sum_stay_body=total(st, tied), sum_valve_body=total(va, tied), gave=total(np.maximum(e0 - e1, 0)), got=total(np.maximum(e1 - e0, 0)),
                crowd_body=total(crowd, tied), crowd_single=total(crowd, ~tied), mixed=count(tied & differs(w)), span=count(tied & differs(g)),
                born_body=by(born, 1), born_single=by(born, 0), died_body=by(np.asarray(deaths), 1), died_single=by(np.asarray(deaths), 0))
    cols.update(("s%d" % f, count(kind == q)) for q, f in enumerate(FROM))
    cols.update(t=np.full(10, int(t), np.int64), way=np.arange(10) // 2, low=np.arange(10) % 2)
    return [dict((f, int(cols[f][q])) for f in FIELDS) for q in range(10)]


def append(path, rows):
    """Add rows to a CSV file; the header first when the file is new or empty."""
    new = not os.path.exists(path) or os.path.getsize(path) == 0
    with open(path, "a", newline="") as fh:
        wr = csv.DictWriter(fh, FIELDS)
        if new:
            wr.writeheader()
        wr.writerows(rows)


def read(path):
    """dict name -> int64 array."""
    with open(path, newline="") as fh:
        rows = list(csv.DictReader(fh))
    return dict((f, np.array([int(r[f]) for r in rows], np.int64)) for f in FIELDS)
