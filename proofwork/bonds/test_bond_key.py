# test_bond_key.py -- hand-worked cases for bond_key.py (spec BOND-PHYSICS). Numbers below were worked out from the rules by hand.
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import globe_geom   # noqa: E402
import bond_key as bk   # noqa: E402

EM = globe_geom.build_edge_map()
ONE, L, NONE = 65536, 32 * 65536, 0xFFFFFFFF
BAD = []


def check(ok, text):
    print("OK  " if ok else "FAIL", text)
    if not ok:
        BAD.append(text)


def table(n, pairs):
    b = np.full((n, 6), NONE, np.uint32)
    for i, j in pairs:
        for x, y in ((i, j), (j, i)):
            b[x, int(np.flatnonzero(b[x] == NONE)[0])] = y
    return b


def I(*x):
    return np.array(x, np.int64)


def same(a, b):
    return np.array_equal(np.asarray(a, np.int64), np.asarray(b, np.int64))


alive = np.ones(2, np.uint8)
two = table(2, [(0, 1)])
f0, y = I(0, 0), I(10 * ONE, 10 * ONE)

# 1. the pull on one face: 3 squares apart, spring (3 - 1) / 4 = half a square each, towards each other
fx, fy = bk.pull(EM, L, two, alive, f0, I(10 * ONE, 13 * ONE), y, I(0, 0), I(0, 0))
check(same(fx, [32768, -32768]) and same(fy, [0, 0]), "1 three squares apart: half a square towards each other")
fx, fy = bk.pull(EM, L, two, alive, f0, I(10 * ONE, 10 * ONE + 32768), y, I(0, 0), I(0, 0))
check(same(fx, [-8192, 8192]), "1 half a square apart: an eighth of a square away from each other")
fx, fy = bk.pull(EM, L, two, alive, f0, I(5, 5), I(7, 7), I(0, 0), I(0, 0))
check(same(fx, [0, 0]) and same(fy, [0, 0]), "1 on the same spot: no pull")
fx, fy = bk.pull(EM, L, two, alive, f0, I(10 * ONE, 11 * ONE), y, I(0, 6400), I(-101, 0))
check(same(fx, [200, -200]) and same(fy, [3, -3]), "1 at rest length only damping, on the whole speed difference, cut toward zero")
fx, fy = bk.pull(EM, L, two, alive, f0, I(10 * ONE, 10 * ONE + 3 * 65536), I(10 * ONE, 14 * ONE), I(0, 0), I(0, 0))
check(same(fx, [39321, -39321]) and same(fy, [52428, -52428]), "1 a 3-4-5 triangle")

# 2. the same pair across each of the 12 edges, both ways round: 2 squares apart gives a quarter square
n = 0
good = True
for f in range(6):
    for d in range(4):
        out, along = (L - ONE if d in (0, 2) else ONE), 9 * ONE + 77
        a, b = (out, along) if d < 2 else (along, out)
        step = 2 * ONE if d in (0, 2) else -2 * ONE
        va, vb = 640, -1280
        g, p, q, wu, wv = [int(z) for z in globe_geom.cross(EM, f, a + (step if d < 2 else 0), b + (0 if d < 2 else step), va, vb, L)]
        good &= g != f
        fx, fy = bk.pull(EM, L, two, alive, I(f, g), I(a, p), I(b, q), I(0, wu), I(0, wv))
        want = [(16384 if step > 0 else -16384) if d < 2 else 0, 0 if d < 2 else (16384 if step > 0 else -16384)]
        good &= [int(fx[0]), int(fy[0])] == [want[0] + 20, want[1] - 40]
        t = globe_geom.cross(EM, f, a + (step if d < 2 else 0), b + (0 if d < 2 else step), int(fx[0]), int(fy[0]), L)
        good &= [int(fx[1]), int(fy[1])] == [-int(t[3]), -int(t[4])]
        nb, died, snapped = bk.clear(EM, L, two, alive, I(f, g), I(a, p), I(b, q))
        good &= same(nb, two) and died == 0 and snapped == 0
        n += 1
check(good and n == 24, "2 a pair across each of the 12 edges, seen from both sides")

# 3. energy: 1/8 of the difference, by the smaller valve, from one snapshot
e = np.array([8000, 0], np.uint32)
check(same(bk.flow(two, alive, e, I(ONE, ONE), False), [-1000, 1000]), "3 open valves: an eighth of the difference")
check(same(bk.flow(two, alive, e, I(ONE, 16384), False), [-250, 250]), "3 the smaller valve decides")
check(same(bk.flow(two, alive, e, I(ONE, ONE), True), [0, 0]), "3 valves shut: nothing flows")
star = table(7, [(0, k) for k in range(1, 7)])
al7 = np.ones(7, np.uint8)
d = bk.flow(star, al7, np.array([4294967295] + [0] * 6, np.uint32), np.full(7, ONE), False)
check(same(d, [-6 * 536870911] + [536870911] * 6), "3 six bonds and the most energy a slot can hold")
chain = table(3, [(0, 1), (1, 2)])
check(same(bk.flow(chain, np.ones(3, np.uint8), np.array([1600, 800, 0], np.uint32), np.full(3, ONE), False), [-100, 0, 100]),
      "3 a chain flows from one snapshot")

# 4. letting go
f3, y3 = I(0, 0, 0), I(9, 9, 9) * ONE
nb, died, snapped = bk.clear(EM, L, chain, np.array([1, 0, 1], np.uint8), f3, I(10, 11, 12) * ONE, y3)
check((nb == NONE).all() and died == 2 and snapped == 0, "4 the middle of a chain dies: both bonds end")
nb, died, snapped = bk.clear(EM, L, two, alive, f0, I(10 * ONE, 17 * ONE), y)
check((nb == NONE).all() and died == 0 and snapped == 1, "4 seven squares apart: snapped, counted once")
nb, died, snapped = bk.clear(EM, L, two, alive, f0, I(10 * ONE, 14 * ONE), y)
check(same(nb, two) and snapped == 0, "4 exactly four squares holds")
nb, died, snapped = bk.clear(EM, L, two, alive, f0, I(10 * ONE, 14 * ONE + 1), y)
check(snapped == 1, "4 one unit more snaps")
nb, died, snapped = bk.clear(EM, L, two, np.array([1, 0], np.uint8), f0, I(10 * ONE, 17 * ONE), y)
check(died == 1 and snapped == 0, "4 dead and too far counts as ended by death")
opp = int([g for g in range(6) if g != 0 and g not in EM[0, :, 0]][0])
nb, died, snapped = bk.clear(EM, L, two, alive, I(0, opp), I(5, 5), I(5, 5))
check(snapped == 1, "4 opposite faces: out of reach, snapped")
nb, died, snapped = bk.clear(EM, L, star, np.array([1, 1, 1, 0, 1, 1, 1], np.uint8), I(*[0] * 7), I(*[9 * ONE] * 7), I(*[9 * ONE] * 7))
check(same(nb[0], [1, 2, NONE, 4, 5, 6]) and died == 1, "4 the place of the lost partner stays empty")

# 5. births: child, parent, the child's own stay, the draw
free = table(4, [])
nb, made, full = bk.births(free, I(3), I(1), I(ONE), I(65535))
check(same(nb[1], [3] + [NONE] * 5) and same(nb[3], [1] + [NONE] * 5) and (made, full) == (1, 0), "5 stay 1.0 always stays")
nb, made, full = bk.births(free, I(3), I(1), I(0), I(0))
check((nb == NONE).all() and (made, full) == (0, 0), "5 stay 0 never stays")
nb, made, full = bk.births(free, I(3, 2), I(1, 0), I(500, 500), I(499, 500))
check(same(nb[3], [1] + [NONE] * 5) and (nb[2] == NONE).all() and (made, full) == (1, 0), "5 the draw must lie below stay")
big = table(9, [(0, k) for k in range(1, 7)])
nb, made, full = bk.births(big, I(7), I(0), I(ONE), I(0))
check(same(nb, big) and (made, full) == (0, 1), "5 a full parent: the child is single and counted")
gap = big.copy()
gap[0, 2], gap[3, 0] = NONE, NONE
nb, made, full = bk.births(gap, I(7), I(0), I(ONE), I(0))
check(int(nb[0, 2]) == 7 and int(nb[7, 0]) == 0 and made == 1, "5 the first empty place is used")
nb, died, _ = bk.clear(EM, L, star, np.array([1, 1, 1, 0, 1, 1, 1], np.uint8), I(*[0] * 7), I(*[9 * ONE] * 7), I(*[9 * ONE] * 7))
nb, made, full = bk.births(nb, I(3), I(1), I(ONE), I(0))
check(same(nb[3], [1] + [NONE] * 5) and same(nb[0], [1, 2, NONE, 4, 5, 6]) and same(nb[1, :2], [0, 3]), "5 a slot freed and used again in the same step keeps no old bond")

# 6. body checks
r = bk.body_check(table(6, [(0, 1), (1, 2), (3, 4)]), np.array([1, 1, 1, 1, 1, 1], np.uint8))
check(r["ok"] and r["bonds"] == 3 and r["bodies"] == 3 and same(r["size"], [3, 3, 3, 2, 2, 1]), "6 three bonds, three bodies")
for text, edit in (("one-sided", (1, 0, NONE)), ("to itself", (0, 0, 0)), ("past the last slot", (0, 0, 99)), ("listed twice", (0, 1, 1))):
    t = table(6, [(0, 1), (1, 2), (3, 4)])
    t[edit[0], edit[1]] = edit[2]
    check(not bk.body_check(t, np.ones(6, np.uint8))["ok"], "6 refused: " + text)
check(not bk.body_check(table(3, [(0, 1)]), np.array([1, 0, 1], np.uint8))["ok"], "6 refused: a bond to a dead slot")
check(not bk.body_check(table(3, [(0, 1), (1, 2), (2, 0)]), np.ones(3, np.uint8))["ok"], "6 refused: a ring")
print("BOND KEY OK" if not BAD else "BOND KEY FAILED %d" % len(BAD))
sys.exit(1 if BAD else 0)
