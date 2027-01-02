# test_tree_save.py -- every table of the new trees in saves, in the three kinds of rewind points and in the recipe.
#   python -B test_tree_save.py [part ...]     parts: save refuse plain smooth card recipe; no argument runs all
import dataclasses
import os
import sys
import tempfile

import kin_tmp
kin_tmp.use()
import numpy as np

import full_world as fw
import globe_gpu
import recipe
import rewind
import rewind_card
import savegame
import tree_ref as tr
import tree_world

BAD = []
SAVE = os.path.join(tempfile.mkdtemp(), "trees.npz")


def check(name, ok, note=""):
    print("ok  " if ok else "BAD ", name, note, flush=True)
    if not ok:
        BAD.append(name)


def refuses(f, *a):
    try:
        f(*a)
    except ValueError as e:
        return str(e)
    return ""


def world(**kw):
    return fw.world(tree_rules=1, **dict(dict(forest_spinup=30.0, capacity=20000), **kw))


def moments(w):
    """Stops a world at the awkward moments: in the middle of a stretch of 215 steps, right before a tick, and right after trees died."""
    fw.run(w, 100)
    yield "in the middle of a stretch"
    fw.run(w, tr.TICK - w.t % tr.TICK)
    yield "right before a tick"
    while True:
        r = fw.run(w, 1)["forest"]
        if r["deaths_soil"] + r["deaths_debt"]:
            break
        assert w.t < 3000, "no tree died"
    yield "right after a death"


def save():
    """A loaded world is the same world and stays the same world."""
    w = world()
    for name in moments(w):
        d = w.tree_tables()
        savegame.save(w, SAVE)
        b, _ = savegame.load(SAVE)
        t, diff = b.tree_tables(), savegame.differences(savegame.pack(w), savegame.pack(b))
        check("save, %s: every table" % name, all(np.array_equal(d[k], t[k]) for k in tree_world.STATE) and not diff, "step %d %s" % (w.t, diff))
        n = 130 if name.endswith("stretch") else 50          # past the next look at light and growth
        fw.run(w, n), fw.run(b, n)
        diff = savegame.differences(savegame.pack(w), savegame.pack(b))
        check("save, %s: both run on as one" % name, not diff, str(diff))
        del b
    told = [w.forest.row(r).any() for r in range(len(tr.ROWS))]
    check("no table was empty all along", all(told), str([n for n, x in zip(tr.ROWS, told) if not x]))


def refuse():
    """Saves that are not whole are refused before a world is made; saves with today's trees hold nothing new."""
    w = world(genes=False, bonds=False)
    good = savegame.pack(w)
    other = savegame.pack(fw.world(genes=False, bonds=False, forest_spinup=30.0, capacity=20000))
    check("today's save has no new table and no new setting", not set(other) & set(tree_world.STATE) and '"tree_' not in str(other["settings"]))
    check("a new save has no table of today's trees", not set(good) & set(savegame.FOREST_KEYS))

    def refused(d):
        """True when load says no in plain words before it makes a world"""
        np.savez(SAVE, **d)
        reached = []

        def no_world(kind, p):
            reached.append(p)
            raise ValueError("stop here")
        keep, savegame.make = savegame.make, no_world
        try:
            return bool(refuses(savegame.load, SAVE)) and not reached
        finally:
            savegame.make = keep
    check("whole saves of both kinds are not refused", not refused(good) and not refused(other))
    for k in tree_world.STATE:
        check("without %s it is refused" % k, refused({n: a for n, a in good.items() if n != k}))
    for name, row, x in (("soil over full", tr.SOIL, tr.ONE30 + 1), ("a parent that is no square", tr.BY, w.p.S), ("a tree of height 7", tr.HEIGHT, 7 << 16)):
        T = good["ttab"].copy()
        T[row, 5] = x
        check("with %s it is refused" % name, refused(dict(good, ttab=T)))
    spot = np.flatnonzero(good["tcover"] == 0)[0]
    T = good["ttab"].copy()
    T[tr.STORE, spot] = 1
    check("with energy where no tree stands it is refused", refused(dict(good, ttab=T)))
    check("with a tree clock that does not fit the step it is refused", refused(dict(good, ttick=good["ttick"] + 1)))
    check("a table of broken numbers is refused", refused(dict(good, tcatch=good["tcatch"].astype(np.float32))))
    check("new tables in a world of today's trees are refused", refused(dict(other, **{k: good[k] for k in tree_world.STATE})))
    check("both kinds of trees are refused", refused(dict(good, **{k: other[k] for k in savegame.FOREST_KEYS})))


def takers():
    return dict(plain=(rewind.Snaps(), lambda s, w: s.take(w)), smooth=(rewind.Snaps(), lambda s, w: s.take_smooth(w)),
                card=(rewind_card.CardHistory(), lambda s, w: s.take_card(w, 1 << 32)))


def rewind_points(kind):
    """Going back gives the same world, and it runs on the same way."""
    w = world()
    snaps, take = takers()[kind]
    for name in moments(w):
        take(snaps, w)
        then, at = fw.state(w), w.t
        fw.run(w, 50)
        later = fw.state(w)
        t = snaps.rewind(w)
        check("%s point, %s: the world is back" % (kind, name), t == at and not fw.same(then, fw.state(w)), str(fw.same(then, fw.state(w))))
        fw.run(w, 50)
        check("%s point, %s: and runs on the same" % (kind, name), not fw.same(later, fw.state(w)), str(fw.same(later, fw.state(w))))
    # the switch for shade on the ground goes back too
    take(snaps, w)
    w.set_ground_shade(False)
    fw.run(w, 1)
    snaps.rewind(w)
    check("%s point: the shade switch goes back" % kind, w.p.tree_ground_shade == 1 and w.forest.n.ground_shade == 1)


def again():
    """The recipe writes the choice and the switch down, and makes the same world again."""
    p = recipe.lowlands_params(16, seed=4, n0=200, capacity=4000)
    p = dataclasses.replace(p, tree_rules=1, forest_spinup=30.0, tree_settle=0.0)   # a settled start: test_tree_start.py
    w = recipe.new("lowlands", p)
    check("today's world has no such switch", "tree_shade" not in [s["key"] for s in recipe.switches(fw.world(genes=False, bonds=False, N=16, capacity=10000))])
    fw.run(w, 50)
    check("the switch is thrown once", recipe.flip(w, "tree_shade", False) and not recipe.flip(w, "tree_shade", False) and w.forest.n.ground_shade == 0)
    fw.run(w, 250)
    recipe.flip(w, "tree_shade", True)
    fw.run(w, 220)
    check("its start and both throws are written down", w.record["start"]["settings"]["tree_rules"] == 1 and [c[1:] for c in w.record["changes"]] == [["tree_shade", False], ["tree_shade", True]])
    b = recipe.rerun(w.record, w.t)
    d = savegame.differences(savegame.pack(w), savegame.pack(b))
    check("made again it is the same world", not d, str(d))
    savegame.save(w, SAVE)
    b, _ = savegame.load(SAVE)
    check("the record comes back from a save", b.record == w.record)


if __name__ == "__main__":
    parts = dict(save=save, refuse=refuse, plain=lambda: rewind_points("plain"), smooth=lambda: rewind_points("smooth"),
                 card=lambda: rewind_points("card"), recipe=again)
    print("card:", globe_gpu.GpuGlobe(fw.world(genes=False, bonds=False, N=16, capacity=10000).p).device_name)
    for part in sys.argv[1:] or parts:
        parts[part]()
    print("TREE SAVE OK" if not BAD else "TREE SAVE FAILED: %d" % len(BAD))
    sys.exit(bool(BAD))
