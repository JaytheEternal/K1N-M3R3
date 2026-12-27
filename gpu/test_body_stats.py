# test_body_stats.py -- body_stats.py against a slow, simple count (written from the rules in task-BODY-STATS). Prints BODY STATS OK.
import os
import sys
import tempfile
import time

import numpy as np

import body_stats as bs

NONE = 0xFFFFFFFF
BAD = []
NAMES = ("t way low n n_body s1 s2 s3 s5 s9 s17 s33 largest sum_stay sum_valve sum_stay_body sum_valve_body gave got crowd_body "
         "crowd_single mixed span born_body born_single died_body died_single").split()


def check(ok, name):
    print("OK  " if ok else "FAIL", name, flush=True)
    if not ok:
        BAD.append(name)


def table(cap, pairs):
    b = np.full((cap, 6), NONE, np.uint32)
    for i, j in pairs:
        for x, y in ((i, j), (j, i)):
            b[x, np.flatnonzero(b[x] == NONE)[0]] = y
    return b


def world(seed, cap=600, squares=60):
    """Random trees among the living; junk in every entry of a dead slot."""
    r = np.random.default_rng(seed)
    alive = (r.random(cap) < 0.8).astype(np.uint32)
    liv = r.permutation(np.flatnonzero(alive))
    deg, pairs = np.zeros(cap, int), []
    for k in range(1, liv.size):
        j = liv[max(0, k - 1 - int(r.integers(0, 4)))]
        if r.random() < 0.75 and deg[j] < 6 and deg[liv[k]] < 6:
            pairs.append((liv[k], j))
            deg[liv[k]] += 1
            deg[j] += 1
    kid = liv[:25]
    return dict(t=int(seed), bond=table(cap, pairs), alive=alive, way=r.integers(0, 5, cap).astype(np.uint8), low=r.integers(0, 2, cap).astype(np.uint8),
                square=r.integers(0, squares, cap), stay=r.integers(0, 65537, cap).astype(np.uint32), valve=r.integers(0, 65537, cap).astype(np.uint32),
                before=r.integers(0, 2 ** 32, cap).astype(np.uint32), after=r.integers(0, 2 ** 32, cap).astype(np.uint32),
                births=np.stack([kid, liv[30:55]], 1).astype(np.int64), deaths=np.stack([r.integers(0, 5, 40), r.integers(0, 2, 40), r.integers(0, 2, 40)], 1).astype(np.int64))


def slow(w):
    bond, alive = w["bond"], w["alive"]
    cap = alive.size
    body, size, group = [-1] * cap, [0] * cap, {}
    for i in range(cap):
        if alive[i] == 1 and body[i] < 0:
            seen, todo = {i}, [i]
            while todo:
                for j in bond[todo.pop()].tolist():
                    if j != NONE and j not in seen:
                        seen.add(j)
                        todo.append(j)
            group[i] = seen
            for j in seen:
                body[j], size[j] = i, len(seen)
    rows = []
    for way in range(5):
        for low in (0, 1):
            d = dict.fromkeys(NAMES, 0)
            d.update(t=w["t"], way=way, low=low)
            for i in range(cap):
                if alive[i] != 1 or w["way"][i] != way or w["low"][i] != low:
                    continue
                s, inb = size[i], size[i] > 1
                d["n"] += 1
                d["n_body"] += inb
                d["s1" if s == 1 else "s2" if s == 2 else "s3" if s < 5 else "s5" if s < 9 else "s9" if s < 17 else "s17" if s < 33 else "s33"] += 1
                d["largest"] = max(d["largest"], s)
                for g in ("stay", "valve"):
                    d["sum_" + g] += int(w[g][i])
                    d["sum_%s_body" % g] += int(w[g][i]) * inb
                e = int(w["after"][i]) - int(w["before"][i])
                d["got" if e > 0 else "gave"] += abs(e)
                d["crowd_body" if inb else "crowd_single"] += sum(1 for j in range(cap) if alive[j] == 1 and j != i and w["square"][j] == w["square"][i])
                m = group[body[i]]
                d["mixed"] += inb and len(set(int(w["way"][j]) for j in m)) > 1
                d["span"] += inb and len(set(int(w["low"][j]) for j in m)) > 1
            for c, _ in w["births"].tolist():
                if w["way"][c] == way and w["low"][c] == low:
                    d["born_body" if size[c] > 1 else "born_single"] += 1
            for a, b, inb in w["deaths"].tolist():
                if (a, b) == (way, low):
                    d["died_body" if inb else "died_single"] += 1
            rows.append(dict((k, int(v)) for k, v in d.items()))
    return body, size, rows


check(tuple(bs.FIELDS) == tuple(NAMES), "the field names and their order")
for seed in range(1, 7):
    w = world(seed)
    keep = dict((k, np.copy(v)) for k, v in w.items())
    body, size, rows = slow(w)
    b, s = bs.bodies(w["bond"], w["alive"])
    check(b.dtype == s.dtype == np.int64 and b.tolist() == body and s.tolist() == size, "bodies, world %d (largest %d)" % (seed, max(size)))
    got = bs.measure(**w)
    wrong = [k for k in NAMES if [d.get(k) for d in got] != [d[k] for d in rows]]
    check(len(got) == 10 and not wrong and all(list(d) == list(NAMES) and all(type(v) is int for v in d.values()) for d in got), "measure, world %d %s" % (seed, wrong))
    check(all(np.array_equal(keep[k], w[k]) for k in w), "inputs left alone, world %d" % seed)
w = world(9)
w["alive"][:] = 0
w["births"], w["deaths"] = np.zeros((0, 2), np.int64), np.zeros((0, 3), np.int64)
w["bond"][:] = NONE
check(all(d["n"] == d["largest"] == d["gave"] == 0 for d in bs.measure(**w)), "an empty world")

r = np.random.default_rng(1)
order = r.permutation(1000000)
bond = np.full((order.size, 6), NONE, np.uint32)
line, rest = order[:100000], order[100000:]
bond[line[1:], 0] = line[:-1]
bond[line[:-1], 1] = line[1:]
bond[rest[0::3], 2] = rest[1::3]
bond[rest[1::3], 4] = rest[0::3]
one = np.ones(order.size, np.uint32)
big = dict(t=1, bond=bond, alive=one, way=(order % 5).astype(np.uint8), low=(order % 2).astype(np.uint8), square=order // 3, stay=one, valve=one,
           before=one, after=one, births=np.zeros((0, 2), np.int64), deaths=np.zeros((0, 3), np.int64))
t0 = time.time()
b, s = bs.bodies(bond, one)
check(bool((b[line] == line.min()).all() and (s[line] == 100000).all()) and int((s == 2).sum()) == 600000, "a line of 100,000 and 300,000 pairs")
rows = bs.measure(**big)
took = time.time() - t0
check(sum(d["n_body"] for d in rows) == 700000 and sum(d["s33"] for d in rows) == 100000 and took < 12, "a million creatures in %.1f s" % took)

path = os.path.join(tempfile.mkdtemp(), "x-bodies.csv")
a, b = bs.measure(**world(3)), bs.measure(**world(4))
bs.append(path, a)
bs.append(path, b)
back = bs.read(path)
check(list(back) == NAMES and all(back[k].dtype == np.int64 and back[k].tolist() == [d[k] for d in a + b] for k in NAMES), "written twice, read back")
print("BODY STATS OK" if not BAD else "BODY STATS FAILED %d" % len(BAD))
sys.exit(1 if BAD else 0)
