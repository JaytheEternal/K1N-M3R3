# test_bond_run.py -- the bond watcher and bodies in the films (spec BONDS). Prints BOND RUN OK only if every part passes.
import os
import sys
import tempfile
import kin_tmp; kin_tmp.use()

import numpy as np

import bond_run
import closeup
import film
import globe_cpu as gc

NONE, U = 0xFFFFFFFF, np.uint32
BAD = []


def need(ok, name):
    print("OK  " if ok else "FAIL", name, flush=True)
    if not ok:
        BAD.append(name)


# 1. every kind of broken table is named
import body_stats
alive = np.array([1, 1, 1, 1, 0, 1], bool)
good = np.full((6, 6), NONE, U)
good[0, 0], good[1, 0], good[1, 1], good[2, 0] = 1, 0, 2, 1


def said(b, al=alive):
    inside = np.where((b != NONE) & (b >= al.size), NONE, b).astype(U)   # bodies() cannot read past the last slot
    return bond_run.check(b, al, body_stats.bodies(inside, al.astype(U))[0])


def broken(*sets):
    b = good.copy()
    for i, k, v in sets:
        b[i, k] = v
    return b


need(said(good) == [], "1 a good table has nothing wrong")
need("one partner only" in " ".join(said(broken((2, 0, NONE)))), "1 one-sided")
need("dead" in " ".join(said(broken((3, 0, 4), (4, 0, 3)))), "1 to a dead slot")
need("dead" in " ".join(said(good, np.array([1, 1, 0, 1, 0, 1], bool))), "1 from a dead slot")
need("itself" in " ".join(said(broken((5, 0, 5)))), "1 tied to itself")
need("twice" in " ".join(said(broken((0, 1, 1), (1, 2, 0)))), "1 twice in a row")
need("past" in " ".join(said(broken((5, 0, 99)))), "1 past the last slot")
need("bodies" in " ".join(said(broken((0, 1, 2), (2, 1, 0)))), "1 a ring")
need(bond_run.pairs(good).tolist() == [[0, 1], [1, 2]], "1 pairs, each bond once")

# 2. close-up: three creatures, two bonds, one of them leading out of the window
with tempfile.TemporaryDirectory() as d:
    P = np.zeros((gc.ROW_ALIVE + 1 if gc.ROW_ALIVE > 20 else 40, 6), U)
    P[gc.ROW_ALIVE] = alive
    for i, (a, b) in enumerate(((2, 3), (10, 3), (30, 3), (5, 20), (6, 6), (12, 12))):
        P[gc.ROW_PU, i], P[gc.ROW_PV, i] = a * 65536, b * 65536
    f = os.path.join(d, "c.bin")
    r = closeup.CloseRecorder(f, 32, (0, 0, 0), ["a"], [(200, 0, 0)], 0, 100, bonds=True)
    r.add(5, P, np.zeros(6, int), bond=good)
    r.add(6, P, np.zeros(6, int), bond=np.full((6, 6), NONE, U))
    r.close()
    one, two = list(closeup.looks(f))
    need(one[1].tolist() == [0, 1, 3, 5] and one[5].tolist() == [[0, 1]] and two[5].size == 0, "2 the bonds inside the window are stored")
    hd = closeup.head(f)
    a = np.asarray(closeup.picture(*one[:5], hd, bonds=one[5])).astype(int)
    b = np.asarray(closeup.picture(*two[:5], hd, bonds=two[5])).astype(int)
    v, u = np.nonzero((a != b)[40:].any(2))   # below the caption, which names the step
    print("    line from column", u.min(), "to", u.max(), "rows", v.min(), "to", v.max())
    need(u.min() >= 2 * 30 and u.max() <= 10 * 30 and abs(v - 90).max() <= 2 and (u == 180).any(), "2 a line from partner to partner, nothing else")
    need(np.array_equal(a[130, 60], [200, 0, 0]), "2 the creature is drawn over its bond")
    n = closeup.movie(f, os.path.join(d, "c.mp4"))
    need(n == 2, "2 the movie has both looks")
    r = closeup.CloseRecorder(f, 32, (0, 0, 0), ["a"], [(200, 0, 0)], 0, 100)
    r.add(5, P, np.zeros(6, int))
    r.close()
    need("bonds" not in closeup.head(f) and len(next(closeup.looks(f))) == 5, "2 without bonds the file is as before")

# 3. a short run through the runner's own step wrapper, on a small world
import bp_detect as bd
import bp_ladder
import make_ref_genes as ref
import terrain

w = ref.world()
w.set_bgenes(5)
w.set_bonds()
for _ in range(3):   # bonds before the watcher starts
    w.step()
N = int(w.p.N)
terr = dict(kind=(np.arange(6 * N * N) % 2) * terrain.LOW)
with tempfile.TemporaryDirectory() as d:
    ways = lambda A: np.argmax(A, axis=0)
    wt = bond_run.Watch(w, terr, d, "x", ways, True, None, None, int(w.t))
    wt.look(int(w.t), w.get_parts())
    start_n = int((w.get_parts()[gc.ROW_ALIVE] == 1).sum())
    total = dict(births=0, deaths=0)
    for c in range(1, 41):
        wt.before(c, last=c % 10 == 0)
        if c == 30:   # nobody starves in so short a run: take the energy of some, partners too
            P = w.get_parts()
            i = np.flatnonzero(P[gc.ROW_ALIVE] == 1)[::25]
            P[gc.ROW_E, i] = 0
            b = w.bonds()[i]
            P[gc.ROW_E, b[b != NONE].astype(np.int64)] = 0
            w.set_parts(P)
        r = w.step()
        wt.after(r)
        if c % 10 == 0:
            total["births"] += r["births"]
            total["deaths"] += r["deaths"]
            wt.look(int(w.t), w.get_parts())
            need(r["error"] == 0, "3 energy book at row %d" % (c // 10))
    real = w.bonds
    bad = real().copy()
    bad[5, 0] = bad.shape[0]
    w.bonds = lambda: bad
    try:
        wt.look(int(w.t), w.get_parts())
        text = ""
    except RuntimeError as e:
        text = str(e)
    w.bonds = real
    need("past the last slot" in text, "3 a broken table on the card stops the run with a clear message")
    wt.close()
    t = body_stats.read(os.path.join(d, "x-bodies.csv"))
    last = t["t"] == t["t"].max()
    b = w.bonds()
    need(t["t"].size == 50 and t["n"][last].sum() == (w.get_parts()[gc.ROW_ALIVE] == 1).sum(), "3 five rows of ten groups, everybody counted")
    need(t["n_body"][last].sum() == (b != NONE).any(1).sum() > 1000, "3 creatures in bodies = creatures with a bond")
    row = lambda k: t[k].reshape(-1, 10).sum(1)
    calm = row("died_body") + row("died_single") == 0   # who gave and then died in the same step is not in the row
    need(calm[1:].sum() >= 2 and (row("gave") == row("got"))[calm].all() and row("gave")[1:].min() > 0, "3 energy given = energy taken when nobody died")
    need((t["born_body"] + t["born_single"]).sum() == total["births"] > 0, "3 every birth of the row steps counted")
    need((t["died_body"] + t["died_single"]).sum() == total["deaths"] > 20 and t["died_body"].sum() > 0, "3 every death of the row steps counted")
    look = [c for _, c in film.looks(os.path.join(d, "x-bodies-film.bin"))]
    need(len(look) == 5 and [int(k.sum()) for k in look[-1]] == [int((s if type(s) is int else s)) for s in (
        t["s1"][last].sum(), t["s2"][last].sum(), (t["s3"] + t["s5"])[last].sum(), (t["s9"] + t["s17"] + t["s33"])[last].sum())],
        "3 the body film shows the same sizes")
    wt.make()
    need(os.path.getsize(os.path.join(d, "x-bodies-film.mp4")) > 0 and os.path.exists(os.path.join(d, "x-bodies-strip.png")), "3 film and strip are made")
    wt.book += 1
    try:
        wt.look(int(w.t), w.get_parts())
        need(False, "3 a wrong bond book stops the run")
    except RuntimeError as e:
        need("in the book" in str(e), "3 a wrong bond book stops the run")
# 4. shut valves: bodies form, no energy flows
w2 = ref.world()
w2.set_bgenes(5)
w2.set_bonds(shut=True)
with tempfile.TemporaryDirectory() as d:
    wt = bond_run.Watch(w2, terr, d, "s", lambda A: np.argmax(A, axis=0), False, None, None, int(w2.t))
    for c in range(1, 11):
        wt.before(c, last=c == 10)
        wt.after(w2.step())
    wt.look(int(w2.t), w2.get_parts())
    wt.close()
    t = body_stats.read(os.path.join(d, "s-bodies.csv"))
    need(t["n_body"].sum() > 0 and t["gave"].sum() == 0 and t["got"].sum() == 0, "4 shut valves: bodies, but no flow")

print("BOND RUN OK" if not BAD else "BOND RUN FAILED %d" % len(BAD))
sys.exit(1 if BAD else 0)
