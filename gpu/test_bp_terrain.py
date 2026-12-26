# test_bp_terrain.py -- TR1 lowlands runner. Prints BP TERRAIN OK only if all pass.
import csv
import gc as gc_mod
import json
import math
import os
import tempfile
import kin_tmp; kin_tmp.use()

import numpy as np

import bp_detect as bd
import bp_terrain
import globe_gpu
import savegame
import tr1_world


def one(vec):
    return int(bp_terrain.ways(np.array(vec, dtype=np.int64).reshape(4, 1))[0])


# a. ways: exact borders, one below each, a tie, and priority of waste.
assert one((25, 75, 0, 0)) == 0, "waste at 75 percent"
assert one((26, 74, 0, 0)) == 3, "one below waste falls to own"
assert one((75, 25, 0, 0)) == 1, "sun0 at 75 percent"
assert one((74, 26, 0, 0)) == 3, "one below sun0 falls to own"
assert one((0, 25, 75, 0)) == 2, "sun2 at 75 percent"
assert one((0, 26, 74, 0)) == 4, "one below sun2 is broad"
assert one((40, 40, 20, 0)) == 3, "own at 80 percent, pair 0 and 1"
assert one((39, 40, 21, 0)) == 4, "one below own 80 percent"
assert one((0, 20, 40, 40)) == 3, "own at 80 percent, pair 2 and 3"
assert one((0, 21, 40, 39)) == 4, "one below own 80 percent, pair 2 and 3"
assert one((0, 30, 90, 30)) == 4, "tie for second place picks lower channel"
assert one((25, 25, 25, 25)) == 4, "broad"
assert one((0, 0, 0, 0)) == 4, "no diet at all is broad"
assert one((10, 50, 10, 30)) == 0, "waste beats the rest"
assert one((0, 50, 25, 25)) == 0, "waste at 75 percent beats the rest"
assert one((30, 30, 30, 10)) == 4, "three-way tie at the top is broad"
multi = bp_terrain.ways(np.array([[75, 0, 0], [25, 25, 50], [0, 75, 25],
                                  [0, 0, 25]], dtype=np.int64))
assert list(multi) == [1, 2, 0], multi
print("OK a ways")

# b. gap.
assert bp_terrain.gap([1, 1, 2, 2], [1, 2, 1, 2]) == 0.0, "same mix"
assert abs(bp_terrain.gap([1, 1, 2], [3, 3, 4]) - 1.0) < 1e-12, "nothing in common"
assert abs(bp_terrain.gap([1, 1, 2, 2], [1] * 8 + [2] * 2) - 0.3) < 1e-12
assert math.isnan(bp_terrain.gap([], [1])), "empty low side"
assert math.isnan(bp_terrain.gap([1], [])), "empty land side"
print("OK b gap")

# c. GPU arms, then extend.
bd.DAY = 2 * bd.EVERY
assert bd.DAY == 358, bd.DAY
root = tempfile.mkdtemp(prefix="bpterr_")
start_path = os.path.join(root, "start.npz")
w = globe_gpu.GpuGlobe(tr1_world.params())
for _ in range(20):
    r = w.step()
    assert r["error"] == 0 and not r["overflow"], r
start_t = int(w.t)
assert start_t == 20, start_t
savegame.save(w, start_path)
w = None
gc_mod.collect()

outs = {}
for arm in ("low", "sham", "food", "nat"):
    out = os.path.join(root, arm)
    outs[arm] = out
    bp_terrain.run(start_path, arm, 2, out, arm)
    for suffix in (".csv", "-days.csv", "-fams.csv", "-fam.npz", "-world.npz", ".json"):
        assert os.path.exists(os.path.join(out, arm + suffix)), arm + suffix
    with open(os.path.join(out, arm + ".json")) as fh:
        doc = json.load(fh)
    assert doc["invalid"] == 0, doc
    assert doc["arm"] == arm and doc["days"] == 2 and doc["name"] == arm, doc
    assert doc["start"] == "start.npz", doc
    with open(os.path.join(out, arm + "-days.csv"), newline="") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == 3, len(rows)
    assert [int(r["day"]) for r in rows] == [0, 1, 2], rows
    assert [int(r["t"]) for r in rows] == [start_t, start_t + 358,
                                           start_t + 2 * 358], rows
    for r in rows:
        total = sum(int(r["n_%s_low" % way]) + int(r["n_%s_land" % way])
                    for way in bp_terrain.WAYS)
        assert total == int(r["n"]), r
        assert int(r["n_low"]) + int(r["n_land"]) == int(r["n"]), r
        assert 0.0 <= float(r["gap_new"]) <= 1.0, r
        assert 0.0 <= float(r["gap_old"]) <= 1.0, r
    with open(os.path.join(out, arm + "-fams.csv"), newline="") as fh:
        assert list(csv.DictReader(fh)), "no fam rows"
print("OK c arms")

out_low = outs["low"]
bp_terrain.extend(out_low, "low", 1)
for suffix in ("-x.csv", "-x-days.csv", "-x-fams.csv", "-x-world.npz", "-x.json"):
    assert os.path.exists(os.path.join(out_low, "low" + suffix)), suffix
with open(os.path.join(out_low, "low-x.json")) as fh:
    assert json.load(fh)["invalid"] == 0
with open(os.path.join(out_low, "low-x-days.csv"), newline="") as fh:
    xrows = list(csv.DictReader(fh))
assert len(xrows) == 1 and int(xrows[0]["day"]) == 3, xrows
assert int(xrows[0]["t"]) == start_t + 3 * 358, xrows
with open(os.path.join(out_low, "low-x.csv"), newline="") as fh:
    xrows = list(csv.DictReader(fh))
assert int(xrows[-1]["t"]) == start_t + 3 * 358, xrows[-1]
bp_terrain.extend(outs["nat"], "nat", 1)   # raises unless the saved map equals the rebuilt natural one
assert os.path.exists(os.path.join(outs["nat"], "nat-x-world.npz"))
assert not np.array_equal(bp_terrain.terrain.natural_kinds(globe_gpu.gg.build_geom(32)),
                          bp_terrain.terrain.kinds(32)), "nat is not the block map"

out3 = os.path.join(root, "three")
bp_terrain.run(start_path, "low", 3, out3, "low")
w = bd.load(os.path.join(out_low, "low-x-world.npz"))
parts_x = w.get_parts()
w = None
gc_mod.collect()
w = bd.load(os.path.join(out3, "low-world.npz"))
parts_3 = w.get_parts()
w = None
gc_mod.collect()
assert np.array_equal(parts_x, parts_3), "extend differs from one 3-day run"
print("OK c extend")
print("BP TERRAIN OK")
