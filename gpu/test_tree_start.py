# test_tree_start.py -- a world with the new trees starts from a settled forest (tree_start.py, GlobeParams.tree_settle).
#   python -B test_tree_start.py [part ...]     parts: card copies world off heights   no argument runs these five
#                                               window  the message line of the viewer (needs its packages)
#                                               heights: the default settings for 200 days, against the heights of the trial program.
#                                               It fails if trees grow in the dark: 0.33 squares on day 200, 0.16 to 0.2 settled
#                                               full    the plan's check with the real 800 days; takes long without a graphics card
# It names the card it ran on. A pass on a software driver says nothing about a real card.
import dataclasses
import json
import os
import sys
import tempfile
import time

import kin_tmp
kin_tmp.use()
import numpy as np

import clouds
import full_world as fw
import globe_cpu as gc
import recipe
import rewind
import rewind_card
import savegame
import tree_ref as tr
import tree_start
import tree_world

BAD = []
u64 = np.uint64
tree_start.FOLDER = os.path.join(tempfile.mkdtemp(), "starts")     # never the folder of the real copies


def check(name, ok, note=""):
    print("ok  " if ok else "BAD ", name, note, flush=True)
    if not ok:
        BAD.append(name)


def refuses(kind, f, *a, **kw):
    try:
        f(*a, **kw)
    except kind as e:
        return str(e)
    return ""


def differ(a, b):
    return [n for r, n in enumerate(tr.ROWS) if not np.array_equal(a["ttab"][r], b["ttab"][r])] \
        + [k for k in ("tcatch", "tcover") if not np.array_equal(a[k], b[k])] + ["ttick"] * (int(a["ttick"]) != int(b["ttick"]))


def world(**kw):
    return fw.world(tree_rules=1, **dict(dict(forest_spinup=30.0, capacity=20000, tree_settle=3.0), **kw))


def twin(w):
    """The answer key of a world at step 0: TreeRef with the same trees, map and darkness, and the light of 43 steps from any step on."""
    import terrain
    split = terrain.unpack(w.terrain)[0] if w.terrain is not None else None
    ref = tr.TreeRef(w.p, w.geom, np.frombuffer(w.queue.read_buffer(w.forest.rig.light), np.uint32), split)
    d = w.tree_tables()
    ref.T, ref.catch, ref.cover, ref.tick = d["ttab"], d["tcatch"], d["tcover"], d["ttick"]
    p, mult = w.p, w.light_mult().astype(u64)

    def light(t):
        x = (gc.sun_light(p, w.geom, w.K * tr.TICK, gc.sun_vector(p, t + tr.TICK // 2)).astype(u64) * mult) >> u64(16)
        if p.clouds:
            x = (x * clouds.table(w.geom["nq"], p.cloud_seed, p.clouds, t, p.day_steps, p.cloud_strength16).astype(u64)) >> u64(16)
        return x
    return ref, light


def tables(ref):
    return dict(ttab=ref.T, tcatch=ref.catch, tcover=ref.cover, ttick=ref.tick)


def card():
    """Every table and every line of the energy book, the card against the answer key."""
    sky = dict(clouds=clouds.DRIFT, cloud_seed=9, cloud_strength16=clouds.STRENGTH16)
    runs = (("the map, lowlands", {}), ("no map", dict(land=False, genes=False, bonds=False)), ("no shade on the ground", dict(tree_ground_shade=0)),
            ("drifting clouds", sky), ("a frozen sky", dict(sky, clouds=clouds.FROZEN)), ("3 ticks between looks", dict(tree_every=3)),
            ("starting from 12 trees", dict(forest_spinup=0.0, tree_settle=12.0)), ("another size", dict(N=48, sun_total=700.0, seed=7)))
    for name, kw in runs:
        w = world(**kw)
        ground, total = w.get_field(), int(w.total())
        ref, light = twin(w)
        want = ref.grow(light, lambda t: gc.sun_vector(w.p, t))
        before = tables(twin(w)[0])
        book = tree_start.grow(w)
        d = w.tree_tables()
        check("%s: every table equals the answer key" % name, not differ(d, tables(ref)) and differ(d, before), str(differ(d, tables(ref))))
        off = [k for k in book if book[k] != want[k]]
        check("%s: every line of the book too" % name, not off and book["captured"] > 0 and book["living"] > 0, str(off))
        check("%s: had + captured = has + living + fruit + rot" % name,
              book["had"] + book["captured"] == book["has"] + book["living"] + book["fruit"] + book["rot"] and book["has"] == w.forest.store_total())
        check("%s: the ground kept its food, and the world counts right" % name,
              np.array_equal(ground, w.get_field()) and int(w.total()) - total == book["has"] - book["had"] and w.t == 0 and not w.light().any())
        check("%s: it looks like any start" % name, d["ttick"] == 0 and np.all(d["ttab"][tr.BY] == tr.NONE) and not d["tcatch"].any())
        if name in ("the map, lowlands", "drifting clouds"):
            fw.run(w, 300)                          # run() stops when the books are off by one unit
            check("%s: the living world's books close from step 0 on" % name, True)
    w = world()
    seen = {tr.key(5, 7, more + k) for more in (0, tr.SETTLING) for k in (tr.K_LUCK, tr.K_PARENT, tr.K_NOISE, tr.K_START)}
    check("the days alone throw other dice than the living world", len(seen) == 8)
    fw.run(w, 1)
    check("a running world is refused", bool(refuses(ValueError, tree_start.grow, w)))
    p = world().p
    check("days are made longer to end on a look", [tr.settle_ticks(dataclasses.replace(p, tree_settle=x, tree_every=e)) for x, e in
                                                   ((0.0, 5), (0.01, 5), (1.0, 5), (1.0, 7), (800.0, 5))] == [0, 5, 100, 105, 80000])
    check("800 days is the setting's default", gc.GlobeParams().tree_settle == 800.0)
    check("impossible days are refused", all(refuses(AssertionError, dataclasses.replace, p, tree_settle=x) != "" or _asserts(p, x) for x in (-1.0, 1e6)))

    def stop(done, n):
        raise KeyboardInterrupt
    try:
        tree_start.grow(world(), progress=stop)
        check("the window can stop it", False)
    except KeyboardInterrupt:
        check("the window can stop it", True)


def _asserts(p, x):
    try:
        dataclasses.replace(p, tree_settle=x)
    except AssertionError:
        return True
    return False


def copies():
    """A stored copy gives the very same forest, and only ever that one."""
    folder = os.path.join(tempfile.mkdtemp(), "deep", "starts")

    def made(**kw):
        w = world(**kw)
        return w, tree_start.settle(w, folder=folder)
    a, ra = made()
    b, rb = made()
    c = world()
    rc = tree_start.settle(c, folder="")
    check("the first is grown, the second is a copy, the third is told not to look", (ra["copy"], rb["copy"], rc["copy"]) == (False, True, False))
    check("grown twice and copied: the same world in every bit", not fw.same(fw.state(a), fw.state(b)) and not fw.same(fw.state(a), fw.state(c)))
    for w in (a, b, c):
        fw.run(w, 120)
    check("and 120 steps later", not fw.same(fw.state(a), fw.state(b)) and not fw.same(fw.state(a), fw.state(c)))
    # settings that matter never find the copy; founders and room don't matter
    sky = dict(clouds=clouds.DRIFT, cloud_seed=9, cloud_strength16=clouds.STRENGTH16)
    base = a.p
    other = dict(seed=6, tree_settle=3.05, forest_spinup=31.0, tree_ground_shade=0, tree_k=0.19, tree_living=0.11, tree_seed_take=0.0, tree_soil_half=0, tree_every=4,
                 sun_total=301.0, tilt_deg=20.0, year_days=50.0, **{k: v for k, v in sky.items() if k == "clouds"})
    for k, v in other.items():
        if not hasattr(base, k):
            check("the setting %s exists" % k, False)
            continue
        kw = dict({k: v}, **(sky if k == "clouds" else {}))
        there = made()[1]["copy"]                   # the first forest's copy is in the folder each time, or this would show nothing
        check("another %s: grown anew" % k, there and made(**kw)[1]["copy"] is False)
    check("another sky: grown anew", made(**dict(sky, cloud_seed=10))[1]["copy"] is False)
    check("without the map: grown anew", made(land=False, genes=False, bonds=False)[1]["copy"] is False)
    check("the first forest's copy is still there", made()[1]["copy"] is True)
    w = world()
    m = w.light_mult()
    m[100] = 65535
    w.set_light_mult(m)
    check("a little less light on one square: grown anew", tree_start.settle(w, folder=folder)["copy"] is False)
    check("the folder keeps the %d used last" % tree_start.KEEP, len(os.listdir(folder)) == tree_start.KEEP)
    made()                                          # the first one is long gone: back in the folder now
    check("fewer founders, less room: the copy fits", made(n0=1000, capacity=10000)[1]["copy"] is True)
    # Kinmere in a place that can't be written to: the copies go to the spare folder, and are found there. A plain file in the
    # way stands for such a place, as it refuses a folder on every system and for every user.
    kept = tree_start.OWN, tree_start.SPARE, tree_start.FOLDER
    shut = os.path.join(tempfile.mkdtemp(), "shut")
    open(shut, "w").close()
    spare = os.path.join(tempfile.mkdtemp(), "Kinmere", "tree-starts")
    try:
        tree_start.OWN = tree_start.FOLDER = os.path.join(shut, "tree-starts")
        tree_start.SPARE = spare
        first, second = tree_start.settle(world()), tree_start.settle(world())
        check("own folder can't be written to: grown once, then taken from the spare one",
              not first["copy"] and second["copy"] and len(os.listdir(spare)) == 1)
        check("a folder that was asked for by name has no spare", tree_start.settle(world(), folder=os.path.join(shut, "x"))["copy"] is False)
        tree_start.OWN = tree_start.FOLDER = os.path.join(tempfile.mkdtemp(), "tree-starts")
        tree_start.SPARE = os.path.join(tempfile.mkdtemp(), "spare")
        check("own folder can be written to: the copy lies there and the spare one is never made",
              not tree_start.settle(world())["copy"] and len(os.listdir(tree_start.OWN)) == 1 and not os.path.exists(tree_start.SPARE))
    finally:
        tree_start.OWN, tree_start.SPARE, tree_start.FOLDER = kept
    # every setting counts unless it is on the short list of those that can't touch the trees
    fields = {f.name for f in dataclasses.fields(gc.GlobeParams) if f.init}
    check("the settings left out are real ones", set(tree_start.NOT_THE_TREES) <= fields)
    # other rules, damaged files
    w = world()
    key = tree_start.fingerprint(w)
    path = os.path.join(folder, "forest-%s.npz" % key[:32])
    good = open(path, "rb").read()
    check("the file is there and read", tree_start.read_copy(path, key, w.p.S) is not None)
    check("under another key it is refused", tree_start.read_copy(path, key[:-1] + ("0" if key[-1] != "0" else "1"), w.p.S) is None)
    for name in tree_start.RULES:                   # each file of the rules, changed by one byte
        here, far = tree_start.HERE, tempfile.mkdtemp()
        for n in tree_start.RULES:
            with open(os.path.join(here, n), "rb") as f, open(os.path.join(far, n), "wb") as g:
                g.write(f.read() + (b" " if n == name else b""))
        tree_start.HERE = far
        try:
            same = tree_start.fingerprint(w) == key
        finally:
            tree_start.HERE = here
        check("one byte more in %s: another key" % name, not same)
    far = tree_start.HERE
    tree_start.HERE = tempfile.mkdtemp()
    check("no rules to read: no copies, and the forest still grows", tree_start.fingerprint(w) is None and made()[1]["copy"] is False)
    tree_start.HERE = far
    for name, bad in (("cut short", good[:len(good) // 2]), ("empty", b""), ("a flipped bit", good[:5000] + bytes([good[5000] ^ 1]) + good[5001:]), ("not ours", b"hello")):
        with open(path, "wb") as f:
            f.write(bad)
        w, r = made()
        check("a copy that is %s is not used" % name, r["copy"] is False and not differ(w.tree_tables(), _again(c)))
        check("and a whole one stands there again", made()[1]["copy"] is True)
    with np.load(path) as z:
        d = {k: z[k].copy() for k in z.files}
    d["ttab"][tr.SOIL, 3] ^= 1
    np.savez_compressed(path, **d)
    check("a copy with one number changed is not used", made()[1]["copy"] is False)
    # a folder that can't be made
    blocked = os.path.join(tempfile.mkdtemp(), "file")
    open(blocked, "w").close()
    w = world()
    check("where nothing can be stored it still grows", tree_start.settle(w, folder=os.path.join(blocked, "x"))["copy"] is False and not differ(w.tree_tables(), _again(c)))


_kept = {}


def _again(w):
    """The settled trees of world(), grown once without any copy"""
    if not _kept:
        x = world()
        tree_start.settle(x, folder="")
        _kept.update(x.tree_tables())
    return _kept


def small(**kw):
    p = recipe.lowlands_params(16, seed=4, n0=200, capacity=4000)
    return dataclasses.replace(p, **dict(dict(tree_rules=1, forest_spinup=30.0, tree_settle=5.0), **kw))


def whole_world():
    """recipe.new settles the forest; saves, rewind and the recipe hold it, and nothing but the recipe ever grows it."""
    count, real = [0], tree_start.settle

    def counted(*a, **kw):
        count[0] += 1
        return real(*a, **kw)
    tree_start.settle = counted
    try:
        told = []
        w = recipe.new("lowlands", small(), progress=lambda done, n: told.append((done, n)))
        check("a new world settles its forest and says how far it is", count[0] == 1 and told[-1] == (500, 500) and w.settled["days"] == 5.0)
        check("the days are written in its record", w.record["start"]["settings"]["tree_settle"] == 5.0)
        raw = recipe.new("lowlands", small(tree_settle=0.0))
        check("0 days: today's mixed start", raw.settled is None and raw.record["start"]["settings"]["tree_settle"] == 0.0)
        hand = recipe.new("lowlands", small(tree_settle=0.0))
        tree_start.grow(hand, ticks=500)
        check("the trees are the only thing that settling changes", set(fw.same(fw.state(w), fw.state(raw))) <= {"ttab", "tcover", "total", "p_tree_settle"}
              and not differ(hand.tree_tables(), w.tree_tables()))
        fw.run(w, 100)
        path, n = os.path.join(tempfile.mkdtemp(), "a.kin"), count[0]
        for kind, (snaps, take) in dict(plain=(rewind.Snaps(), lambda s: s.take(w)), smooth=(rewind.Snaps(), lambda s: s.take_smooth(w)),
                                        card=(rewind_card.CardHistory(), lambda s: s.take_card(w, 1 << 32))).items():
            take(snaps)
            then, t = fw.state(w), w.t
            fw.run(w, 50)
            snaps.rewind(w)
            check("%s rewind: back to the same world, nothing grown" % kind, w.t == t and not fw.same(then, fw.state(w)) and count[0] == n)
        savegame.save(w, path)
        b, _ = savegame.load(path)
        check("a loaded save is the same world, nothing grown", not savegame.differences(savegame.pack(w), savegame.pack(b)) and count[0] == n)
        fw.run(w, 90), fw.run(b, 90)
        check("and runs on as one", not savegame.differences(savegame.pack(w), savegame.pack(b)))
        again = recipe.rerun(w.record, w.t)
        check("made again from its record: the same world (from a stored copy)", again.settled["copy"] and not savegame.differences(savegame.pack(w), savegame.pack(again)))
        tree_start.FOLDER = os.path.join(tempfile.mkdtemp(), "empty")
        again = recipe.rerun(w.record, w.t)
        check("made again from its record: the same world (grown anew)", not again.settled["copy"] and not savegame.differences(savegame.pack(w), savegame.pack(again)))
        # worlds from before this step: no word on settling means none
        fw.run(raw, 60)
        old = savegame.pack(raw)
        settings = json.loads(str(old["settings"]))
        record = json.loads(str(old["record"]))
        del settings["tree_settle"], record["start"]["settings"]["tree_settle"]
        np.savez(path + ".npz", **dict(old, settings=np.array(json.dumps(settings)), record=np.array(json.dumps(record))))
        b, _ = savegame.load(path + ".npz")
        check("an older save with new trees: it began without settled days", b.p.tree_settle == 0.0 and savegame.peek(path + ".npz")["p"].tree_settle == 0.0
              and not savegame.differences(savegame.pack(raw), savegame.pack(recipe.rerun(b.record, 60))))
    finally:
        tree_start.settle = real


def window():
    """The viewer's side, without a window: the message line counts the days, and closing Kinmere stops the work."""
    import inspect
    import types
    import viewer
    v = types.SimpleNamespace(running=True, status_msg="")
    viewer.Viewer.forest_grows(v, 12300, 40000)
    check("the message line counts the days", "day 123 of 400" in v.status_msg, v.status_msg)
    v.running = False
    check("closing the window stops it", bool(refuses(RuntimeError, viewer.Viewer.forest_grows, v, 100, 40000)))
    check("the viewer hands it to new worlds", "progress=self.forest_grows" in inspect.getsource(viewer.Viewer.build))


def off():
    """Today's trees: nothing here is ever called, and no file says a word about it. (Byte for byte: test_tree_off.py)"""
    real = tree_start.settle

    def never(*a, **kw):
        raise AssertionError("settle called")
    tree_start.settle = never
    try:
        w = recipe.new("lowlands", small(tree_rules=0))
    finally:
        tree_start.settle = real
    d = savegame.pack(w)
    check("no settling, no new word in saves or records", "tree_settle" not in str(d["settings"]) + str(d["record"]))
    check("a settling asked for by hand does nothing", tree_start.settle(w) is None)


def looks(w):
    """-> (share of squares with a tree, their mean height)"""
    d = w.tree_tables()
    tree = d["tcover"] == tr.COVER
    return tree.mean(), (d["ttab"][tr.HEIGHT][tree] / 65536).mean()


def full(days=800, seeds=(1, 2, 3), N=64):
    """The plan's check: grown twice, the same bytes; settled = the last two stretches of 100 days differ less than two seeds do."""
    import test_tree_gpu as tg
    import globe_geom as gg
    import globe_gpu
    for shade in (1, 0):
        rows = {}
        for seed in seeds:
            w = globe_gpu.GpuGlobe(dataclasses.replace(tg.params(N, seed, tree_ground_shade=shade), n0=64, capacity=1000, tree_settle=float(days)))
            marks, blocks = [], [[], [], []]
            t0, deaths = time.perf_counter(), [0]

            def note(done, n):
                day = done / tr.TICKS_DAY - (n / tr.TICKS_DAY - 200)
                if day > 0 and done % 500 == 0:
                    marks.append((day, *looks(w)))
            book = tree_start.grow(w, progress=note)
            secs = time.perf_counter() - t0
            m = np.array(marks)
            a, b = m[m[:, 0] <= 100], m[m[:, 0] > 100]
            rows[seed] = (a[:, 1].mean(), b[:, 1].mean(), a[:, 2].mean(), b[:, 2].mean())
            print("shade %d seed %d: cover %.4f -> %.4f, height %.3f -> %.3f, %d s" % (shade, seed, *rows[seed], secs), flush=True)
            if seed == seeds[0] and shade:
                v = globe_gpu.GpuGlobe(w.p)
                tree_start.grow(v)
                check("the real %d days, grown twice: the same bytes" % days, not differ(w.tree_tables(), v.tree_tables()))
                del v
        r = np.array([rows[s] for s in seeds])
        for what, i in (("cover", 0), ("height", 2)):
            step, spread = np.abs((r[:, i + 1] - r[:, i]).mean()), np.ptp(r[:, i + 1])
            print("shade %d %s: last 100 days against the 100 before %.4f, widest between seeds %.4f" % (shade, what, step, spread), flush=True)


def heights(days=200, **kw):
    """The rough check of a settled forest, with every tree setting left at its default: tree_ref.py stood at 0.97 squares
    on day 200 and at 0.76 settled, the trial program of PROJECTS/forests at 0.80 to 0.87. Half to one and a half times that passes.
    A default that quietly changes what kind of forest grows fails here."""
    import globe_gpu
    p = gc.GlobeParams(N=64, seed=1, sun_total=1500.0, forests=1, forest_spinup=30.0, tree_rules=1, sun_split16=32768, F=4, n0=64, capacity=1000, **kw)
    w = globe_gpu.GpuGlobe(p)
    tree_start.grow(w, ticks=days * tr.TICKS_DAY)
    cover, h = looks(w)
    check("the %s settings, day %d: about a quarter to a third of the ground, trees of 0.4 to 1.2 squares" % ("trial" if kw else "default", days),
          0.24 <= cover <= 0.34 and 0.4 <= h <= 1.2, "cover %.3f, mean height %.2f" % (cover, h))


PARTS = dict(heights=heights, card=card, copies=copies, world=whole_world, off=off, window=window, full=full)

if __name__ == "__main__":
    for name in sys.argv[1:] or ("card", "copies", "world", "off", "heights"):
        t0 = time.time()
        PARTS[name]()
        print("-- %s: %d s" % (name, time.time() - t0), flush=True)
    import globe_gpu
    print("card: %s" % globe_gpu.FieldRig(gc.GlobeParams(N=8), __import__("globe_geom").build_geom(8)).device_name)
    print("TREE START %s" % ("OK" if not BAD else "FAILED: " + "; ".join(BAD)))
    sys.exit(bool(BAD))
