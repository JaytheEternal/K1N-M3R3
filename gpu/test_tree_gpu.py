# test_tree_gpu.py -- the new trees on the card (trees.wgsl, tree_world.py) against the answer key (tree_ref.py): every table, every bit.
#   python test_tree_gpu.py [part ...]     parts: days steps wild big world; no argument runs all five
# It names the card it ran on. A pass on a software driver says nothing about a real card.
import dataclasses
import sys
import time

import numpy as np

import full_world
import globe_cpu as gc
import globe_geom as gg
import globe_gpu
import tall_trees as tt
import tree_ref as tr
import tree_world

u64 = np.uint64
FULL = u64(0xFFFFFFFF)
COUNTS = ("captured", "moved", "fruit", "rot", "living", "births", "sprouts", "deaths_soil", "deaths_debt")
bad = []


def check(what, ok, note=""):
    print("ok  " if ok else "BAD ", what, note, flush=True)
    if not ok:
        bad.append(what)


def params(N, seed, **kw):
    return gc.GlobeParams(**{**dict(N=N, seed=seed, sun_total=1500.0 * (N / 64) ** 2, forests=1, forest_spinup=30.0, tree_rules=1,
                                    sun_split16=32768, F=4), **kw})


class Pair:
    """The same trees twice: on the card and by the answer key, with the same light and the same ground."""

    def __init__(self, p, geom):
        self.p, self.geom = p, geom
        self.fld = globe_gpu.FieldRig(p, geom)
        self.card = tree_world.TreeWorld(self.fld.device, p, geom, self.fld)
        self.ref = tr.TreeRef(p, geom)
        self.field = np.full((p.F, p.S), 1 << 30, u64)
        self.K = gc.sun_K(p, geom)

    def start(self):
        self.card.reset()
        d = self.card.tables()
        self.ref.T, self.ref.catch, self.ref.cover, self.ref.tick = d["ttab"].copy(), d["tcatch"].copy(), d["tcover"].copy(), d["ttick"]

    def same_start(self):
        """-> the trees of both, as they start"""
        self.start()
        cover, soil16 = self.card.rig.read()
        self.ref.start(cover, soil16)
        return [x for x in self.differences() if not x.startswith("field")]

    def step(self, t, light):
        """one step; light uint64 (S,) is what the sun puts down. Returns what differs."""
        f = self.field
        b = (light * u64(self.p.sun_split16)) >> u64(16)
        f[0] += light - b
        f[2] += b
        self.fld.set_field((f & FULL).astype(np.uint32))
        self.fld.queue.write_buffer(self.fld.light_buf, 0, np.minimum(light, FULL).astype(np.uint32))
        enc = self.fld.device.create_command_encoder()
        cp = enc.begin_compute_pass()
        self.card.encode(cp, self.fld.cur, t)
        cp.end()
        self.fld.queue.submit([enc.finish()])
        self.ref.clear()
        if t % tr.TICK == 0:
            self.ref.ticks(f, lambda ahead: gc.sun_vector(self.p, t + ahead))
        self.ref.give(f, light)
        d = self.card.read_totals()
        out = [k for k in COUNTS if d[k] != self.ref.sum[k]]
        if d["store"] != self.ref.total():
            out.append("store")
        if d["overflow"] != self.ref.overflow:
            out.append("overflow")
        return out

    def differences(self):
        d = self.card.tables()
        out = [n for r, n in enumerate(tr.ROWS) if not np.array_equal(d["ttab"][r], self.ref.T[r])]
        out += [k for k, x in (("tcatch", self.ref.catch), ("tcover", self.ref.cover)) if not np.array_equal(d[k], x)]
        out += ["tick"] * (d["ttick"] != self.ref.tick)
        got = self.fld.get_field()
        return out + ["field %d" % c for c in range(self.p.F) if not np.array_equal(got[c], (self.field[c] & FULL).astype(np.uint32))]


def light_at(pair, t, steps=1):
    return (gc.sun_light(pair.p, pair.geom, pair.K, gc.sun_vector(pair.p, t)) * u64(steps)).astype(u64)


def days():
    """Many ticks: one step a tick with the light of 43 steps, so births, deaths and growth all happen."""
    runs = ((64, 1, 700, {}), (64, 2, 300, dict(tree_ground_shade=0)), (64, 3, 300, dict(tree_k=0.372218, tree_q0=1.298, tree_soil_half=0)), (128, 1, 150, {}))
    for N, seed, ticks, kw in runs:
        pair = Pair(params(N, seed, **kw), geoms(N))
        check("N %d seed %d: same start" % (N, seed), not pair.same_start())
        seen, wrong = dict.fromkeys(COUNTS, 0), []
        for i in range(ticks):
            wrong += pair.step(i * tr.TICK, light_at(pair, i * tr.TICK, tr.TICK))
            for k in COUNTS:
                seen[k] += pair.ref.sum[k]
            pair.field = np.minimum(pair.field, u64(1 << 31))          # nobody eats here: keep the ground from filling up
            if i % 10 == 9 or wrong:
                pair.fld.set_field(pair.field.astype(np.uint32))
                wrong += pair.differences()
            if wrong:
                break
        check("N %d seed %d: %d ticks, every table" % (N, seed, ticks), not wrong, str(wrong[:8] or {k: seen[k] for k in COUNTS[5:]}))


def steps():
    """Every step for a while, as a world runs; the books of ground and trees together lose nothing."""
    for seed in (1, 2, 3):
        pair = Pair(params(64, seed), geoms(64))
        pair.start()
        wrong, lost = [], 0
        for t in range(480):
            light = light_at(pair, t)
            before = int(pair.field.sum()) + pair.ref.total()
            wrong += pair.step(t, light)
            d = pair.ref.sum
            lost += abs(before + int(light.sum()) - d["living"] - int(pair.field.sum()) - pair.ref.total())
            if t % 43 in (0, 1, 42):
                wrong += pair.differences()
            if wrong:
                break
        check("seed %d: 480 steps, every table" % seed, not wrong, str(wrong[:8]))
        check("seed %d: no energy lost or made" % seed, lost == 0, str(lost))


def wild():
    """Tables full of extreme numbers, one tick each: heaps and stores that are full, dead soil, towers and stumps, shadows from anywhere."""
    pair = Pair(params(64, 5), geoms(64))
    pair.start()
    S, rng = pair.p.S, np.random.default_rng(1)
    wrong, seen, full = [], dict.fromkeys(COUNTS, 0), 0
    for i in range(60):
        T = np.zeros((len(tr.ROWS), S), np.uint32)
        tree = rng.random(S) < 0.5
        some = lambda top: np.where(rng.random(S) < 0.1, top, np.where(rng.random(S) < 0.1, 0, (rng.random(S) ** 3 * top).astype(np.int64)))
        T[tr.SOIL] = some(tr.ONE30)
        T[tr.HEAP] = some(0xFFFFFFFF)
        for r, x in zip(tr.TRAITS, tr.TOP16):
            T[r] = some(x)
        T[tr.HEIGHT] = np.where(tree, np.minimum(some(6 << 16), T[tr.TH]), 0)
        T[tr.WOOD] = np.where(tree, tr.wood(pair.ref.n, T[tr.HEIGHT]), 0)
        most = 1 << 28 if i % 2 == 0 else 0xFFFFFFFF                    # every second time nothing may run over
        T[tr.HEAP] = np.minimum(T[tr.HEAP], most)
        for r in (tr.STORE, tr.POT, tr.SEEDS, tr.RECENT, tr.AGE):
            T[r] = np.where(tree, np.minimum(some(0xFFFFFFFF), most), 0)
        T[tr.BY] = np.where(rng.random(S) < 0.5, rng.integers(0, S, S), tr.NONE)
        d = dict(ttab=T, tcatch=np.where(tree, np.minimum(some(1 << 31), most), 0).astype(np.uint32), tcover=np.where(tree, tr.COVER, 0).astype(np.uint32),
                 ttick=int(rng.integers(1, 1000)) * 5 + (i % 3 == 2))
        pair.card.put_tables(d)
        pair.ref.T, pair.ref.catch, pair.ref.cover, pair.ref.tick = T.copy(), d["tcatch"].copy(), d["tcover"].copy(), d["ttick"]
        pair.field = np.where(rng.random((4, S)) < 0.0005, 0xFFF00000, 1 << 30).astype(u64) if i % 2 else np.full((4, S), 1 << 28, u64)
        wrong += pair.step(int(rng.integers(0, 10 ** 6)) * tr.TICK, rng.integers(0, 1 << 20, S).astype(u64)) + pair.differences()
        full += pair.ref.overflow
        for k in COUNTS:
            seen[k] += pair.ref.sum[k]
        if wrong:
            break
    check("60 wild ticks, every table", not wrong, str(wrong[:8] or {k: seen[k] for k in COUNTS[5:]}))
    check("the overflow sign was on in some of them and off in others", 0 < full < 60, str(full))
    # light that no longer fits raises the sign: from the tree's own square, and from a square in its shadow
    for name, lit, room in (("its own square", 7, 1000), ("a square in its shadow", 900, 1000), ("both, with room", 7, 1 << 30)):
        T = np.zeros((len(tr.ROWS), S), np.uint32)
        T[tr.BY], T[tr.SOIL] = tr.NONE, tr.ONE30
        T[tr.HEIGHT, 7] = T[tr.TH, 7] = 1 << 16
        T[tr.BY, 900] = 7
        d = dict(ttab=T, tcatch=np.zeros(S, np.uint32), tcover=np.zeros(S, np.uint32), ttick=5)
        d["tcatch"][7], d["tcover"][7] = 0xFFFFFFFF - room, tr.COVER
        pair.card.put_tables(d)
        pair.ref.T, pair.ref.catch, pair.ref.cover, pair.ref.tick = T.copy(), d["tcatch"].copy(), d["tcover"].copy(), d["ttick"]
        pair.field = np.full((4, S), 1 << 28, u64)
        light = np.zeros(S, u64)
        light[[7, 900] if room > 1000 else lit] = 1 << 20
        wrong = pair.step(1, light) + pair.differences()
        check("overflow sign, light from %s" % name, not wrong and bool(pair.ref.overflow) == (room == 1000), str(wrong[:8]))


def big():
    """A big planet, where rounding can put a ray a hair below the ground: only a tree may stop it. And a sun that is too strong is refused."""
    p = params(320, 5)
    pair = Pair(p, geoms(320))
    rng = np.random.default_rng(320)
    tree = rng.random(p.S) < 0.3
    T = np.zeros((len(tr.ROWS), p.S), np.uint32)
    T[tr.SOIL], T[tr.TH], T[tr.BY] = tr.ONE30, 6 << 16, tr.NONE
    T[tr.HEIGHT] = np.where(tree, rng.random(p.S) * (6 << 16), 0)
    T[tr.WOOD] = np.where(tree, tr.wood(pair.ref.n, T[tr.HEIGHT]), 0)
    T[tr.STORE] = np.where(tree, 1 << 28, 0)
    bare, shaded, wrong = 0, 0, []
    for t in (0, 1290, 2365):
        d = dict(ttab=T, tcatch=np.zeros(p.S, np.uint32), tcover=np.where(tree, tr.COVER, 0).astype(np.uint32), ttick=t // tr.TICK)
        pair.card.put_tables(d)
        pair.ref.T, pair.ref.catch, pair.ref.cover, pair.ref.tick = T.copy(), d["tcatch"].copy(), d["tcover"].copy(), d["ttick"]
        pair.field = np.full((4, p.S), 1 << 28, u64)
        wrong += pair.step(t, light_at(pair, t)) + pair.differences()
        by = pair.card.row(tr.BY)
        by = by[by != tr.NONE]
        bare, shaded = bare + int((~tree[by]).sum()), shaded + len(by)
    check("N 320: every table", not wrong, str(wrong[:8]))
    check("N 320: no ray is stopped by a bare square", bare == 0 and shaded > 100000, "%d of %d" % (bare, shaded))
    w = full_world.world(land=False, tree_rules=1, tree_every=20)
    w.set_light_mult(np.full(w.p.S, 65536, np.uint32))
    try:
        w.set_light_mult(np.full(w.p.S, 16 * 65536, np.uint32))
        check("a light map that is too strong is refused", False)
    except ValueError as e:
        check("a light map that is too strong is refused", "sun is so strong" in str(e), str(e)[:40])


def world():
    """Inside a whole world with creatures, lowlands and clouds: the energy book closes at every step, and the trees equal the answer key
    when that gets the same light."""
    for name, land, kw in (("lowlands", True, {}), ("no map, clouds", False, dict(clouds=1, cloud_seed=3, cloud_strength16=52429)), ("no shade on the ground", True, dict(tree_ground_shade=0))):
        w = full_world.world(land=land, tree_rules=1, **kw)
        d = w.tree_tables()
        light16 = np.frombuffer(w.queue.read_buffer(w.forest.rig.light), np.uint32)
        split = None if w.terrain is None else w.terrain & np.uint32(0x1FFFF)
        ref = tr.TreeRef(w.p, w.geom, light16, split)
        ref.T, ref.catch, ref.cover, ref.tick = d["ttab"].copy(), d["tcatch"].copy(), d["tcover"].copy(), d["ttick"]
        ground = np.full((4, w.p.S), 1 << 30, u64)
        wrong, worst, t0 = [], 0, time.time()
        for t in range(260):
            r = w.step()
            worst = max(worst, abs(r["error"]))
            ref.clear()
            if t % tr.TICK == 0:
                ref.ticks(ground, lambda ahead: gc.sun_vector(w.p, t + ahead))
            ref.give(ground, w.light().astype(u64))
            wrong += [k for k in COUNTS if r["forest"][k] != ref.sum[k]] + ["overflow"] * r["overflow"]
            if t % 43 in (0, 42) or wrong:
                d = w.tree_tables()
                wrong += ["T"] * (not np.array_equal(d["ttab"], ref.T)) + ["tcatch"] * (not np.array_equal(d["tcatch"], ref.catch)) \
                    + ["tcover"] * (not np.array_equal(d["tcover"], ref.cover))
            if wrong:
                break
        check("world, %s: the energy book closes at every step" % name, worst == 0, "%d, %d creatures, %.0f s" % (worst, r["n_alive"], time.time() - t0))
        check("world, %s: the trees equal the answer key" % name, not wrong, str(wrong[:6]))


def geoms(N, made={}):
    if N not in made:
        made[N] = gg.build_geom(N)
    return made[N]


if __name__ == "__main__":
    print("card:", globe_gpu.FieldRig(params(8, 1, sun_total=30.0), gg.build_geom(8)).device_name)
    for part in sys.argv[1:] or ("days", "steps", "wild", "big", "world"):
        t0 = time.time()
        globals()[part]()
        print("%s: %.0f s" % (part, time.time() - t0))
    print("TREE GPU OK" if not bad else "TREE GPU FAILED: %d" % len(bad))
    sys.exit(bool(bad))
