# test_tree_ref.py -- the whole-number trees (tree_ref.py) against the rules in decimals (PROJECTS/forests/forest_alone.py).
#   python -B test_tree_ref.py          every rule from the same start, the energy book, full numbers (about 3 minutes)
#   python -B test_tree_ref.py --long   6 seeds over 200 days, both ways (about 20 minutes on 4 cores)
# The rules that forest_alone.py does not have, and what the comparison with it does not look at (births, heaps, the switches, the
# start), are in rules(): worked out there from the spec, not from tree_ref.py.
# Processor only. Ends with TREE REF OK.
import inspect
import json
import multiprocessing
import os
import sys
import textwrap

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "PROJECTS", "forests")]
import forest_alone as fa      # first: it keeps numpy to one core and stands in for wgpu
import numpy as np

import forest_ref as fr
import globe_cpu as gc
import globe_geom as gg
import tall_trees as tt
import tree_ref as tr

# The limits, written down before the first comparison. A height is rounded to 1/65536 of a square, so wood k*h^2 may be off by
# 2*k*h / 131072 = 0.00002 u at height 6; reserve and costs are shares of it. The seeds around a square are counted in
# 1/2^20 of q0, so a chance (at most 0.1) may be off by 2 parts in 2^20. One update may not move further apart than this:
LIMIT = dict(s=6e-5, f=6e-5, q=6e-5, w=6e-5, h=3 / 65536, a=1e-5, soil=1e-8, light=1e-6, chance=2e-7)
# The trial program let a tree grow at night too. The rule since: only while it gets light. It learns that here, its own file stays as it was
OLD, NEW = "g = live & (h < goal) & (s > R) ", "g = live & (e > 0) & (h < goal) & (s > R) "
source = textwrap.dedent(inspect.getsource(fa.World.energy))
assert source.count(OLD) == 1, "forest_alone.py has changed: look at the rule for growing again"
exec(source.replace(OLD, NEW), fa.__dict__, learned := {})
fa.World.energy = learned["energy"]
PRICE = dict(k=0.186109, E0=1.016091, Q0=1.074)
fails = []


def check(name, ok, more=""):
    print(("ok    " if ok else "FAIL  ") + name + ("  " + str(more) if more != "" else ""), flush=True)
    if not ok:
        fails.append(name)


def params(seed=1, **more):
    return gc.GlobeParams(**{**dict(N=64, F=4, n0=0, capacity=1000, seed=seed, sun_total=1500.0, forests=1, tree_rules=1,
                                    sun_split16=32768, tree_seed_take=0.0), **more})


def copy_in(ref, w):
    """the decimal world w, rounded once, into the whole-number world"""
    u, T = ref.n.u, np.zeros((len(tr.ROWS), ref.n.S), np.uint32)
    def put(row, x):
        T[row] = np.round(x).astype(np.uint64)
    put(tr.SOIL, w.soil * 2 ** 30)
    put(tr.HEIGHT, w.h * 65536)
    for row, x in ((tr.STORE, w.s), (tr.POT, w.f), (tr.SEEDS, w.q), (tr.WOOD, w.w)):
        put(row, x * u)
    put(tr.RECENT, w.a / w.cfg["E0"] * 2 ** 20)
    put(tr.AGE, w.age)
    for j, row in enumerate(tr.TRAITS):
        put(row, w.traits[:, j] * 65536)
    T[tr.BY] = tr.NONE
    ref.T, ref.cover = T, np.where(w.tree, 255, 0).astype(np.uint32)
    ref.catch, ref.tick = np.zeros(ref.n.S, np.uint32), w.t


def light_of(globe, part):
    """the light of one update, all of its 215 steps at once"""
    return globe.light[part].astype(np.uint64) * np.uint64(215)


def empty(ref):
    return np.zeros((4, ref.n.S), np.uint64)


def rule_by_rule(seed, k):
    globe = fa.Globe()
    cfg = fa.settings(seed, 0, k["k"], k["E0"], k["Q0"])
    cover, soil, kq = fr.init_state(seed, fa.S)
    for t in range(6000):
        cover, soil = fr.tick(cover, soil, globe.l16, kq, globe.nbr, seed, t)
    w = fa.World(cfg, globe, cover, soil, kq)
    for _ in range(1500):
        w.tick()
    p = params(seed, tree_k=k["k"], tree_e0=k["E0"], tree_q0=k["Q0"])
    ref = tr.TreeRef(p, gg.build_geom(64, d16=p.d16))
    u = ref.n.u
    worst = dict.fromkeys(LIMIT, 0.0)
    sun = 0.0
    wrong = dict(shadow=0, parent=0, debt=0, trees=0, rows=0)
    for _ in range(20):                                                 # a whole day of suns
        copy_in(ref, w)
        part = w.t % 100 // 5
        h16 = ref.T[tr.HEIGHT].copy()
        ref.shade(globe.sun[part])
        L, by, to_u = w.light_now()
        per_u = 215 / u                                                 # forest_alone levels out that the sun's sum wobbles a little in a day
        sun = max(sun, abs(per_u / to_u - 1))
        to_u = per_u
        wrong["shadow"] += int((ref.T[tr.BY] != by).sum())
        # soil and chances, from the state before the tick
        qn, p1, p2 = ref.chances()
        nq = w.q[globe.nbr]
        m = np.minimum(np.minimum(nq / k["Q0"], 4).sum(1), 4)
        want = fa.SPREAD * w.soil * globe.daylight * (m / 4) ** 2
        worst["chance"] = max(worst["chance"], np.abs(p1 / 2 ** 32 - want).max(), np.abs(p2 / 2 ** 32 - want - fa.SPROUT * w.soil ** 4).max())
        throw = np.random.default_rng(w.t).random(fa.S)
        reach = np.cumsum(nq, 1)
        which = np.minimum((throw[:, None] * reach[:, 3:] >= reach).sum(1), 3)
        some = reach[:, 3] > 1e-3
        wrong["parent"] += int((tr.pick(qn, (throw * 2 ** 32).astype(np.uint64)) != which)[some].sum())
        ref.who, ref.gift = np.zeros(fa.S, np.uint32), np.zeros(fa.S, np.uint64)
        field = empty(ref)
        ref.ground(field)
        use = 0.5 + 0.5 * w.a / k["E0"]
        soil1 = np.where(w.tree, w.soil - w.soil * fa.USE * use, w.soil + w.refill * (1 - w.soil))
        worst["soil"] = max(worst["soil"], np.abs(ref.T[tr.SOIL] / 2 ** 30 - soil1).max())
        # light, then one update
        light = light_of(globe, part)
        field[0] += light - (light >> np.uint64(1))
        field[2] += light >> np.uint64(1)
        before = int(field.sum())
        ref.give(field, light)
        bank, open_, under = fa.share_light(L, by, w.tree)
        worst["light"] = max(worst["light"], np.abs(ref.catch / u - bank * to_u).max())
        wrong["rows"] += before - int(field.sum()) != int(ref.catch.sum(dtype=np.uint64)) or abs((int(field.sum()) / (L.sum() * 215)) * L.sum() - open_ - under) > 2 * fa.S / 215   # every square rounds down twice
        tree = w.tree.copy()
        debt = w.energy(L, by, to_u)
        ref.live(field)
        died = tree & (ref.cover != 255)
        wrong["debt"] += int(died.sum() != len(debt) or not died[debt].all())
        on = tree & ~died
        on[debt] = False
        wrong["trees"] += int(on.sum() == 0)
        scale = dict(s=(tr.STORE, u), f=(tr.POT, u), q=(tr.SEEDS, u), w=(tr.WOOD, u), h=(tr.HEIGHT, 65536))
        for n, (row, x) in scale.items():
            worst[n] = max(worst[n], np.abs(ref.T[row] / x - getattr(w, n))[on].max())
        worst["a"] = max(worst["a"], np.abs(ref.T[tr.RECENT] / 2 ** 20 - w.a / k["E0"])[on].max())
        w.kill(debt, "debt")
        w.t += 1                                                        # that was this tick's update; on to the next one
        for _ in range(4):
            w.tick()
    print("seed", seed, "price", k["k"], "trees", int(w.tree.sum()), "mean height %.2f" % w.h[w.tree].mean())
    check("the sun's sum wobbles by less than 1 in 5000", sun < 2e-4, "%.1e" % sun)
    for n, x in wrong.items():
        check("same %s" % n, x == 0, x)
    for n, x in worst.items():
        check("%-6s within %.0e" % (n, LIMIT[n]), x <= LIMIT[n], "%.1e" % x)


def dice():
    n = tr.normal17(np.arange(200000), 12345, 2) / 2 ** 17
    check("the bell curve: middle 0, width 1", abs(n.mean()) < 0.01 and abs(n.std() - 1) < 0.01, (round(n.mean(), 4), round(n.std(), 4)))
    x = tr.root(np.array([0, 1, 2, 3, 4, 2 ** 38, 2 ** 38 - 1, 36 * 2 ** 32], np.uint64)).tolist()
    check("the square root", x == [0, 1, 1, 1, 2, 2 ** 19, 2 ** 19 - 1, 6 * 65536], x)


def run_ref(ref, ticks, globe, field=None):
    """Whole-number trees with the light of forest_alone: one look at the light for 215 steps, before the income it pays."""
    for _ in range(ticks):
        f = empty(ref) if field is None else field
        ref.choose()
        ref.ground(f)
        if ref.tick % 5 == 0:
            part = ref.tick % 100 // 5
            ref.shade(globe.sun[part])
            light = light_of(globe, part)
            f[0] += light - (light >> np.uint64(1))
            f[2] += light >> np.uint64(1)
            ref.give(f, light)
            ref.live(f)
        ref.settle(f)
        ref.tick += 1


def books():
    """Energy can't appear or vanish: at every tick, food + trees = before + light - living costs. Also with numbers that fill up."""
    globe = fa.Globe()
    for name, more in (("as set", {}), ("seeds 1/4, ground shade off", dict(tree_seed_take=0.25, tree_ground_shade=0)),
                       ("a heap that hardly rots, the dearest trees", dict(tree_heap_half=1000.0, tree_seed_half=1000.0, tree_k=0.372218, sun_total=2400.0))):
        p = params(3, **more)
        ref = tr.TreeRef(p, gg.build_geom(64, d16=p.d16))
        cover = np.where(np.random.default_rng(1).random(fa.S) < 0.4, 255, 0)
        ref.start(cover, np.full(fa.S, 60000))
        if "heap" in name:
            ref.T[tr.HEAP] = tr.U32MAX - 1000
        bad, seen = 0, dict.fromkeys(ref.sum, 0)
        for _ in range(300):
            field = empty(ref)
            had, sun = ref.total(), int(light_of(globe, ref.tick % 100 // 5).sum()) if ref.tick % 5 == 0 else 0
            ref.clear()
            run_ref(ref, 1, globe, field)
            bad += ref.total() + int(field.sum()) + ref.sum["living"] - had - sun != 0 or ref.overflow
            for n in seen:
                seen[n] += ref.sum[n]
        check("energy book, " + name, bad == 0 and seen["births"] > 50 and seen["deaths_debt"] > 5 and seen["fruit"] > 0, seen)
        free = ref.cover != 255
        check("free ground holds only its heap, " + name, not ref.T[[tr.STORE, tr.POT, tr.SEEDS, tr.WOOD, tr.HEIGHT]][:, free].any() and not ref.catch[free].any())


def waste_kinds():
    """Heaps rot into the waste of their own ground, half in a day."""
    p = params(1)
    half = np.where(np.arange(p.S) % 2, 65536, 0)
    ref = tr.TreeRef(p, gg.build_geom(64, d16=p.d16), terr_split=half)
    ref.start(np.zeros(p.S), np.zeros(p.S))
    ref.T[tr.HEAP] = 1 << 24
    field = empty(ref)
    for _ in range(100):
        ref.choose()
        ref.ground(field)
        ref.settle(field)
        ref.tick += 1
    check("half a heap is left after a day", bool(np.all(np.abs(ref.T[tr.HEAP] / 2 ** 23 - 1) < 1e-4)))
    plains = half > 0
    check("mountain heaps make channel 1, plains heaps channel 3",
          not field[[0, 2]].any() and not field[1][plains].any() and not field[3][~plains].any() and field[1][~plains].all() and field[3][plains].all())


def refusals():
    for name, more in (("short days", dict(day_steps=300)), ("too much sun", dict(sun_total=9000.0)), ("no sun", dict(sun_total=0.0))):
        try:
            tr.Numbers(params(1, **more))
            check("refuses " + name, False)
        except ValueError as e:
            check("refuses " + name, True, e)
    for name, more in (("light that runs over between two looks", dict(sun_total=5400.0, tree_every=25)),
                       ("clouds that make the sun too strong", dict(sun_total=5400.0, cloud_strength16=16 * 65536))):
        try:
            tr.Numbers(params(1, **more))
            check("refuses " + name, False)
        except ValueError as e:
            check("refuses " + name, "sun is so strong" in str(e), e)
    tr.Numbers(params(1, sun_total=5400.0))
    n = tr.Numbers(params(1, tree_k=0.372218))
    check("the reserve of the dearest tall tree fits", (36 * n.k * n.reserve16 >> 16) < tr.U32MAX and (36 * n.k * n.reserve16 >> 16) > 2 ** 30)


def near(name, got, want, limit):
    gap = np.abs(np.asarray(got, float) - want).max()
    check(name, gap <= limit, "off by %.1e, limit %.0e" % (gap, limit))


def rate(name, got, want, spread):
    """a count of throws against its chance: within 4 standard deviations"""
    check(name, abs(got - want) <= 4 * spread, "%d, expected %.0f +- %.0f" % (got, want, spread))


def plot(geom, tree, **more):
    """a world with the same full-grown trees on the True squares of tree, good soil, nothing in the heaps; half of the squares plains"""
    p = params(5, **{**dict(tree_seed_take=1 / 64), **more})
    ref = tr.TreeRef(p, geom, terr_split=np.where(np.arange(p.S) % 2, 65536, 0))
    T = np.zeros((len(tr.ROWS), p.S), np.uint32)
    T[tr.SOIL], T[tr.BY] = 1 << 30, tr.NONE
    for row, x in zip(tr.TRAITS, (3.0, 0.5, 0.4, 0.5, 2.0)):
        T[row] = round(x * 65536)
    T[tr.HEIGHT] = np.where(tree, 3 << 16, 0)
    T[tr.WOOD] = np.where(tree, round(9 * p.tree_k * ref.n.u), 0)
    T[tr.RECENT] = np.where(tree, 1 << 20, 0)
    ref.T, ref.cover, ref.catch, ref.tick = T, np.where(tree, 255, 0).astype(np.uint32), np.zeros(p.S, np.uint32), 5
    return ref, ref.n.u


def rules():
    """One rule at a time, on made-up ground."""
    geom = gg.build_geom(64, d16=params().d16)
    S, nbr = 6 * 64 * 64, geom["nbr"].reshape(-1, 4).astype(int)
    everywhere, half = np.ones(S, bool), np.arange(S) % 64 % 2 == 0
    plains = np.arange(S) % 2 == 1

    # failed seeds go to the heap, not to the waste
    ref, u = plot(geom, everywhere)
    ref.T[tr.SEEDS], ref.T[tr.STORE] = 2 * u, round(9 * 0.186109 * 0.5 * u)        # can pay, has nothing to spare
    field = empty(ref)
    ref.live(field)
    left = 2 * u * 0.5 ** 0.05                                          # one day halves them; an update is 1/20 day
    near("failed seeds: what is left", ref.T[tr.SEEDS], left, 50)
    near("failed seeds: the rest is in the heap", ref.T[tr.HEAP], 2 * u - left, 50)
    check("failed seeds: none of it is waste or food yet", not field.any())

    # more seeds than a number holds: the rest goes to the heap, and the pile is kept like any other
    ref, u = plot(geom, everywhere, tree_seed_half=8.0)
    ref.T[tr.SEEDS], ref.T[tr.STORE], ref.T[tr.TF] = 0xFFFFFFFF - 1000, round(9 * 0.186109 * 0.6 * u) + (1 << 29), 0
    before, field = ref.total(), empty(ref)
    ref.live(field)
    near("a full pile of seeds: what is left", ref.T[tr.SEEDS] / 2 ** 32, 0.5 ** (0.05 / 8), 1e-6)
    check("a full pile of seeds: nothing is lost", ref.total() + ref.sum["living"] + int(field.sum()) == before)

    # growing: only while it gets light. In the dark what a seed brought along stays in the store, for the living costs until morning
    for lit in (0, 1):
        ref, u = plot(geom, everywhere)
        ref.T[[tr.HEIGHT, tr.WOOD]], ref.T[tr.STORE], ref.T[tr.TH] = 0, round(0.1 * u), 3 * 65536
        ref.catch[:] = lit
        ref.live(empty(ref))
        if lit:
            near("growing, one grain of light: wood", ref.T[tr.WOOD], round(0.1 * u) + 1, 1)
            near("growing, one grain of light: height", ref.T[tr.HEIGHT] / 65536, (0.1 / 0.186109) ** 0.5, 2 / 65536)
        else:
            check("growing, no light: nothing grows, nothing is lost", not ref.T[[tr.HEIGHT, tr.WOOD]].any() and (ref.T[tr.STORE] == round(0.1 * u)).all())

    # fruit falls as food of the ground's own kind
    ref, u = plot(geom, everywhere)
    ref.T[tr.POT], ref.T[tr.STORE] = round(1.5 * u), round(9 * 0.186109 * 0.5 * u)  # W = 0.5: falls at 1.0 u
    field = empty(ref)
    ref.live(field)
    near("fruit: mountain ground gets mountain food", field[0][~plains], round(1.5 * u), 1)
    near("fruit: plains ground gets plains food", field[2][plains], round(1.5 * u), 1)
    check("fruit: nothing else", not field[[1, 3]].any() and not field[0][plains].any() and not field[2][~plains].any() and not ref.T[tr.POT].any())

    # shade: on open ground only with the switch on, under trees always
    for on in (1, 0):
        ref, u = plot(geom, half, tree_ground_shade=on)
        by = np.flatnonzero(half)
        ref.T[tr.BY][~half] = by                                        # every open square lies in the shadow of one tree
        ref.T[tr.BY][by] = np.roll(by, 1)                               # and every tree in that of another
        field = np.full((4, S), 1 << 30, np.uint64)
        light = np.full(S, 1 << 20, np.uint64)
        ref.give(field, light)
        # a tree: half of what the shadow leaves it, its neighbour's half, and the open ground's half
        near("shade, switch %d: what the trees catch" % on, ref.catch, np.where(half, (0.25 + 0.5 + 0.5 * on) * 2 ** 20, 0), 1)
        gone = (4 << 30) - field.sum(0).astype(float)
        near("shade, switch %d: what the ground loses" % on, gone, np.where(half, 0.75 * 2 ** 20, 0.5 * on * 2 ** 20), 1)

    # soil: half of its use goes with the light the tree has had lately, or none of it
    for on in (1, 0):
        ref, u = plot(geom, everywhere, tree_soil_half=on)
        ref.T[tr.RECENT] = np.where(half, 0, 2 << 20)
        ref.choose()
        ref.ground(empty(ref))
        near("soil, switch %d" % on, ref.T[tr.SOIL] / 2 ** 30, 1 - 0.0025 * (np.where(half, 0.5, 1.5) if on else 1.0), 1e-8)

    # poor soil kills 1 tree in 50 a tick; what falls leaves an empty square with a heap, and no age
    ref, u = plot(geom, everywhere)
    ref.T[tr.SOIL], ref.T[tr.AGE], ref.T[tr.POT] = np.where(half, 0.29 * 2 ** 30, 0.31 * 2 ** 30), 700, 1000
    fallen = 0
    for t in range(40):
        ref.tick = t
        ref.choose()
        check("poor soil: none dies on better soil", not (ref.who[~half] == tr.DIES).any()) if t == 0 else None
        fallen += int((ref.who == tr.DIES).sum())
    rate("poor soil: deaths", fallen, 40 * half.sum() * 0.02, (40 * half.sum() * 0.02 * 0.98) ** 0.5)
    dead, had = ref.who == tr.DIES, int(ref.T[tr.WOOD][0]) + 1000
    ref.gift = np.zeros(S, np.uint64)
    ref.settle(empty(ref))
    rest = [tr.HEIGHT, tr.STORE, tr.POT, tr.SEEDS, tr.WOOD, tr.RECENT, tr.AGE]
    check("a dead tree leaves no age, no wood, nothing but its heap", dead.any() and not ref.T[rest][:, dead].any() and bool((ref.T[tr.HEAP][dead] == had).all()))
    check("the others are a tick older", bool((ref.T[tr.AGE][~dead] == 701).all()))
    ref, u = plot(geom, everywhere)                                     # the same for a tree that can't pay
    ref.T[tr.AGE] = 700
    ref.live(empty(ref))
    check("a tree that can't pay leaves no age either", not ref.cover.any() and not ref.T[rest].any())

    # births: the chance, the energy, the recent light, and the change of each trait
    middle, ends = {row: [] for row in tr.TRAITS}, {row: [] for row in tr.TRAITS}
    checker = np.add.reduce(np.unravel_index(np.arange(S), (6, 64, 64))[1:]) % 2 == 0
    births, chance, same = 0, 0.0, True
    for t in range(60):
        ref, u = plot(geom, checker)
        ref.T[tr.SEEDS] = np.where(checker, 4 * ref.n.q0, 0)
        if t % 2:
            for row, top in zip(tr.TRAITS, tr.TOP16):                   # parents right at the top: a change beyond it is mirrored back
                ref.T[row] = top
        ref.tick = t
        ref.choose()
        born = np.flatnonzero(ref.who >= tr.FROM)
        parent = nbr[born, ref.who[born].astype(int) - tr.FROM]
        full = np.minimum(checker[nbr].sum(1) * 4, 4) / 4               # seeds of one tree are plenty
        births, chance = births + len(born), chance + (0.08 * ref.l16 / 65536 * full ** 2 * ~checker).sum()
        seeds = ref.T[tr.SEEDS].astype(np.int64)
        ref.ground(empty(ref))
        ref.settle(empty(ref))
        gift = 4 * ref.n.q0 // 64
        lost = np.bincount(parent, minlength=S) * gift
        same &= bool((ref.T[tr.STORE][born] == gift).all() and (seeds - ref.T[tr.SEEDS] == lost).all() and (ref.T[tr.RECENT][born] == 1 << 20).all()
                     and not ref.T[[tr.HEIGHT, tr.POT, tr.SEEDS, tr.WOOD, tr.AGE]][:, born].any() and (ref.cover[born] == 255).all())
        for row, x in zip(tr.TRAITS, (3.0, 0.5, 0.4, 0.5, 2.0)):
            (ends if t % 2 else middle)[row].append(ref.T[row][born] / 65536 - (tr.TOP16[row - tr.TH] / 65536 if t % 2 else x))
    rate("births", births, chance, chance ** 0.5)
    check("a newborn has 1/64 of its parent's seeds, usual light and nothing else, and the parent has that much less", same)
    for row in tr.TRAITS:
        size = 0.05 if row in (tr.TH, tr.TZ) else 0.05 / 6
        a, b = np.concatenate(middle[row]), np.concatenate(ends[row])
        ok = abs(a.std() / size - 1) < 0.02 and abs(a.mean()) < 0.02 * size
        check("change at birth, %s" % tr.ROWS[row], ok, "%.5f, expected %.5f" % (a.std(), size))
        # mirrored: the mean of |x| of a bell curve is 0.798 of its width; cut off it would be half of that, with half of them right at the top
        check("mirrored at the top, %s" % tr.ROWS[row], b.max() <= 0 and abs(-b.mean() / size / 0.7979 - 1) < 0.02 and (b == 0).mean() < 0.01)

    # a rare sprout: the traits its ground remembers, unchanged, and no energy
    ref, u = plot(geom, ~everywhere, tree_sprout=0.1)
    rng = np.random.default_rng(4)
    for row, top in zip(tr.TRAITS, tr.TOP16):
        ref.T[row] = rng.integers(0, top + 1, S)
    remembered = ref.T[list(tr.TRAITS)].copy()
    ref.choose()
    ref.settle(empty(ref))
    rate("rare sprouts", int((ref.cover == 255).sum()), 0.1 * S, (0.09 * S) ** 0.5)
    check("a rare sprout keeps the traits of its ground and brings no energy", np.array_equal(remembered, ref.T[list(tr.TRAITS)]) and ref.total() == 0)

    # the start: full-grown, with wood, usual seeds and a reserve of 0.75 days of living costs
    ref, u = plot(geom, everywhere)
    ref.start(np.where(half, 255, 0), np.full(S, 65536))
    h = ref.T[tr.HEIGHT] / 65536
    near("start: wood / u", ref.T[tr.WOOD] / u, 0.186109 * h * h, 6e-5)
    near("start: reserve / u", ref.T[tr.STORE] / u, 0.75 * 0.8 * 0.186109 * h * h, 6e-5)
    near("start: seeds / u", ref.T[tr.SEEDS] / u, np.where(half, 1.074, 0), 1e-6)
    check("start: trees have their full height, free ground holds nothing", np.array_equal(ref.T[tr.HEIGHT], np.where(half, ref.T[tr.TH], 0)) and not ref.T[tr.HEAP].any())


def big_planet():
    """On a big planet rounding can put a ray a hair below the ground. Only a tree may stop it. And no tree catches more than most_caught says."""
    p = params(5, N=320, sun_total=37500.0)
    ref = tr.TreeRef(p, gg.build_geom(320, d16=p.d16))
    tree = np.random.default_rng(320).random(p.S) < 0.3
    ref.cover = np.where(tree, 255, 0).astype(np.uint32)
    ref.T = np.zeros((len(tr.ROWS), p.S), np.uint32)
    ref.T[tr.HEIGHT] = np.where(tree, np.random.default_rng(1).random(p.S) * (6 << 16), 0)
    bare = shaded = 0
    for t in (107, 1397, 2472):
        ref.shade(gc.sun_vector(p, t))
        by = ref.T[tr.BY][ref.T[tr.BY] != tr.NONE]
        bare, shaded = bare + int((ref.T[tr.HEIGHT][by] == 0).sum()), shaded + len(by)
    check("320 squares: no ray is stopped by a bare square", bare == 0 and shaded > 100000, "%d of %d" % (bare, shaded))
    top = 0.0
    p = params(5)
    geom = gg.build_geom(64, d16=p.d16)
    ref, K = tr.TreeRef(p, geom), gc.sun_K(p, geom)
    tree = np.random.default_rng(2).random(p.S) < 0.01                  # trees that stand alone catch the most
    ref.cover = np.where(tree, 255, 0).astype(np.uint32)
    ref.T = np.zeros((len(tr.ROWS), p.S), np.uint32)
    ref.T[tr.HEIGHT] = np.where(tree, 6 << 16, 0)
    for t in range(0, 4300, 215):
        ref.shade(gc.sun_vector(p, t + 107))
        ref.catch = np.zeros(p.S, np.uint32)
        ref.give(np.full((4, p.S), 1 << 40, np.uint64), gc.sun_light(p, geom, K, gc.sun_vector(p, t + 107)) * np.uint64(215))
        top = max(top, int(ref.catch.max()) / (tr.most_caught(p) / (1.5 * 1.318)))    # without a map and without clouds
    check("the most one tree catches is inside the limit, with room", 0.5 < top < 0.9, "%.2f of it" % top)


# ------------------------------------------------------------------ --long

def numbers(tree, h, H, F, soil):
    return dict(cover=float(tree.mean()), height=float(h[tree].mean()), H=float(H[tree].mean()), F=float(F[tree].mean()), soil=float(soil.mean()))


def long_run(job):
    kind, seed = job
    globe, days, out = fa.Globe(), 200, []
    cover, soil, kq = fr.init_state(seed, fa.S)
    for t in range(20000):
        cover, soil = fr.tick(cover, soil, globe.l16, kq, globe.nbr, seed, t)
    births = deaths = 0
    if kind == "decimals":
        w = fa.World(fa.settings(seed, 0, PRICE["k"], PRICE["E0"], PRICE["Q0"]), globe, cover, soil, kq)
        for d in range(days):
            for _ in range(100):
                w.tick()
            if d >= days - 50:
                out.append(numbers(w.tree, w.h, w.traits[:, 0], w.traits[:, 1], w.soil))
        births, deaths, debt = w.sum["births"], w.sum["deaths_soil"], w.sum["deaths_debt"]
    else:
        p = params(seed)
        ref = tr.TreeRef(p, gg.build_geom(64, d16=p.d16))
        ref.start(cover, soil)
        for d in range(days):
            run_ref(ref, 100, globe)
            if d >= days - 50:
                T = ref.T
                out.append(numbers(ref.cover == 255, T[tr.HEIGHT] / 65536, T[tr.TH] / 65536, T[tr.TF] / 65536, T[tr.SOIL] / 2 ** 30))
        births, deaths, debt = ref.sum["births"], ref.sum["deaths_soil"], ref.sum["deaths_debt"]
    r = {n: float(np.mean([x[n] for x in out])) for n in out[0]}
    return dict(r, births=births, deaths_soil=deaths, deaths_debt=debt, kind=kind, seed=seed)


def long():
    jobs = [(k, s) for s in range(1, 7) for k in ("decimals", "whole")]
    with multiprocessing.get_context("spawn").Pool(min(4, os.cpu_count() or 1)) as pool:
        rows = []
        for r in pool.imap(long_run, jobs):
            rows.append(r)
            print(json.dumps(r), flush=True)
    for n in ("cover", "height", "H", "F", "soil", "births", "deaths_soil", "deaths_debt"):
        a, b = (np.array([r[n] for r in rows if r["kind"] == k]) for k in ("decimals", "whole"))
        # the difference of the two means, against the spread between seeds: 3.2 standard errors (10 free numbers: 1 in 100)
        se = np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
        check("%-11s %.4f and %.4f" % (n, a.mean(), b.mean()), abs(a.mean() - b.mean()) <= 3.2 * se, "difference %.1f standard errors" % (abs(a.mean() - b.mean()) / se))


if __name__ == "__main__":
    if "--long" in sys.argv:
        long()
    else:
        dice()
        refusals()
        waste_kinds()
        rules()
        big_planet()
        books()
        rule_by_rule(1, PRICE)
        rule_by_rule(2, dict(k=0.372218, E0=1.016091, Q0=1.298))
    print("TREE REF OK" if not fails else "TREE REF FAILED: " + ", ".join(fails))
    sys.exit(bool(fails))
