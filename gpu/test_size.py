# test_size.py -- BV2-S dials and size columns. Needs the F5 seed 1 day-0 save.
# Run: python -B test_size.py [branch.npz] -> last line SIZE OK
import csv
import gc as gc_mod
import os
import sys
import tempfile
import kin_tmp; kin_tmp.use()

import numpy as np

import bp_detect as bd
import bp_ladder
import bp_size
import globe_cpu as gc

BRANCH = sys.argv[1] if len(sys.argv) > 1 else os.path.join("..", "runs", "f5-s1", "branch.npz")


w = None


def world(dials=None, n=60):
    global w
    w = None   # free the last world first: two do not fit on the card
    gc_mod.collect()
    w = bd.load(BRANCH)
    w.set_bp_dials(bp_hz16=0, mut_sigma=bp_ladder.MUT)
    if dials is not None:
        w.set_brain_size(*dials)
    for _ in range(n):
        r = w.step()
        assert r["error"] == 0 and not r["overflow"], r
    return w, r


# a. 0, 0 = the F5 world, byte for byte
ref = world()[0].get_parts()
assert np.array_equal(world((0, 0))[0].get_parts(), ref), "a dials 0, 0 differ from F5"
print("OK a set_brain_size(0, 0) == F5 (60 steps)")

# b. upkeep with every brain at H16: H16 pays today's basal, so nothing changes but the report
w, r = world((0, 3277))
assert np.array_equal(w.get_parts(), ref) and r["brainup_out"] > 0, "b upkeep at H16 changed the world"
print("OK b H16 pays today's basal")

# c. sizes read from think_sizes = the brains' own rows; both directions happen. NOT equal counts: the coin is fair,
#    but a shrunk child loses working units and does worse, a grown one starts unchanged (PROJECTS/BV2-S-design.md)
w, r = world((8192, 0), 200)
c = bp_size.creatures(w, r["births"])
some = np.random.default_rng(1).choice(c["slot"].size, 4000, replace=False)
assert np.array_equal(w.brains.get_sizes(c["slot"][some]), c["h"][some]), "c sizes differ from the rows"
up, down = int((c["h"] > 16).sum()), int((c["h"] < 16).sum())
assert min(up, down) > 1000, "c %d up, %d down" % (up, down)
print("OK c sizes match the brain rows; %d above and %d below 16" % (up, down))

# d. a bigger brain pays more, a smaller one less: energy after one step, same state, cost off vs on
E = []
for bc in (0, 3277):
    w, r = world((8192, 0), 200)
    w.set_brain_size(0, bc)
    r = w.step()
    kids = bp_ladder.birth_pairs(w, r["births"])
    P = w.get_parts()
    ok = P[gc.ROW_ALIVE] == 1
    ok[kids.ravel()] = False
    E.append((P[gc.ROW_E].astype(np.int64), ok, w.think_sizes()))
ok = E[0][1] & E[1][1]
h = E[0][2][ok]
u = (w.p.cb_q * 3277) >> 16
d = (E[0][0] - E[1][0])[ok]
assert (d == u * (h - 16) // 4).mean() > 0.999, "d energy difference is not the upkeep rule"
print("OK d upkeep = u * (h - 16) / 4, sizes", np.unique(h))

w = None
# e. a short cell writes its files, and the size rows agree with the track rows
bd.DAY = 2 * bd.EVERY
out = tempfile.mkdtemp(prefix="bpsize_")
for cell in (("t", 8192, 3277, 0), ("t_drift", 8192, 3277, 1)):
    bp_size.run_cell(BRANCH, cell, 1, 0, 661, out)
    with open(os.path.join(out, cell[0] + "-size.csv")) as fh:
        S = list(csv.DictReader(fh))
    with open(os.path.join(out, cell[0] + ".csv")) as fh:
        T = list(csv.DictReader(fh))
    assert len(S) == len(T) - 1 == 2
    for s, t in zip(S, T[1:]):
        assert s["t"] == t["t"]
        for g in bp_size.G5:
            assert 0 <= int(t["n_" + g]) - int(s["n_" + g]) <= 0.05 * int(t["n_" + g]) + 5, "e counts " + g
            assert sum(int(s["n%d_%s" % (z, g)]) for z in bp_size.SIZES) == int(s["n_" + g])
            assert abs(sum(int(s["b%d_%s" % (z, g)]) for z in bp_size.SIZES) - int(t["births_" + g])) <= 0.01 * int(
                t["births_" + g]) + 5, "e births " + g
    now, last = S[1], S[0]
    dead = sum(int(last["n%d_%s" % (z, g)]) + int(now["c%d_%s" % (z, g)]) - int(now["n%d_%s" % (z, g)])
               for z in bp_size.SIZES for g in bp_size.G5)
    assert abs(dead - int(T[2]["deaths"])) <= 0.01 * int(T[2]["deaths"]) + 5, "e deaths %d, track says %s" % (
        dead, T[2]["deaths"])
w = bd.load(os.path.join(out, "t-world.npz"))
with np.load(os.path.join(out, "t-end.npz")) as z:
    pick = z["slot"][::50]
    assert np.array_equal(w.brains.get_sizes(pick), z["h"][::50]), "e the saved end world has other sizes"
print("OK e files and rows, births and deaths by size, end world")
print("SIZE OK")
