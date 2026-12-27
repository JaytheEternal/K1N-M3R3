# test_bonds.py -- bonds on the graphics card: hand-worked cases (PROJECTS/bonding/spec-BOND-PHYSICS.md). Written from the rules.
# Prints BONDS OK only if every part passes.
import os
import sys
import tempfile
import kin_tmp; kin_tmp.use()

import numpy as np

import field_cpu as fc
import globe_cpu as gc
import globe_geom
import globe_gpu
import make_ref_genes as ref
import savegame
import tr1_world
import world_cpu as wc

ONE, L, CAP, NONE = 65536, 32 * 65536, 4096, 0xFFFFFFFF
U = np.uint32
EM = globe_geom.build_edge_map()
BAD = []


def check(ok, name):
    print("OK  " if ok else "FAIL", name, flush=True)
    if not ok:
        BAD.append(name)


def table(pairs, cap=CAP):
    b = np.full((cap, 6), NONE, U)
    for i, j in pairs:
        for x, y in ((i, j), (j, i)):
            b[x, int(np.flatnonzero(b[x] == NONE)[0])] = y
    return b


def scene(rows, pairs, stay=0, valve=0, shut=False, ms16=0):
    """A still, dark world without food, noise or costs. rows = (face, a, b, va, vb, energy); one creature each, from slot 0."""
    p = gc.GlobeParams(N=32, n0=16, capacity=CAP, absorb_r=0.0, write_frac=0.0, c_basal=0.0, c_move=0.0, taxis_gain=0.0,
                       noise=0.0, split_at=1000.0, split_sigma=0.0, mut_sigma=0.0)
    w = globe_gpu.GpuGlobe(p)
    P = np.zeros_like(w.get_parts())
    for i, (f, a, b, va, vb, e) in enumerate(rows):
        for row, x in ((gc.ROW_FACE, f), (gc.ROW_PU, a), (gc.ROW_PV, b), (gc.ROW_VU, va), (gc.ROW_VV, vb), (gc.ROW_E, e)):
            P[row, i] = int(x) & NONE
        P[gc.ROW_ALIVE, i] = 1
    w.set_parts(P)
    G = np.zeros((CAP, 10), U)
    G[:, 0], G[:, 1] = stay, valve
    w.set_bgenes(3, G, ms16=ms16)
    w.set_bonds(shut=shut, table=table(pairs))
    return w


def speeds(w, i):
    P = w.get_parts()
    return [int(np.int32(P[r, i])) for r in (gc.ROW_VU, gc.ROW_VV)]


E = 10 ** 6
Y = 10 * ONE

# 1. the pull
w = scene([(0, Y, Y, 0, 0, E), (0, Y + 3 * ONE, Y, 0, 0, E)], [(0, 1)])
r = w.step()
check(speeds(w, 0) == [32768, 0] and speeds(w, 1) == [-32768, 0], "1 three squares apart: half a square towards each other")
check(np.array_equal(w.bonds(), table([(0, 1)])) and r["error"] == 0, "1 the bond stays, the books are exact")
w = scene([(0, Y, Y, 0, 0, E), (0, Y + 3 * ONE, Y + 4 * ONE, 0, 0, E)], [(0, 1)])
w.step()
check(speeds(w, 0) == [39321, 52428] and speeds(w, 1) == [-39321, -52428], "1 a 3-4-5 triangle, cut toward zero")
rows, pairs, want = [], [], []
for f in range(6):
    for d in range(4):
        out, step = (L - ONE, 2 * ONE) if d in (0, 2) else (ONE, -2 * ONE)
        a, b = (out, 9 * ONE + 77) if d < 2 else (9 * ONE + 77, out)
        da, db = (step, 0) if d < 2 else (0, step)
        g, p, q, wu, wv = [int(z) for z in globe_geom.cross(EM, f, a + da, b + db, 640, -1280, L)]
        pairs.append((len(rows), len(rows) + 1))
        rows += [(f, a, b, 0, 0, E), (g, p, q, wu, wv, E)]
        want.append([(16384 if da > 0 else -16384 if da < 0 else 0) + 20, (16384 if db > 0 else -16384 if db < 0 else 0) - 40])
w = scene(rows, pairs)
w.step()
check([speeds(w, 2 * k) for k in range(24)] == want, "1 a pair across each of the 12 edges, seen from both sides")

# 2. energy
E8 = 8 * 10 ** 6
two = [(0, Y, Y, 0, 0, E8), (0, Y + ONE, Y, 0, 0, 0)]


def energies(w, n):
    return w.get_parts()[gc.ROW_E, :n].astype(np.int64).tolist()


w = scene(two, [(0, 1)], valve=ONE)
r = w.step()
check(energies(w, 2) == [7 * 10 ** 6, 10 ** 6] and r["error"] == 0, "2 open valves: an eighth of the difference")
w = scene(two, [(0, 1)], valve=np.array([ONE, ONE // 4] + [0] * (CAP - 2)))
w.step()
check(energies(w, 2) == [7750000, 250000], "2 the smaller valve decides")
two[1] = two[1][:5] + (E,)
w = scene(two, [(0, 1)], valve=ONE, shut=True)
w.step()
check(energies(w, 2) == [E8, E], "2 valves shut: nothing flows")
w = scene([(0, Y + k * ONE, Y, 0, 0, e) for k, e in enumerate((1600000, 800000, 1))], [(0, 1), (1, 2)], valve=ONE)
w.step()
check(energies(w, 3) == [1500000, 800001, 100000], "2 a chain flows from one snapshot")

# 3. letting go
w = scene([(0, Y + k * ONE, Y, 0, 0, e) for k, e in enumerate((E, 0, E))], [(0, 1), (1, 2)], shut=True)
r = w.step()
check((w.bonds() == NONE).all() and (r["bonds_died"], r["bonds_snapped"]) == (2, 0), "3 the middle of a chain dies: both bonds end")
w = scene([(0, Y, Y, 0, 0, E), (0, Y + 7 * ONE, Y, 0, 0, E)], [(0, 1)])
r = w.step()
check((w.bonds() == NONE).all() and (r["bonds_died"], r["bonds_snapped"]) == (0, 1), "3 seven squares apart: snapped, counted once")
w = scene([(0, Y, Y, 0, 0, E), (0, Y + 4 * ONE + 6554, Y, 0, 0, E)], [(0, 1)])
r = w.step()
check((w.bonds() != NONE).sum() == 2 and r["bonds_snapped"] == 0, "3 4.1 squares apart: pulled back before it is measured")

# 4. births: energy at the splitting point
S = 1000 * 2 ** 20
one = [(0, Y, Y, 0, 0, S)]
w = scene(one, [], stay=ONE)
r = w.step()
check(np.array_equal(w.bonds(), table([(0, 1)])) and (r["births"], r["bonds_made"], r["bonds_full"]) == (1, 1, 0), "4 stay 1: the child stays")
w = scene(one, [], stay=0)
r = w.step()
check((w.bonds() == NONE).all() and (r["births"], r["bonds_made"], r["bonds_full"]) == (1, 0, 0), "4 stay 0: the child is single")
star = [(0, Y, Y, 0, 0, S)] + [(0, Y, Y, 0, 0, E)] * 6
six = [(0, k) for k in range(1, 7)]
w = scene(star, six, stay=ONE)
r = w.step()
check(np.array_equal(w.bonds(), table(six)) and (r["births"], r["bonds_made"], r["bonds_full"]) == (1, 0, 1), "4 a full parent: the child is single and counted")
w = scene([(0, Y, Y, 0, 0, 0), (0, Y + ONE, Y, 0, 0, E), (0, 20 * ONE, Y, 0, 0, S)], [(0, 1)], stay=ONE)
r = w.step()
check(np.array_equal(w.bonds(), table([(0, 2)])) and (r["bonds_died"], r["bonds_made"]) == (1, 1), "4 a slot freed and used again in the same step keeps no old bond")

w = scene([(0, (2 + k % 28) * ONE, (2 + k // 28) * ONE, 0, 0, S) for k in range(500)], [], stay=32768, ms16=ONE)
key = fc.step_key(w.p.seed, w.t)
r = w.step()
kid = np.arange(500, 1000)
b, P, stay = w.bonds(), w.get_parts(), w.bgenes()[:, 0]
near = [int(np.flatnonzero((P[gc.ROW_PU, :500] == P[gc.ROW_PU, k]) & (P[gc.ROW_PV, :500] == P[gc.ROW_PV, k]))[0]) for k in kid]
want = (wc.hash3(np.array(near, U), key, 6020) & U(65535)) < stay[kid]
check(r["births"] == 500 and 50 < want.sum() < 450 and np.array_equal(b[kid, 0] != NONE, want), "4 mutated children: each follows its own stay")

# 5. switches
w = scene(one, [], stay=ONE)
for text, do in (("the test gene with bonds", lambda: w.set_test_gene(6554)), ("a table with a one-sided bond", lambda: w.set_bonds(table=np.where(table([(0, 1)]) == 0, U(NONE), table([(0, 1)]))))):
    try:
        do()
        check(False, "5 refused: " + text)
    except ValueError:
        check(True, "5 refused: " + text)
w.reset()
for text, do in (("bonds without genes", lambda: w.set_bonds()), ("reading bonds that are off", lambda: w.bonds())):
    try:
        do()
        check(False, "5 refused: " + text)
    except ValueError:
        check(True, "5 refused: " + text)

# 6. a real small world: nobody stays = the world without bonds; everybody free = exact books
A, B = ref.world(), ref.world()
G = np.zeros((A.p.capacity, 10), U)
for x in (A, B):
    x.set_bgenes(5, G, ms16=0)
B.set_bonds()
for _ in range(40):
    A.step()
    B.step()
sa, sb = tr1_world.snapshot(A), tr1_world.snapshot(B)
check(all(np.array_equal(sa[k], sb[k]) for k in sa), "6 nobody stays: the world without bonds")
del A, B
w = ref.world()
w.set_bgenes(5)
w.set_bonds()
n, good, tree = 0, True, True
for t in range(60):
    r = w.step()
    n += r["bonds_made"] - r["bonds_died"] - r["bonds_snapped"]
    good &= r["error"] == 0 and not r["overflow"]
    if t % 10 == 9:
        b = w.bonds().astype(np.int64)
        i, k = np.nonzero(b != NONE)
        j = b[i, k]
        alive = w.get_parts()[gc.ROW_ALIVE] == 1
        tree &= i.size == 2 * n and bool(alive[i].all() and alive[j].all()) and bool((b[j] == i[:, None]).any(1).all())
check(good, "6 the energy books are exact for 60 steps")
check(tree and n > 1000, "6 the bond book: %d bonds, each listed by both living partners" % n)

# 7. saves, and shutting the valves later
with tempfile.TemporaryDirectory() as d:
    f = os.path.join(d, "w.npz")
    w.set_bonds(shut=True)
    check((w.bonds() != NONE).sum() == 2 * n, "7 shutting the valves keeps the bonds")
    savegame.save(w, f)
    v, _ = savegame.load(f)
    check(np.array_equal(v.bonds(), w.bonds()) and v.bond_shut is True, "7 saved and loaded: the same bonds, valves still shut")
    for _ in range(12):
        rw, rv = w.step(), v.step()
    sw, sv = tr1_world.snapshot(w), tr1_world.snapshot(v)
    check(rw["error"] == rv["error"] == 0 and rw["bonds_made"] == rv["bonds_made"] and np.array_equal(v.bonds(), w.bonds())
          and all(np.array_equal(sw[k], sv[k]) for k in sw), "7 the loaded world goes on exactly like the first")
    with np.load(f) as z:
        keys = dict((k, z[k]) for k in z.files)
    keys["bond"] = np.where(np.arange(len(keys["bond"]))[:, None] == np.flatnonzero(keys["bond"][:, 0] != NONE)[0], U(NONE), keys["bond"])
    np.savez(f, **keys)
    try:
        savegame.load(f)
        check(False, "7 refused: a save with a one-sided bond")
    except ValueError:
        check(True, "7 refused: a save with a one-sided bond")
    A = ref.world()
    A.set_bgenes(5)
    savegame.save(A, f)
    with np.load(f) as z:
        check("bond" not in z.files and "bshut" not in z.files, "7 bonds off: the same save keys as today")
print("BONDS OK" if not BAD else "BONDS FAILED %d" % len(BAD))
sys.exit(1 if BAD else 0)
