# test_recipe.py -- a world made again from its record (proofwork/spec-RECIPE.md): two switches, saves, rewind. Needs the graphics card.
import json
import os
import sys

import globe_cpu as gc
import kin_tmp
import recipe
import rewind
import savegame

BAD = []
FLIPS = {130: ("sharing", False), 215: ("diets", False), 330: ("sharing", True), 345: ("diets", True)}
END = 420


def want(name, ok):
    print("ok  " if ok else "FAIL", name, flush=True)
    if not ok:
        BAD.append(name)


def refused(name, f, *a):
    try:
        f(*a)
    except ValueError as e:
        want("%s (%s)" % (name, e), True)
        return
    want(name, False)


def go(w, until, flips=(), snaps=None, every=50):
    while w.t < until:
        if snaps is not None and w.t % every == 0:
            snaps.take(w)
        if w.t in flips:
            recipe.flip(w, *flips[w.t])
        r = w.step()
        assert r["error"] == 0 and not r["overflow"], r
    return w


def main():
    kin_tmp.use()
    import tempfile
    for n in (16, 48, 128):
        q = recipe.lowlands_params(n)
        w = go(recipe.new("lowlands", q), 20)
        want("a planet of %d starts" % n, int(w.n_sink) > 0 and w.bond_on)
        del w
    refused("an odd number of places", recipe.new, "plain", gc.GlobeParams(N=16, capacity=1001, n0=16))
    p = recipe.lowlands_params(32, seed=7)
    want("settings of a planet of 32", (p.N, p.n0, p.capacity, p.sun_total, p.mut_sigma) == (32, 62, 62500, 375.0, recipe.STUDY_MUT))
    w = go(recipe.new("lowlands", p), 200, FLIPS)
    path = os.path.join(tempfile.gettempdir(), "test_recipe.npz")
    savegame.save(w, path)
    w2, _ = savegame.load(path)
    want("the record comes back from the file", w2.record == w.record and [c[0] for c in w.record["changes"]] == [130])
    a = savegame.pack(go(w, END, FLIPS))
    want("four switches written down", [(c[0], c[1]) for c in w.record["changes"]] == [(t, k) for t, (k, on) in FLIPS.items()])
    want("diets back on at their old strength", w.p.mut_sigma == recipe.STUDY_MUT)
    del w
    want("saved in between and run on", savegame.differences(a, savegame.pack(go(w2, END, FLIPS))) == [] and
         w2.record["changes"] == json.loads(str(a["record"]))["changes"])
    del w2
    seen = []
    b = savegame.pack(recipe.rerun(json.loads(str(a["record"])), END, each=lambda w: seen.append(w.t)))
    want("made again from its record", savegame.differences(a, b) == [] and json.loads(str(b["record"])) == json.loads(str(a["record"])))
    want("every step of the rerun reported", seen == list(range(1, END + 1)))
    plain = savegame.pack(go(recipe.new("lowlands", p), END))
    d = savegame.differences(a, plain)
    want("the switches did change the world (%s)" % ", ".join(d), "parts" in d and "field" in d)

    # rewind to before a switch and run on: the same as never switched; a switch right after a snapshot counts as after it
    w, snaps = recipe.new("lowlands", p), rewind.Snaps()
    go(w, 170, {130: ("sharing", False)}, snaps)
    want("rewound to 150: the switch stays", snaps.rewind(w) == 150 and w.bond_shut and len(w.record["changes"]) == 1)
    want("rewound to 100: the switch is gone", snaps.rewind(w) == 100 and not w.bond_shut and w.record["changes"] == [])
    recipe.flip(w, "sharing", False)
    recipe.flip(w, "diets", False)
    go(w, 110)
    want("rewound to 100 again", snaps.rewind(w) == 100 and w.record["changes"] == [] and w.p.mut_sigma == recipe.STUDY_MUT)
    want("run on as if never switched", savegame.differences(plain, savegame.pack(go(w, END))) == [])

    want("the switches on offer", [(s["key"], s["on"]) for s in recipe.switches(w)] == [("sharing", True), ("diets", True), ("clouds", False), ("spacing", False), ("compass", False)])
    want("a switch that is on already writes nothing", not recipe.flip(w, "sharing", True) and w.record["changes"] == [])
    refused("a switch nobody knows", recipe.flip, w, "wings", True)
    w.record = None
    recipe.flip(w, "sharing", False)
    want("an older save starts a record", w.record["start"] is None and w.record["changes"] == [[END, "sharing", False]])
    refused("and can't be made again", recipe.rerun, w.record, 500)
    savegame.save(w, path)
    want("its save opens", savegame.load(path)[0].record == w.record)
    del w
    for bad in ({}, [], dict(rules="1", start=None, changes=[[5, "sharing"]]), dict(rules="1", start=dict(kind="moon", settings={}), changes=[]),
                dict(rules="1", start=None, changes=[[9, "sharing", True], [5, "sharing", False]])):
        refused("damaged record", recipe.check, bad)

    c = recipe.new("plain", gc.GlobeParams(N=8, n0=20, capacity=2000, seed=3), "cpu")
    go(c, 60)
    savegame.save(c, path)
    c2, _ = savegame.load(path, "cpu")
    want("a plain world on the processor", recipe.switches(c) == [] and savegame.differences(
        savegame.pack(c2), savegame.pack(recipe.rerun(c2.record, 60, "cpu"))) == [])
    refused("lowlands need the graphics card", recipe.new, "lowlands", p, "cpu")
    os.remove(path)
    print("RECIPE OK" if not BAD else "RECIPE FAILED %d" % len(BAD))
    return 1 if BAD else 0


if __name__ == "__main__":
    sys.exit(main())
