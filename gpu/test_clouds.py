# test_clouds.py -- drifting clouds in the sim (spec CLOUDS, part A). Needs the graphics card. One small world at a time.
# --part 1 processor, 2 graphics card, 3 the switch; no part = all.        python -B test_clouds.py --ref   writes clouds_ref.json (only with the code BEFORE clouds)
import dataclasses
import gc as pygc
import json
import os
import sys
import tempfile

import numpy as np

import clouds
import full_world as fw
import globe_cpu as gc
import kin_tmp
import recipe
import rewind
import savegame

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.join(HERE, "clouds_ref.json")
NEW = ("clouds", "cloud_seed", "cloud_strength16", "luck")
BAD = []


def want(name, ok, more=""):
    print("ok  " if ok else "FAIL", name, more if not ok else "", flush=True)
    if not ok:
        BAD.append(name)


def refused(name, f, *a, **k):
    try:
        f(*a, **k)
    except (ValueError, AssertionError):
        want(name, True)
        return
    want(name, False, "nothing was raised")


def plain(kind="gpu", **kw):
    """A small world without forests, brains and map, as both kinds of world know it."""
    base = dict(N=16, F=4, n0=600, capacity=8000, seed=3, sun_total=1500.0)
    return savegame.make(kind, gc.GlobeParams(**dict(base, **kw)))


def settings_free(state):
    return dict((k, v) for k, v in state.items() if not k.startswith("p_"))


def cpu_print(w, n):
    """Fingerprint of a processor world after n steps, books checked."""
    for _ in range(n):
        r = w.step()
        assert r["error"] == 0 and not r["overflow"], r
    return fw.hashlib.md5(w.get_parts().tobytes() + w.get_field().tobytes()).hexdigest()


def reference():
    w = fw.world()
    fw.run(w, 150)
    d = settings_free(fw.state(w))
    d["light"] = fw.hashlib.md5(w.light().tobytes()).hexdigest()
    d["cpu"] = cpu_print(plain("cpu"), 60)
    return json.loads(json.dumps(d))


# ---------------------------------------------------------------- the groups

def g_settings():
    p = gc.GlobeParams()
    want("four new settings, all 0", all(getattr(p, n, None) == 0 for n in NEW))
    for kw in (dict(clouds=3), dict(clouds=-1), dict(cloud_seed=-1), dict(cloud_seed=2 ** 32), dict(luck=-1), dict(luck=2 ** 32),
               dict(cloud_strength16=-1), dict(cloud_strength16=16 * 65536 + 1)):
        refused("refused: %s" % kw, gc.GlobeParams, **kw)
    gc.GlobeParams(clouds=2, cloud_seed=2 ** 32 - 1, luck=2 ** 32 - 1, cloud_strength16=16 * 65536)


def g_processor():
    want("processor: off is today, byte for byte", cpu_print(plain("cpu"), 60) == json.load(open(REF))["cpu"])
    w = plain("cpu")
    want("processor: light_mult is 65536 everywhere", np.array_equal(w.light_mult(), np.full(w.p.S, 65536, np.uint32)))
    want("processor: no clouds, 65536 everywhere", bool(np.all(w.cloud_table() == 65536)))
    for mode in (1, 2):
        w = plain("cpu")
        w.t = 30
        w.set_clouds(mode, seed=7)
        for _ in range(30):
            t = w.t
            key = clouds.table(w.geom["nq"], 7, mode, t, w.p.day_steps, w.p.cloud_strength16)
            same = np.array_equal(w.cloud_table(), key)
            x = (gc.sun_light(w.p, w.geom, w.K, gc.sun_vector(w.p, t)) * key.astype(np.uint64)) >> np.uint64(16)
            r = w.step()
            if not same or r["sun_in"] != int(x.sum()) or r["error"] != 0:
                want("processor: mode %d step %d" % (mode, t), False, "table %s, sun_in %d, not %d" % (same, r["sun_in"], int(x.sum())))
                break
    want("processor: clouds dim the sun", not any(n.startswith("processor: mode") for n in BAD))
    want("processor: frozen strength", w.p.cloud_strength16 == clouds.strength_frozen(w.p, w.geom, w.K, w.light_mult(), 7))
    w.set_clouds(0)
    want("processor: off keeps seed and strength", w.p.clouds == 0 and w.p.cloud_seed == 7 and w.p.cloud_strength16 > 0)
    refused("processor: mode 3", w.set_clouds, 3)
    want("processor: luck leaves the empty ground alone", cpu_print(plain("cpu", n0=0), 40) == cpu_print(plain("cpu", n0=0, luck=5), 40))
    want("processor: luck changes the creatures", cpu_print(plain("cpu"), 40) != cpu_print(plain("cpu", luck=5), 40))


def g_off():
    got, ref = reference(), json.load(open(REF))
    bad = sorted(k for k in set(got) | set(ref) if got.get(k) != ref.get(k))
    want("off is today, byte for byte", bad == [], str(bad))


def g_table():
    w = plain(N=32)
    want("no clouds: 65536 everywhere", bool(np.all(w.cloud_table() == 65536)))
    middle = 0
    for seed in (1, 2, 7):
        for mode in (clouds.DRIFT, clouds.FROZEN):
            w.set_clouds(mode, seed=seed, strength16=clouds.STRENGTH16)
            for t in (0, 42, 43, 4299, 4300, 1000003):
                w.t = t
                got = w.cloud_table()
                key = clouds.table(w.geom["nq"], seed, mode, t, w.p.day_steps, clouds.STRENGTH16)
                same = got.shape == key.shape and np.array_equal(got, key)
                if not same:
                    want("table: seed %d mode %d step %d" % (seed, mode, t), False,
                         "%d squares differ" % int((np.asarray(got).ravel() != key).sum()))
                middle += int((clouds.shade(w.geom["nq"], *clouds.words(seed, mode, t, w.p.day_steps)) == clouds.THRU16).sum())
    want("the card's table equals clouds.table", not any(n.startswith("table:") for n in BAD))
    want("the middle of a cloud was looked at", middle > 0)
    w.t = 100
    w.set_clouds(1)
    want("defaults: the world's seed and STRENGTH16", (w.p.clouds, w.p.cloud_seed, w.p.cloud_strength16) == (1, 3, clouds.STRENGTH16))
    for k in (0, 16 * 65536):
        w.set_clouds(1, seed=9, strength16=k)
        want("strength %d" % k, np.array_equal(w.cloud_table(), clouds.table(w.geom["nq"], 9, 1, 100, w.p.day_steps, k)))
    w.set_clouds(1, seed=9, strength16=70000)
    want("right straight after set_clouds", np.array_equal(w.cloud_table(), clouds.table(w.geom["nq"], 9, 1, 100, w.p.day_steps, 70000)))
    w.set_clouds(0)
    want("off keeps seed and strength", (w.p.clouds, w.p.cloud_seed, w.p.cloud_strength16) == (0, 9, 70000)
         and bool(np.all(w.cloud_table() == 65536)))
    refused("mode 3", w.set_clouds, 3)
    w.set_clouds(2, seed=4)
    key = clouds.strength_frozen(w.p, w.geom, w.K, w.light_mult(), 4)
    want("frozen: its own strength", w.p.cloud_strength16 == key, "%s, not %s" % (w.p.cloud_strength16, key))


def g_light():
    for mode in (clouds.DRIFT, clouds.FROZEN):
        w = fw.world()
        before = w.light_mult()
        w.set_clouds(mode, seed=2)
        m = before.astype(np.uint64)
        for _ in range(90):
            t = w.t
            r = w.step()
            if t % 15 == 0 or t in (42, 43):
                x = (gc.sun_light(w.p, w.geom, w.K, gc.sun_vector(w.p, t)) * m) >> np.uint64(16)
                ct = clouds.table(w.geom["nq"], 2, mode, t, w.p.day_steps, w.p.cloud_strength16).astype(np.uint64)
                x = (x * ct) >> np.uint64(16)
                if not np.array_equal(w.light().astype(np.uint64), x) or int(x.sum()) != r["sun_in"]:
                    want("light: mode %d step %d" % (mode, t), False)
            if r["error"] != 0 or r["overflow"]:
                want("light: books of step %d" % t, False, "error %d" % r["error"])
                break
        want("mode %d: light = sun x map x clouds, books at 0" % mode, not any(n.startswith("light:") for n in BAD))
        want("mode %d: the map's own light is untouched" % mode, np.array_equal(before, w.light_mult()))
        want("mode %d: lowlands stay dark" % mode, bool((before == 0).any()) and int(w.light()[before == 0].max()) == 0)
        del w


def g_cpu():
    """Clouds and luck on the processor and on the card: the same world, step by step."""
    for kw, mode in ((dict(), 1), (dict(luck=5), 2), (dict(luck=5), 0)):
        a, b = plain("cpu", **kw), plain("gpu", **kw)
        for w in (a, b):
            w.t = 20
            if mode:
                w.set_clouds(mode, seed=7)
        for _ in range(60):
            ra, rb = a.step(), b.step()
        same = (np.array_equal(a.get_parts(), b.get_parts()) and np.array_equal(a.get_field(), b.get_field())
                and np.array_equal(a.cloud_table(), b.cloud_table()) and ra["sun_in"] == rb["sun_in"] and ra["error"] == rb["error"] == 0)
        want("processor = card, clouds %d, %s" % (mode, kw or "luck 0"), same and a.p == b.p)
        del a, b


def g_save():
    for luck in (0, 1):
        w = fw.world(luck=luck)
        w.set_clouds(1, seed=2)
        path = os.path.join(tempfile.gettempdir(), "test_clouds.npz")
        snaps = rewind.Snaps()
        fw.run(w, 60)                       # in the middle of the update that began at 43
        savegame.save(w, path)
        snaps.take(w)
        table60 = w.cloud_table()
        w.set_clouds(0)                     # a switch at the very step of the snapshot
        fw.run(w, 10)
        snaps.take(w)
        w.set_clouds(1, seed=5, strength16=80000)
        fw.run(w, 30)
        want("luck %d: rewind to 70: clouds off again" % luck, snaps.rewind(w) == 70 and w.p.clouds == 0 and bool(np.all(w.cloud_table() == 65536)))
        want("luck %d: rewind to 60: the old sky is back" % luck, snaps.rewind(w) == 60 and (w.p.clouds, w.p.cloud_seed) == (1, 2)
             and np.array_equal(w.cloud_table(), table60))
        fw.run(w, 50)
        a = savegame.pack(w)
        del w, snaps
        w, _ = savegame.load(path)
        want("luck %d: right straight after a load" % luck, w.p.luck == luck and np.array_equal(w.cloud_table(), table60))
        del w
        w, _ = savegame.load(path)          # again, and now a step comes first: nobody has read the table
        fw.run(w, 50)
        d = savegame.differences(a, savegame.pack(w))
        want("luck %d: rewound = loaded, 50 steps on" % luck, d == [], str(d))
        if luck:
            refused("rewind settings: another luck", w.put_settings, dataclasses.replace(w.p, luck=2))
        del w
        os.remove(path)


def g_luck():
    """The same start; other dice for the creatures, the same forest."""
    got = {}
    for name, luck, mode in (("today", 0, 0), ("luck", 1, 0), ("clouds", 0, 1), ("frozen", 0, 2)):
        w = fw.world(luck=luck)
        if mode:
            w.set_clouds(mode, seed=2)
        s0, x = settings_free(fw.state(w)), w.read_senses()
        fw.run(w, 100)
        got[name] = (s0, x, settings_free(fw.state(w)))
        del w
    want("luck: the same start", got["today"][0] == got["luck"][0])
    want("luck: the senses of step 0 use the new dice", not np.array_equal(got["today"][1], got["luck"][1]))
    want("luck: other creatures after 100 steps", got["today"][2]["parts"] != got["luck"][2]["parts"])
    want("luck: other brains after 100 steps", got["today"][2]["living_weights"] != got["luck"][2]["living_weights"])
    for name in ("luck", "clouds", "frozen"):
        want("%s: the same forest cover and map" % name, all(got["today"][2][k] == got[name][2][k] for k in ("cover", "tick", "map", "sun")))
    want("clouds change the ground", got["today"][2]["field"] != got["clouds"][2]["field"] != got["frozen"][2]["field"])


def g_switch():
    def offer(w):
        return dict((s["key"], (s["name"], s["on"])) for s in recipe.switches(w)).get("clouds")
    w = recipe.new("lowlands", recipe.lowlands_params(32, seed=7))
    want("the switch is offered, off", offer(w) == ("Drifting clouds", False))
    flips = {20: True, 60: False, 100: True}
    while w.t < 150:
        if w.t in flips:
            want("switched at %d" % w.t, recipe.flip(w, "clouds", flips[w.t]) and not recipe.flip(w, "clouds", flips[w.t]))
        assert w.step()["error"] == 0
    on = [7, clouds.STRENGTH16]
    want("written down", w.record["changes"] == [[20, "clouds", on], [60, "clouds", False], [100, "clouds", on]], str(w.record["changes"]))
    a = savegame.pack(w)
    del w
    pygc.collect()
    b = savegame.pack(recipe.rerun(json.loads(str(a["record"])), 150))
    d = savegame.differences(a, b)
    want("made again from its record", d == [] and json.loads(str(a["record"])) == json.loads(str(b["record"])), str(d))
    w = plain()
    w.set_clouds(1, seed=8, strength16=70000)
    recipe.flip(w, "clouds", False)
    recipe.flip(w, "clouds", True)
    want("on again: the seed and strength it had", w.record["changes"][-1] == [0, "clouds", [8, 70000]], str(w.record["changes"]))
    w.set_clouds(2)
    want("a frozen sky does not offer it", offer(w) is None)
    want("nor does the processor's world", offer(plain("cpu")) is None)

    def rec(key, value):
        return dict(rules="0.3.6", start=None, changes=[[5, key, value]])
    recipe.check(rec("clouds", [1, 2]))
    recipe.check(rec("clouds", False))
    recipe.check(rec("sharing", True))
    for key, value in (("clouds", True), ("clouds", 1), ("clouds", [1]), ("clouds", [1, 2, 3]), ("clouds", [1, 2.0]), ("clouds", [True, 2]),
                       ("clouds", [-1, 2]), ("clouds", [2 ** 32, 2]), ("clouds", [1, 16 * 65536 + 1]), ("sharing", [1, 2])):
        refused("damaged record: %s %s" % (key, value), recipe.check, rec(key, value))


PARTS = ((g_settings, g_processor), (g_off, g_table, g_light, g_cpu, g_save, g_luck), (g_switch,))


def main():
    kin_tmp.use()
    if "--ref" in sys.argv:
        json.dump(reference(), open(REF, "w"), indent=1, sort_keys=True)
        print("REFERENCE WRITTEN")
        return 0
    parts = PARTS if "--part" not in sys.argv else PARTS[int(sys.argv[sys.argv.index("--part") + 1]) - 1:][:1]
    for g in [g for part in parts for g in part]:
        pygc.collect()
        try:
            g()
        except Exception as e:   # one broken group must not hide the others
            tb = e.__traceback__
            while tb.tb_next is not None:
                tb = tb.tb_next
            want("%s stopped" % g.__name__, False, "%s: %s (%s line %d)" % (type(e).__name__, str(e)[:300],
                 os.path.basename(tb.tb_frame.f_code.co_filename), tb.tb_lineno))
    print("CLOUDS OK" if not BAD else "CLOUDS FAILED %d" % len(BAD))
    return 1 if BAD else 0


if __name__ == "__main__":
    sys.exit(main())
