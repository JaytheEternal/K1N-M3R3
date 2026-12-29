# test_cloud_run.py -- spec CLOUDS B1, B2: a finished run goes on under a new name, and the light of its days. Prints CLOUD RUN OK.
import csv
import gc as pygc
import json
import os
import tempfile
import kin_tmp; kin_tmp.use()

import numpy as np

import bp_detect as bd
import bp_terrain
import cloud_count
import full_world as fw
import run_check
import savegame

bd.DAY = 2 * bd.EVERY
root = tempfile.mkdtemp(prefix="cloudrun_")
start = os.path.join(root, "start.npz")
w = fw.world(genes=False, bonds=False, land=False)
fw.run(w, 20)
savegame.save(w, start)
del w
pygc.collect()
one, two = os.path.join(root, "one"), os.path.join(root, "two")
bp_terrain.run(start, "nat", 2, one, "base", films=False, genes=5, bonds="free")


def table(out, name):
    with open(os.path.join(out, name + "-days.csv"), newline="") as fh:
        return list(csv.DictReader(fh))


def end(out, name):
    pygc.collect()
    w = bd.load(os.path.join(out, name + "-world.npz"))
    return fw.state(w), w


bp_terrain.extend(one, "base", 2, films=False)
x, w = end(one, "base-x")
del w
got = {}
for name, kw in (("same", {}), ("luck", dict(luck=1)), ("drift", dict(sky="drift", cloud_seed=2)), ("frozen", dict(sky="frozen", cloud_seed=2))):
    doc = bp_terrain.carry_on(os.path.join(one, "base"), name, 2, two, films=name == "drift", **kw)
    want = dict(name=name, days=2, start_day=2, clouds=kw.get("sky", "off"), cloud_seed=kw.get("cloud_seed", 1), luck=kw.get("luck", 0), gene_seed=5, bonds="free", invalid=0)
    assert {k: doc[k] for k in want} == want, doc
    rows = table(two, name)
    assert [int(r["day"]) for r in rows] == [3, 4], rows
    got[name], w = end(two, name)
    assert (w.p.clouds, w.p.luck) == (("off", "drift", "frozen").index(doc["clouds"]), doc["luck"]), w.p
    # the light of the last day, worked out again: the same start, one step after the other
    if name == "drift":
        del w
        w = bd.load(os.path.join(one, "base-world.npz"))
        w.set_clouds(1, seed=2)
        ground = bp_terrain.film_ground(bp_terrain.terrain.build(w.p, w.geom, w.K, regions=True, sham=False, natural=True))
        for row in rows:
            s = np.zeros(4, object)
            for _ in range(bd.DAY):
                r = w.step()
                s += [r["sun_in"], int(w.light()[ground == 2].astype(np.uint64).sum()), int(w.light()[ground == 3].astype(np.uint64).sum()), w.forest.read_totals()["dumped"]]
            assert [int(row[c]) for c in bp_terrain.LIGHT_COLS] == [int(v) for v in s], (row, s)
            assert 0 <= int(row["light_dumped"]) < int(row["light"]), row
            assert 0 < int(row["light_grass"]) < int(row["light"]) and int(row["light_plains"]) > 0, row
        # the film's days are counted from the first run's day 0: a row every EVERY steps, the first look belongs to the end of day 2
        path = os.path.join(two, name + "-film.bin")
        n = [cloud_count.film_swarm(path, w.p, w.geom, w.K, w.light_mult(), d, d)[1] for d in (1, 2, 3, 4, 5)]
        assert n == [0, 1, 2, 2, 0], n
    del w
    problems = [p for p in run_check.check(two, name, films=name == "drift") if "outside runs/" not in p]
    assert problems == [], problems
print("OK a four runs, their pages, tables and light")
same = lambda a, b: a.keys() == b.keys() and all(np.array_equal(a[k], b[k]) for k in a)
assert same(got["same"], x), "carried on without clouds differs from --extend"
for a, b in (("same", "luck"), ("same", "drift"), ("drift", "frozen")):
    assert not np.array_equal(got[a]["parts"], got[b]["parts"]), (a, b)
assert "light" not in table(one, "base-x")[0], "a run without --from keeps its old table"
print("OK b the same world as --extend, other worlds with other skies or luck")
bp_terrain.extend(two, "drift", 1, films=False)
row = table(two, "drift-x")
assert [int(r["day"]) for r in row] == [5], row
_, w = end(two, "drift-x")
assert (w.p.clouds, w.p.cloud_seed) == (1, 2), w.p
print("OK c a carried on run can be extended")
print("CLOUD RUN OK")
