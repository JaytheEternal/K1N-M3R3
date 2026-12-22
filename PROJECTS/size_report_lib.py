# size_report_lib.py -- loading, read day and shift rules shared by size_report.py and size_why.py
import csv
import os

import numpy as np

R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "runs")
G = ("g0", "g1", "g2", "g3")
Z = list(range(4, 33, 4))
MAIN = (1, 7, 8, 9)
_c = {}


def load(d, cell):
    k = (d, cell)
    if k not in _c:
        try:
            if not os.path.exists(os.path.join(R, d, cell + ".json")):   # not finished
                raise OSError
            out = []
            for f in (cell + ".csv", cell + "-size.csv"):
                with open(os.path.join(R, d, f)) as fh:
                    r = list(csv.DictReader(fh))
                out.append(dict((c, np.array([float(x[c]) for x in r])) for c in r[0]))
            t = out[0]["t"][0]
            for o in out:
                o["day"] = (o["t"] - t) / 4300.0
            _c[k] = out
        except OSError:
            _c[k] = None
    return _c[k]


def at(o, day):
    return int(np.argmin(np.abs(o["day"] - day)))


def read_day(runs, g):
    """Last whole day all runs hold >= 1,000 of g; None = below that on day 4 (no test)."""
    ok = [all(o[1]["n_" + g][at(o[1], d)] >= 1000 for o in runs) for d in range(1, 17)]
    return max(d for d in range(1, 17) if ok[d - 1]) if ok[3] else None


def h(o, g, d):
    return o[1]["h_" + g][at(o[1], d)]


def shift(da, a, db, b, g):
    x, y = load(da, a), load(db, b)
    if x is None or y is None:
        return None
    d = read_day((x, y), g)
    return (d, None) if d is None else (d, h(x, g, d) - h(y, g, d))


def say(v):
    return "missing" if v is None else "no test" if v[1] is None else "%+.2f (d%d)" % (v[1], v[0])


def table(title, f, seeds=MAIN, bar=0.2, guilds=G + ("gen",)):
    print("\n## " + title)
    for g in guilds:
        v = [f(s, g) for s in seeds]
        x = [q[1] for q in v if q is not None and q[1] is not None]
        full = len(x) == len(MAIN) and len(seeds) == len(MAIN)
        lab = ("DIRECTION " + ("up" if x[0] > 0 else "down")) if full and min(np.sign(x)) == max(np.sign(x)) and min(
            np.abs(x)) >= bar else "-"
        print("%-4s" % g, " ".join("%16s" % say(q) for q in v), " ", lab)


def neutral(k):
    """Share above 16 when size does nothing: Poisson(k) births on the line of descent, 1/256 up and down each."""
    p = np.zeros(8)
    p[3] = 1
    q = 255 / 65536.0
    M = np.eye(8)
    for i in range(8):
        for j in (i - 1, i + 1):
            if 0 <= j < 8:
                M[i, j] += q
                M[i, i] -= q
    n, w, out = 0, np.exp(-k), 0.0
    while n < k + 10 * np.sqrt(k + 1) + 10:
        out += w * p[4:].sum()
        p = p @ M
        n += 1
        w *= k / n
    return out


D = "size-s%d"
H = "size-h4096-s%d"
