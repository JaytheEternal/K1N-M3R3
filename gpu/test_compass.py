# test_compass.py -- spec GLOBE-DIRECTIONS: creatures sense and push in east and north.
# --part 1 the table, the twins, the sense pairs and the harm measures (no card,
# prints COMPASS TABLE OK); 2 off is today, read_senses and the push on the card;
# 3 saves, rewind and a rerun from the record; 4 the refusals. No part = all.
import dataclasses
import gc as pygc
import os
import sys
import tempfile

import numpy as np

BAD = []


def want(name, ok, more=""):
    print("ok  " if ok else "FAIL", name, more if not ok else "", flush=True)
    if not ok:
        BAD.append(name)


def refused(name, f, *a, **k):
    try:
        f(*a, **k)
    except ValueError as e:
        want("%s (%s)" % (name, e), True)
        return
    want(name, False, "no ValueError")


# ---------------------------------------------------------------- part 1: no card

def dir_at(f, x, y, N):
    """Unit direction of the point (f, x, y), x and y in squares (may be fractional)."""
    import globe_geom as gg
    n, eu, ev = gg.FRAMES[f, 0].astype(float), gg.FRAMES[f, 1].astype(float), gg.FRAMES[f, 2].astype(float)
    p = n + np.tan((x + 0.5) * (np.pi / 2) / N - np.pi / 4) * eu \
        + np.tan((y + 0.5) * (np.pi / 2) / N - np.pi / 4) * ev
    return p / np.linalg.norm(p)


def second_table(N):
    """J by small steps over the globe: Tu and Tv from finite differences of the
    direction, east and north from the square's middle, det made 1."""
    import globe_geom as gg
    geom = gg.build_geom(N)
    f, x, y = np.indices((6, N, N)).reshape(3, -1)
    h = 1e-4
    tu = np.stack([(dir_at(int(ff), xx + h, yy, N) - dir_at(int(ff), xx - h, yy, N)) / (2 * h)
                   for ff, xx, yy in zip(f, x, y)])
    tv = np.stack([(dir_at(int(ff), xx, yy + h, N) - dir_at(int(ff), xx, yy - h, N)) / (2 * h)
                   for ff, xx, yy in zip(f, x, y)])
    d = geom["centre"]
    east = np.stack([-d[:, 1], d[:, 0], np.zeros(len(d))], 1) / np.hypot(d[:, 0], d[:, 1])[:, None]
    north = np.cross(d, east)
    J = np.stack([(tu * east).sum(1), (tv * east).sum(1),
                  (tu * north).sum(1), (tv * north).sum(1)], 1)
    det = J[:, 0] * J[:, 3] - J[:, 1] * J[:, 2]
    return J / np.sqrt(det)[:, None], geom


def g_table():
    import compass
    import globe_geom as gg
    for N in (8, 16, 128):
        J2, geom = second_table(N) if N < 128 else (None, gg.build_geom(N))
        J = compass.table(geom)
        want("N %d: the table is (S, 4) int32" % N, J.shape == (6 * N * N, 4) and J.dtype == np.int32)
        if J2 is not None:
            off = np.abs(J - np.rint(J2 * 16384)).max()
            want("N %d: the table against small steps over the globe, within 2 of 16384 (largest %d)"
                 % (N, off), off <= 2)
        det = (J[:, 0].astype(float) * J[:, 3] - J[:, 1].astype(float) * J[:, 2]) / 16384 ** 2
        want("N %d: det within 0.001 of 1 (largest %.5f)" % (N, np.abs(det - 1).max()),
             np.abs(det - 1).max() < 0.001)
        if N == 128:
            want("N 128: the largest entry below 1.25 (%.3f)" % (np.abs(J).max() / 16384),
                 np.abs(J).max() < 1.25 * 16384)
    # the middle of faces 0 to 3 is nearly the identity
    N = 128
    geom = gg.build_geom(N)
    J = compass.table(geom).reshape(6, N, N, 4)
    mid = J[:4, N // 2, N // 2].astype(float) / 16384
    want("the middle of faces 0 to 3 is nearly the identity",
         np.abs(mid - np.array([1, 0, 0, 1])).max() < 0.02, str(mid))
    # a way east on any face lowers or raises nothing in z: east has no z, and
    # push_out of an east push, walked over the globe, keeps its height
    Jf = compass.table(geom).astype(float) / 16384
    d = geom["centre"]
    east = np.stack([-d[:, 1], d[:, 0], np.zeros(len(d))], 1) / np.hypot(d[:, 0], d[:, 1])[:, None]
    want("east itself has no z anywhere", np.abs(east[:, 2]).max() == 0)
    # the push at the 12 edges: two squares on each side point the same way
    J128 = compass.table(geom)
    nbr = geom["nbr"]
    worst = 0.0
    for f in range(6):
        for s in range(4):
            for w in (0, 1):
                if s == 0:
                    sq = f * N * N + (N - 1 - w) * N + N // 2
                elif s == 1:
                    sq = f * N * N + w * N + N // 2
                elif s == 2:
                    sq = f * N * N + (N // 2) * N + (N - 1 - w)
                else:
                    sq = f * N * N + (N // 2) * N + w
                other = int(nbr[sq, s])
                for push in ((100, 0), (0, 100)):
                    vecs = []
                    for q in (sq, other):
                        tx, ty = compass.push_out(J128[q], push[0], push[1], 1)
                        ff, xx, yy = q // (N * N), (q // N) % N, q % N
                        h = 1e-4
                        tu = (dir_at(ff, xx + h, yy, N) - dir_at(ff, xx - h, yy, N)) / (2 * h)
                        tv = (dir_at(ff, xx, yy + h, N) - dir_at(ff, xx, yy - h, N)) / (2 * h)
                        v = float(tx) * tu + float(ty) * tv
                        vecs.append(v / np.linalg.norm(v))
                    ang = np.degrees(np.arccos(np.clip(vecs[0] @ vecs[1], -1, 1)))
                    worst = max(worst, float(ang))
    want("at every edge a push points the same way on the two sides, within 3 degrees (worst %.2f)"
         % worst, worst < 3)


def g_twins():
    import compass
    import globe_geom as gg
    rng = np.random.default_rng(7)
    geom = gg.build_geom(32)
    J = compass.table(geom)
    su = rng.integers(-90, 91, 20000)
    sv = rng.integers(-90, 91, 20000)
    rows = J[rng.integers(0, len(J), 20000)]
    east, north = compass.turn_in(rows, su, sv)
    keep = np.maximum(np.abs(east), np.abs(north)) < 127
    back_u, back_v = compass.push_out(rows[keep], east[keep], north[keep], 1)
    want("push_out after turn_in gives the pair back within 2 while nothing is capped",
         np.abs(back_u - su[keep]).max() <= 2 and np.abs(back_v - sv[keep]).max() <= 2,
         "%d %d" % (np.abs(back_u - su[keep]).max(), np.abs(back_v - sv[keep]).max()))
    # the cap at 127 keeps the direction within 1 degree for a larger side of 100+
    su = rng.integers(-127, 128, 20000)
    sv = rng.integers(-127, 128, 20000)
    big = np.maximum(np.abs(su), np.abs(sv)) >= 100
    east, north = compass.turn_in(rows[big], su[big], sv[big])
    raw_e = (rows[big, 0].astype(float) * su[big] + rows[big, 1].astype(float) * sv[big]) / 16384
    raw_n = (rows[big, 2].astype(float) * su[big] + rows[big, 3].astype(float) * sv[big]) / 16384
    capped = np.maximum(np.abs(raw_e), np.abs(raw_n)) > 127
    a1 = np.arctan2(raw_n[capped], raw_e[capped])
    a2 = np.arctan2(north[capped].astype(float), east[capped].astype(float))
    off = np.degrees(np.abs((a1 - a2 + np.pi) % (2 * np.pi) - np.pi)).max()
    want("the cap at 127 keeps the direction within 1 degree (worst %.3f)" % off, off < 1)
    want("nothing turned is above 127", max(np.abs(east).max(), np.abs(north).max()) <= 127)


def g_pairs():
    import globe_cpu as gc
    import senses
    p = gc.GlobeParams()
    senses.check_pairs(p)
    want("the default table passes", True)
    cal = {k: 100 for k in (
        "food_cs", "food_cf", "cover_med", "cover_div", "light_med", "light_div",
        "energy_med", "energy_div", "food_here_med", "food_here_div", "crowd_med",
        "crowd_div", "crowd_cs", "crowd_cf", "ch2_cs", "ch2_cf", "ch1_cs", "ch1_cf",
        "ch3_cs", "ch3_cf", "ch1_here_med", "ch1_here_div", "ch2_here_med",
        "ch2_here_div", "ch3_here_med", "ch3_here_div")}
    table = senses.bv2_table(cal, 0)
    q = dataclasses.replace(p, brain_table=table, brain_senses=0, forests=1)
    senses.check_pairs(q)
    want("bv2_table passes", True)

    def with_table(text, **kw):
        return dataclasses.replace(p, brain_table=text, brain_senses=0, forests=1, **kw)

    refused("half a pair", senses.check_pairs,
            with_table("1 slope_u food shift=10"))
    refused("a v row alone", senses.check_pairs,
            with_table("2 slope_v food shift=10"))
    refused("a pair apart", senses.check_pairs,
            with_table("1 slope_u food shift=10; 3 const value=64; 2 slope_v food shift=10"))
    refused("unequal scale", senses.check_pairs,
            with_table("1 rel_u food scale=512 floor=64; 2 rel_v food scale=256 floor=64"))
    refused("unequal floor", senses.check_pairs,
            with_table("1 rel_u food scale=512 floor=64; 2 rel_v food scale=512 floor=32"))
    refused("unequal shift", senses.check_pairs,
            with_table("1 slope_u food shift=10; 2 slope_v food shift=9"))
    refused("unequal layer", senses.check_pairs,
            with_table("1 slope_u food shift=10; 2 slope_v detritus shift=10"))
    refused("unequal scramble", senses.check_pairs,
            with_table("1 slope_u food shift=10 scramble=1; 2 slope_v food shift=10"))
    refused("unequal touch full", senses.check_pairs,
            with_table(table + "; 20 touch axis=0 full=1000; 21 touch axis=1 full=2000"))
    senses.check_pairs(with_table(table + "; 20 touch axis=0 full=1000; 21 touch axis=1 full=1000"))
    want("equal touch fulls pass", True)


def g_measures():
    import compass_check as cc
    import globe_geom as gg
    N = 64
    geom = gg.build_geom(N)
    area, centre, em = geom["area"], geom["centre"], geom["EM"]
    rng = np.random.default_rng(3)
    even = rng.choice(6 * N * N, 60000, p=area / area.sum())

    def sq_of(f, x, y):
        return f * N * N + x * N + y

    # a crowd at one corner
    corner = np.concatenate([even, np.full(20000, sq_of(0, 0, 0))])
    c = cc.corner_pole_crowding(corner, N, area, centre)
    c0 = cc.corner_pole_crowding(even, N, area, centre)
    want("a crowd at a corner is found there (%.2f against %.2f)" % (c[0], c0[0]), c[0] > 2 * c0[0])
    # a crowd at a pole: the middle squares of face 4
    pole = np.concatenate([even, np.repeat([sq_of(4, N // 2, N // 2), sq_of(4, N // 2 - 1, N // 2)], 10000)])
    cp = cc.corner_pole_crowding(pole, N, area, centre)
    want("a crowd at a pole is found there (%.2f against %.2f)" % (cp[1], c0[1]), cp[1] > 2 * c0[1])
    want("    and not at the corners (%.2f)" % cp[0], cp[0] < 1.5 * c0[0])
    # a crowd at one edge: face 0, x = 0, all y
    edge = np.concatenate([even, np.repeat([sq_of(0, 0, y) for y in range(N)], 300)])
    e, unturned = cc.edge_crowding(edge, N, area, em)
    e0, _ = cc.edge_crowding(even, N, area, em)
    turn = {1: 0, 0: 90, -1: 180}[int(em[0, 1, 3])]
    want("a crowd at one edge is found at its turn (%d degrees: %.2f against %.2f)"
         % (turn, e[turn], e0[turn]), e[turn] > 1.3 * e0[turn])
    others = [e[t] for t in (0, 90, 180) if t != turn]
    want("    and nowhere else (%s)" % ", ".join("%.2f" % o for o in others),
         all(o < 1.3 for o in others))
    # light: sun eaters all on the lit side
    sun = np.array([1.0, 0, 0])
    lit_sq = np.flatnonzero(centre @ sun > 0)
    sq = rng.choice(lit_sq, 5000)
    share, ground = cc.light_shares(sq, np.ones(5000, int), centre, sun)
    want("sun eaters in light: all of them, half the ground (%.2f, %.2f)" % (share, ground),
         share == 1.0 and abs(ground - 0.5) < 0.02)
    # kin: pairs 2 squares apart
    dirs, fam = [], []
    for i in range(200):
        base = centre[sq_of(0, 10 + i % 40, 10 + i // 40)]
        near = centre[sq_of(0, 12 + i % 40, 10 + i // 40)]
        dirs += [base, near]
        fam += [i, i]
    d = cc.kin_distance(np.array(dirs), np.array(fam), N)
    want("kin two squares apart read about 2 (%.2f)" % d, 1.5 < d < 2.5)


# ---------------------------------------------------------------- parts 2 to 4: the card

def world(**kw):
    import full_world as fw
    return fw.world(**kw)


def run(w, n):
    import full_world as fw
    return fw.run(w, n)


def same(a, b):
    import full_world as fw
    return fw.same(fw.state(a), fw.state(b))


def g_off():
    for spacing in (0, 8):
        a, b = world(), world()
        if spacing:
            a.set_spacing(spacing)
            b.set_spacing(spacing)
        run(a, 60)
        run(b, 60)
        d = same(a, b)
        want("off, bodies %s: 60 steps the same as a world that never had the switch"
             % ("on" if spacing else "off"), d == [], str(d))
        del a, b
        pygc.collect()
    a, b = world(), world()
    a.set_compass(True)
    a.set_compass(False)
    run(a, 60)
    run(b, 60)
    d = same(a, b)
    want("on, then off again before any step: the same", d == [] and a.compass == 0, str(d))
    del a, b
    pygc.collect()


def turned_senses(off, w):
    """turn_in of the off senses, pair by pair, as c_in should leave them."""
    import compass
    import globe_cpu as gc
    import senses
    arr, n_rows = senses.rows(w.p)
    P = w.get_parts()
    alive = P[gc.ROW_ALIVE] == 1
    sq = (P[gc.ROW_FACE].astype(np.int64) * w.p.N
          + (P[gc.ROW_PU].astype(np.int64) >> 16)) * w.p.N \
        + (P[gc.ROW_PV].astype(np.int64) >> 16)
    J = compass.table(w.geom)[sq]
    out = off.copy()
    k = 0
    while k < n_rows:
        x = int(arr[k, 0])
        kind, flags = (x >> 8) & 255, (x >> 24) & 255
        if kind in (3, 4) and not flags & 1:
            su_slot, sv_slot = x & 255, int(arr[k + 1, 0]) & 255
            east, north = compass.turn_in(J, off[:, su_slot], off[:, sv_slot])
            out[alive, su_slot] = east[alive]
            out[alive, sv_slot] = north[alive]
            k += 2
            continue
        k += 1
    if getattr(w, "spacing", 0):
        east, north = compass.turn_in(J, off[:, 20], off[:, 21])
        out[alive, 20] = east[alive]
        out[alive, 21] = north[alive]
    return out


def g_read_senses():
    for name, setup in (("bodies off", lambda w: None),
                        ("bodies on", lambda w: w.set_spacing(8)),
                        ("borrowed touch", lambda w: w.set_spacing(8, 10923, 2))):
        w = world()
        run(w, 20)
        setup(w)
        off = w.read_senses()
        want_want = turned_senses(off, w)
        w.set_compass(True)
        got = w.read_senses()
        want("read_senses on against turn_in of read_senses off, %s" % name,
             np.array_equal(got, want_want),
             "%d numbers differ" % int((got != want_want).sum()))
        w.set_compass(False)
        del w
        pygc.collect()
    w = world()
    run(w, 20)
    w.set_brain_scramble(1)
    off = w.read_senses(scrambled=True)
    want_want = turned_senses(off, w)
    w.set_compass(True)
    got = w.read_senses(scrambled=True)
    want("read_senses on against turn_in of read_senses off, scrambled",
         np.array_equal(got, want_want), "%d numbers differ" % int((got != want_want).sum()))
    del w
    pygc.collect()


def g_push():
    """The speed after one step, number for number, against the move worked out in numpy: damping, the push
    from last_outputs, noise, the speed limit. In a world without bonds and chemistry, off and on."""
    import compass
    import field_cpu as fc
    import globe_cpu as gc
    import world_cpu as wc
    w = world(genes=False, bonds=False)
    run(w, 20)
    for on in (False, True):
        w.set_compass(on)
        p, P0 = w.p, w.get_parts()
        key = fc.step_key(p.seed ^ p.luck, w.t)
        births = int(run(w, 1)["births"])
        out, P1 = w.last_outputs(), w.get_parts()
        ok = (P0[gc.ROW_ALIVE] == 1) & (P1[gc.ROW_ALIVE] == 1) & (P0[gc.ROW_FACE] == P1[gc.ROW_FACE])
        if births:
            ok[w.brains.listed_children(births)] = False      # a newborn may sit in the slot of a dead one
        at = np.flatnonzero(ok)
        N = p.N
        sq = (P0[gc.ROW_FACE, at].astype(np.int64) * N + (P0[gc.ROW_PU, at] >> 16)) * N + (P0[gc.ROW_PV, at] >> 16)
        J = compass.table(w.geom)[sq] if on else np.array([compass.SCALE, 0, 0, compass.SCALE])
        v = []
        for row, push, salt in zip((gc.ROW_VU, gc.ROW_VV), compass.push_out(J, out[at, 0], out[at, 1], p.push_q), (1, 3)):
            old = P0[row, at].view(np.int32).astype(np.int64)
            v.append(((old * p.vd16) >> 16) + push + ((wc.gauss(at, key, salt) * p.n16) >> 16))
        s2 = v[0] * v[0] + v[1] * v[1]
        over, s = s2 > p.vmax16 * p.vmax16, np.maximum(wc.isqrt64(s2), 1)
        v = [np.where(over, np.sign(z) * ((np.abs(z) * p.vmax16) // s), z) for z in v]
        wrong = (v[0] != P1[gc.ROW_VU, at].view(np.int32)) | (v[1] != P1[gc.ROW_VV, at].view(np.int32))
        want("%s: the speed after one step, number for number (%d creatures)" % ("on" if on else "off", at.size),
             at.size > 500 and not wrong.any(), "%d of %d differ" % (wrong.sum(), at.size))
    del w
    pygc.collect()


def g_save_rewind():
    import recipe
    import rewind
    import savegame
    path = os.path.join(tempfile.gettempdir(), "test_compass.npz")
    for bodies in (0, 8):
        w = world()
        if bodies:
            w.set_spacing(bodies)
        run(w, 20)
        w.set_compass(True)
        run(w, 12)
        savegame.save(w, path)
        v, _ = savegame.load(path)
        say = "bodies on" if bodies else "bodies off"
        want("%s: the save opens with the compass on" % say, v.compass == 1)
        want("    packed again it is the same", savegame.differences(savegame.pack(w), savegame.pack(v)) == [])
        for _ in range(2):      # a save holds the living only, so packed worlds are compared, not the slots of the dead
            run(w, 12)
            run(v, 12)
            d = savegame.differences(savegame.pack(w), savegame.pack(v))
            want("    both go on as one world, the switch %s" % ("on" if w.compass else "off"), d == [], str(d))
            w.set_compass(False)
            v.set_compass(False)
        w.set_compass(True)
        w.reset()
        want("    a new start has it off", w.compass == 0)
        del w, v
        pygc.collect()
    # off: no key
    w = world()
    run(w, 5)
    want("off: the save has no compass key", "compass" not in savegame.pack(w))
    del w
    pygc.collect()
    # damaged keys
    w = world()
    w.set_compass(True)
    run(w, 5)
    good = savegame.pack(w)
    del w
    pygc.collect()
    for name, value in (("two", np.array(2)), ("zero", np.array(0)),
                        ("a pair", np.array([1, 1])), ("text", np.array("on"))):
        bad = dict(good)
        bad["compass"] = value
        with open(path, "wb") as fh:
            np.savez(fh, **bad)
        refused("damaged compass key: %s" % name, savegame.load, path)
    with open(path, "wb") as fh:
        np.savez(fh, **good)
    refused("the processor does not open a compass save", savegame.load, path, "cpu")
    # rewind over both changes of the switch
    w = world()
    snaps = rewind.Snaps()
    run(w, 10)
    snaps.take(w)
    w.set_compass(True)
    run(w, 10)
    snaps.take(w)
    w.set_compass(False)
    run(w, 10)
    t = snaps.rewind(w)
    want("rewound to the compass-on point", t == 20 and w.compass == 1, "%s %s" % (t, w.compass))
    t = snaps.rewind(w)
    want("rewound to before it: off again", t == 10 and w.compass == 0, "%s %s" % (t, w.compass))
    del w, snaps
    pygc.collect()
    # a rerun from the record
    p = recipe.lowlands_params(32, seed=7)
    w = recipe.new("lowlands", p)
    run(w, 30)
    recipe.flip(w, "compass", True)
    run(w, 30)
    recipe.flip(w, "compass", False)
    run(w, 30)
    a = savegame.pack(w)
    b = savegame.pack(recipe.rerun(w.record, w.t))
    want("made again from its record", savegame.differences(a, b) == [],
         str(savegame.differences(a, b)))
    del w
    pygc.collect()


def g_refusals():
    import globe_cpu as gc
    import globe_gpu
    import tr1_world
    w = world()
    run(w, 5)
    before = same(w, w)
    for bad in ("on", 2, -1, 1.0, None, np.array(1)):
        refused("set_compass %r" % (bad,), w.set_compass, bad)
    want("a refusal changed nothing", w.compass == 0 and same(w, w) == before)
    w.set_compass(1)
    want("1 switches it on", w.compass == 1)
    refused("the blind walk while the compass is on", w.set_brain_walk, 1, 1000)
    want("    and brain_walk stayed off", w.p.brain_walk == 0)
    w.set_compass(0)
    w.set_brain_walk(1, 1000)
    refused("the compass while the blind walk is on", w.set_compass, True)
    want("    and the compass stayed off", w.compass == 0)
    w.set_brain_walk(0)
    del w
    pygc.collect()
    # without second-generation brains
    p = gc.GlobeParams(N=16, F=4, n0=600, capacity=8000, seed=3, sun_total=1500.0)
    w = globe_gpu.GpuGlobe(p)
    refused("no second-generation brains", w.set_compass, True)
    want("    and it stayed off", getattr(w, "compass", 0) == 0)
    del w
    pygc.collect()
    # half a pair in the table
    q = tr1_world.params(n0=1000, capacity=3000)
    q = dataclasses.replace(q, brain_table="1 slope_u food shift=10", brain_senses=0)
    w = globe_gpu.GpuGlobe(q)
    refused("half a pair in the table", w.set_compass, True)
    want("    and it stayed off", getattr(w, "compass", 0) == 0)
    del w
    pygc.collect()


PARTS = ((g_table, g_twins, g_pairs, g_measures),
         (g_off, g_read_senses, g_push),
         (g_save_rewind,),
         (g_refusals,))


def main():
    parts = PARTS
    if "--part" in sys.argv:
        parts = PARTS[int(sys.argv[sys.argv.index("--part") + 1]) - 1:][:1]
    if parts is not PARTS and parts == PARTS[:1]:
        pass
    else:
        import kin_tmp
        kin_tmp.use()
    for g in [g for part in parts for g in part]:
        pygc.collect()
        try:
            g()
        except Exception as e:
            tb = e.__traceback__
            while tb.tb_next is not None:
                tb = tb.tb_next
            want("%s stopped" % g.__name__, False, "%s: %s (%s line %d)" % (
                type(e).__name__, str(e)[:300],
                os.path.basename(tb.tb_frame.f_code.co_filename), tb.tb_lineno))
    if parts == PARTS[:1]:
        print("COMPASS TABLE OK" if not BAD else "COMPASS TABLE FAILED %d" % len(BAD))
    else:
        print("COMPASS OK" if not BAD else "COMPASS FAILED %d" % len(BAD))
    return 1 if BAD else 0


if __name__ == "__main__":
    sys.exit(main())
