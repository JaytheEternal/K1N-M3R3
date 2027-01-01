# test_touch.py -- spec SPACING part C: touch as a sense, borrowed touch, the switch, saves and rewind. Needs the graphics card.
# --part 1 brains and sense words, 2 the touch pass alone, 3 the world, 4 saves and the switch in the recipe, 5 rewind; no part = all.
import gc as pygc
import os
import sys
import tempfile

import numpy as np

import kin_tmp

BAD = []
SALT = 0x54434800              # TCH_SALT, spec C5b
FULL = [13107, 13107, 65536]   # spec C1
TOP = 2 ** 31 - 1


def want(name, ok, more=""):
    print("ok  " if ok else "FAIL", name, more if not ok else "", flush=True)
    if not ok:
        BAD.append(name)


def refused(name, f, *a, **k):
    try:
        f(*a, **k)
    except ValueError:
        want(name, True)
        return
    want(name, False, "no ValueError")


def key_rows(touch, living, t, mode, full=FULL):
    """The answer key: what rows 20 to 22 read, (capacity, 3). 0 for every slot that is not alive."""
    from brain import hash3
    out = np.zeros(touch.shape, np.int64)
    if mode == 0 or living.size == 0:
        return out
    d = living
    if mode == 2:
        d = living[(hash3(SALT, t, living) % np.uint64(living.size)).astype(np.int64)]
    a = touch[d].astype(np.int64) * 127
    f = np.array(full, np.int64)
    out[living] = np.clip(np.sign(a) * (np.abs(a) // f), -127, 127)
    return out


# ---------------------------------------------------------------- part 1: brains and sense words

def _key_of(n_rows):
    """The processor's answer key for brains, with 18 or 21 direct rows."""
    import brain_v2 as b2
    import rewind_card      # before the key's folders join the path: one of them holds an older rewind.py
    b2._cpu(4, 16)   # puts the key's folders on the path
    import brain_v2_ref
    import bv2_size_ref
    rows = (1, 2) + tuple(range(4, n_rows + 2))
    brain_v2_ref.REFLEX_ROWS = bv2_size_ref.REFLEX_ROWS = rows
    return b2


def _births(n_rows):
    b2 = _key_of(n_rows)
    cap, n = 1200, 600
    for h0, grow16 in ((16, 0), (4, 16384), (32, 16384)):
        gpu = b2.GpuBrainsV2(cap, seed=9, per=500, h0=h0, grow16=grow16)
        if n_rows == 21:
            gpu.n_ref = 21
        else:
            want("a new brain table has 18 direct rows", getattr(gpu, "n_ref", None) == 18)
        key = b2._cpu(cap, h0, seed=9, grow16=grow16)
        born, bad = np.arange(n), []
        b2.cpu_founders(key, born, 3)
        gpu.randomize(born, 3)
        b2._rows_match(gpu, key, born, bad, "founders")   # unborn slots: the key says h0, the card 0
        wr = b2.unpack(gpu.get_rows(born)[0])["wr"]
        want("%d rows, width %d: founders equal the key" % (n_rows, h0), not bad, str(bad[:4]))
        want("%d rows, width %d: direct weights of rows 20 to 22 %s" % (n_rows, h0, "random" if n_rows == 21 else "0"),
             bool(wr[:, 20:23].any(axis=(0, 2)).all()) == (n_rows == 21) and not wr[:, 23:].any() and not wr[:, [0, 3]].any())
        for r in range(6):
            ch, pa = (born + n, born) if r % 2 == 0 else (born, born + n)
            b2._round(gpu, key, ch, pa, 100 + r, 655, 4, 655, 32)
            b2._rows_match(gpu, key, np.arange(cap), bad, "round %d" % r)
        want("%d rows, width %d: six rounds of births equal the key" % (n_rows, h0), not bad, str(bad[:4]))


def g_brains_18():
    _births(18)


def g_brains_21():
    _births(21)


def g_brains_change():
    """The number of rows is changed in a running table: 18, then 21, then 18 again."""
    b2 = _key_of(18)
    want("pool sizes", [b2.pool_size(h) for h in (4, 32)] == [480, 3728] and [b2.pool_size(h, 21) for h in (4, 32)] == [504, 3752])
    cap, n = 800, 400
    gpu, key = b2.GpuBrainsV2(cap, seed=4, h0=16), b2._cpu(cap, 16, seed=4)
    born, bad = np.arange(n), []
    b2.cpu_founders(key, born, 3)
    gpu.randomize(born, 3)
    for r, rows in enumerate((18, 21, 21)):
        _key_of(rows)
        gpu.n_ref = rows
        ch, pa = (born + n, born) if r % 2 == 0 else (born, born + n)
        b2._round(gpu, key, ch, pa, 50 + r, 655, 4, 655, 32)
        b2._rows_match(gpu, key, np.arange(cap), bad, "round %d" % r)
    want("18, 21, 21 rows in one table: births equal the key", not bad, str(bad[:4]))
    # back to 18: children keep what their parents had in rows 20 to 22, no change reaches them (the key drops them, so look by hand)
    _key_of(18)
    gpu.n_ref = 18
    ch, pa = born, born + n
    b2._round(gpu, key, ch, pa, 60, 655, 4, 655, 32)
    was, now = (b2.unpack(gpu.get_rows(s)[0]) for s in (pa, ch))
    want("births with 21 rows reached the direct weights of rows 20 to 22", bool(was["wr"][:, 20:23].any()))
    want("18 again: those weights are only handed down", np.array_equal(was["wr"][:, 20:23], now["wr"][:, 20:23]))
    want("    and everything else equals the key", np.array_equal(now["wr"][:, :20], key.wr[ch][:, :20]) and all(
        np.array_equal(now[k], getattr(key, k)[ch]) for k in ("win", "whh", "wout", "bh", "bo", "h")))


def g_words():
    import senses
    import tr1_world
    import dataclasses
    words = "; ".join("%d touch axis=%d full=%d" % (20 + a, a, FULL[a]) for a in range(3))
    want("the three rows", senses.parse(words, 4) == [(20 + a, 8, 0, 0, a, FULL[a], 0) for a in range(3)])
    for bad in ("20 touch axis=3 full=5", "20 touch axis=0", "20 touch full=5", "20 touch axis=0 full=0", "19 touch axis=0 full=5",
                "21 touch axis=0 full=5", "20 touch food axis=0 full=5", "20 touch axis=-1 full=5"):
        refused("refused: " + bad, senses.parse, bad, 4)
    p = tr1_world.params()
    want("touch_fulls: no touch rows in the table = the spec's numbers", list(senses.touch_fulls(p)) == FULL)
    q = dataclasses.replace(p, brain_table=p.brain_table + "; 21 touch axis=1 full=999")
    want("touch_fulls: a table's own number wins", list(senses.touch_fulls(q)) == [13107, 999, 65536])
    q = dataclasses.replace(p, brain_table=p.brain_table + "; 22 const value=5")
    refused("touch_fulls: row 22 holds another sense", senses.touch_fulls, q)
    want("the table of today is unchanged", senses.rows(p)[1] == 20 and not any(t[1] == 8 for t in senses.parse(p.brain_table, p.F)))


# ---------------------------------------------------------------- part 2: the touch pass alone

def read_x(w):
    return np.frombuffer(w.device.queue.read_buffer(w.brains.X), np.int32).reshape(w.p.capacity, 64).copy()


def small(**kw):
    """A world with brain v2 and about a third of its slots alive, scattered; no step is taken."""
    import globe_cpu as gc
    import globe_gpu
    import tr1_world
    pygc.collect()
    w = globe_gpu.GpuGlobe(tr1_world.params(**dict(dict(n0=1000, capacity=3000), **kw)))
    P = w.get_parts()
    P[gc.ROW_ALIVE] = np.random.default_rng(5).random(3000) < 0.33
    w.set_parts(P)
    return w, np.flatnonzero(P[gc.ROW_ALIVE] == 1)


def some_touch(cap, living):
    """Touch of every size, the largest ones too; 0 for slots not alive."""
    rng = np.random.default_rng(8)
    T = np.zeros((cap, 3), np.int64)
    n = living.size
    T[living, :2] = rng.integers(-20000, 20001, (n, 2))
    T[living, 2] = rng.integers(0, 90001, n)
    for k, row in enumerate(((TOP, -TOP, TOP), (-TOP, TOP, 0), (103, -103, 516), (104, -104, 517), (13107, -13107, 65536),
                             (13003, -13004, 65019), (-1, 1, 1))):
        T[living[k]] = row
    return T.astype(np.int32)


def g_pass():
    import spacing_gpu
    w, living = small()
    cap = w.p.capacity
    s = spacing_gpu.Spacing(w)
    want("a new table holds no touch", not s.touch().any())
    T = some_touch(cap, living)
    s.set_touch(T, 7)
    want("set_touch, touch: the same numbers back", np.array_equal(s.touch(), T) and s.touch().dtype == np.int32 and s.last_stamp == 7)
    w.queue.write_buffer(w.slist_buf, 0, living.astype(np.uint32))
    w.queue.write_buffer(w.slistn_buf, 0, np.array([living.size], np.uint32))
    base = np.random.default_rng(2).integers(-127, 128, (cap, 64)).astype(np.int32)
    for full in (FULL, [50, 999, 2 ** 31 - 1]):
        for mode in (0, 1, 2):
            for t in (7, 123456):   # the step number only picks the donors
                w.queue.write_buffer(w.brains.X, 0, base)
                s.sense_run(t, mode, full)
                got, need = read_x(w), base.copy()
                need[:, 20:23] = key_rows(T, living, t, mode, full)
                want("mode %d, full %s, step %d: rows 20 to 22 equal the key" % (mode, full, t), np.array_equal(got[:, 20:23], need[:, 20:23]),
                     "%d of %d differ" % ((got[:, 20:23] != need[:, 20:23]).sum(), 3 * cap))
                want("    no other row is touched", np.array_equal(np.delete(got, [20, 21, 22], 1), np.delete(need, [20, 21, 22], 1)))
    # a slot whose stamp is not the last one reads 0, for itself and for those who borrow from it
    stamp = np.full(cap, 7, np.uint32)
    stamp[living[::3]] = 0
    w.queue.write_buffer(s.stamp_buf, 0, stamp)
    T2 = T.copy()
    T2[stamp != 7] = 0
    for mode in (1, 2):
        s.sense_run(7, mode, FULL)
        want("mode %d: an old stamp reads 0" % mode, np.array_equal(read_x(w)[:, 20:23], key_rows(T2, living, 7, mode)))
    s.clear()
    s.sense_run(7, 1, FULL)
    want("after clear() everything reads 0", not read_x(w)[:, 20:23].any() and not s.touch().any())
    s.set_touch(T * 0, 0)
    want("set_touch at step 0", not s.touch().any() and s.last_stamp == 0)
    refused("set_touch at step 0 with touch in it", s.set_touch, T, 0)
    for t in (0, 7):
        refused("set_touch, wrong shape, step %d" % t, s.set_touch, T[1:], t)
    # nobody alive: no crash, everything reads 0
    w.set_parts(np.zeros_like(w.get_parts()))
    w.queue.write_buffer(w.slistn_buf, 0, np.array([0], np.uint32))
    s.set_touch(T, 7)
    for mode in (1, 2):
        w.queue.write_buffer(w.brains.X, 0, base)
        s.sense_run(7, mode, FULL)
        want("mode %d: nobody alive, all 0" % mode, not read_x(w)[:, 20:23].any())


# ---------------------------------------------------------------- part 3: the world

def alive_of(w):
    import globe_cpu as gc
    return np.flatnonzero(w.get_parts()[gc.ROW_ALIVE] == 1)


def differs(a, b):
    """What differs between two worlds: the state, what spacing is set to, and the touch."""
    import full_world as fw
    out = fw.same(fw.state(a), fw.state(b))
    for name in ("spacing", "body_r16", "touch_mode"):
        if getattr(a, name) != getattr(b, name):
            out.append("%s %s/%s" % (name, getattr(a, name), getattr(b, name)))
    if not np.array_equal(a.touch(), b.touch()):
        out.append("touch")
    if a.brains.n_ref != b.brains.n_ref:
        out.append("n_ref")
    return out


def g_switch():
    import full_world as fw
    w = fw.world()
    want("a new world: no spacing, mode 1, 18 rows", (w.spacing, w.touch_mode, w.brains.n_ref) == (0, 1, 18))
    for bad in (3, -1, True, 1.0, None):
        refused("touch_mode %r" % (bad,), w.set_spacing, 8, 10923, bad)
    want("a refused call changes nothing", (w.spacing, w.touch_mode, w.brains.n_ref) == (0, 1, 18))
    refused("set_touch without spacing", w.set_touch, np.zeros((w.p.capacity, 3), np.int32))
    for mode in (0, 1, 2):
        w.set_spacing(8, touch_mode=mode)
        want("mode %d: 21 rows" % mode, (w.spacing, w.body_r16, w.touch_mode, w.brains.n_ref) == (8, 10923, mode, 21))
    refused("set_touch, wrong shape", w.set_touch, np.zeros((5, 3), np.int32))
    w.set_spacing(8)
    fw.run(w, 15)
    X = read_x(w)[:, 20:23]
    want("touch is felt", bool(X.any()), "all 0 after 15 steps")
    w.set_spacing(0)
    want("off: 18 rows, no touch", w.brains.n_ref == 18 and not w.touch().any())
    want("off: the next senses read 0 in rows 20 to 22", not w.read_senses()[:, 20:23].any())
    fw.run(w, 1)
    want("off: so does the next step", not read_x(w)[:, 20:23].any())
    w.set_spacing(4, 5000, 2)
    fw.run(w, 15)
    w.reset()
    want("reset: off, mode 1, 18 rows, no touch", (w.spacing, w.body_r16, w.touch_mode, w.brains.n_ref) == (0, 10923, 1, 18)
         and not w.touch().any() and not w.read_senses()[:, 20:23].any())
    del w
    import dataclasses
    import globe_gpu
    import tr1_world
    p = tr1_world.params(n0=100, capacity=1000)
    w = globe_gpu.GpuGlobe(dataclasses.replace(p, brain_table=p.brain_table + "; 22 const value=5"))
    refused("row 22 holds another sense", w.set_spacing, 8)
    want("    and nothing was switched on", w.spacing == 0 and w.brains.n_ref == 18)


def g_senses():
    """In one world: every row read in each mode equals the key's, by read_senses and in the step itself."""
    import full_world as fw
    for scramble in (0, 1):
        w = fw.world()
        w.set_spacing(8)
        fw.run(w, 12)
        if scramble:
            w.set_brain_scramble(1)
        for mode in (1, 2, 0, 2):
            T, living, t, rows = w.touch(), alive_of(w), w.t, {}
            for m in (0, 1, 2):
                w.set_spacing(8, touch_mode=m)
                rows[m] = w.read_senses(scrambled=bool(scramble))
                want("scramble %d, step %d, mode %d: read_senses equals the key" % (scramble, t, m),
                     np.array_equal(rows[m][:, 20:23], key_rows(T, living, t, m)) and np.array_equal(w.touch(), T))
            want("    the other rows are the same in all three", all(
                np.array_equal(np.delete(rows[m], [20, 21, 22], 1), np.delete(rows[1], [20, 21, 22], 1)) for m in (0, 2)))
            want("    touch is there and is borrowed", bool(rows[1][:, 20:23].any()) and not np.array_equal(rows[1], rows[2]))
            w.set_spacing(8, touch_mode=mode)
            fw.run(w, 1)
            want("    the step itself, mode %d" % mode, np.array_equal(read_x(w)[:, 20:23], rows[mode][:, 20:23]))
        if not scramble:   # every slot thinks instead of the living only: the list of the living is needed all the same
            w.think_living = False
            need = key_rows(w.touch(), alive_of(w), w.t, 2)
            fw.run(w, 1)
            want("borrowed, when every slot thinks: the step equals the key", np.array_equal(read_x(w)[:, 20:23], need))
        del w


def g_same_until_felt():
    """Numb, real and borrowed are one world until a brain reads touch; 21 rows are used at births in all three."""
    import brain_v2
    import full_world as fw
    worlds, born = [], 0
    for mode in (0, 1, 2):
        w = fw.world()
        w.set_spacing(8, 0, mode)   # bodies of size 0 never meet
        for _ in range(50):
            born += fw.run(w, 1)["births"]
        worlds.append(w)
    a, b, c = worlds
    want("there were births (%d)" % born, born > 0)
    want("nobody touched anybody yet", not any(w.touch().any() for w in worlds))
    d = [x for other in (b, c) for x in fw.same(fw.state(a), fw.state(other))]
    want("numb, real and borrowed: the same world", d == [], str(d))
    wr = brain_v2.unpack(a.brains.get_rows(alive_of(a))[0])["wr"]
    want("children's changes reach the direct weights of touch", bool(wr[:, 20:23].any()) and not wr[:, 23:].any())
    for mode, w in enumerate(worlds):
        w.set_spacing(8, 10923, mode)
        fw.run(w, 20)
    s = [fw.state(w) for w in worlds]
    want("once touch is felt the three go their own ways", all("parts" in fw.same(s[i], s[j]) for i, j in ((0, 1), (0, 2), (1, 2))))
    del worlds, a, b, c, w
    w = fw.world()
    fw.run(w, 50)
    wr = brain_v2.unpack(w.brains.get_rows(alive_of(w))[0])["wr"]
    want("without spacing those weights stay 0", not wr[:, 20:23].any())


def g_one_alone():
    import globe_cpu as gc
    w, living = small()
    w.set_spacing(8)
    P = w.get_parts()
    P[gc.ROW_ALIVE] = 0
    P[gc.ROW_ALIVE, living[40]] = 1
    w.set_parts(P)
    T = np.zeros((w.p.capacity, 3), np.int32)
    T[living[40]] = (5000, -7000, 30000)
    w.t = 9
    w.set_touch(T)
    want("set_touch in a world", np.array_equal(w.touch(), T))
    got = {}
    for mode in (1, 2):
        w.set_spacing(8, touch_mode=mode)
        got[mode] = w.read_senses()
    want("one creature alone borrows from itself", np.array_equal(got[1], got[2])
         and got[1][living[40], 20:23].tolist() == [48, -67, 58], str(got[1][living[40], 20:23]))
    import tr1_world
    w, living = small(brain_table=tr1_world.params().brain_table + "; 21 touch axis=1 full=999")
    w.set_spacing(8)
    w.t = 9
    T = some_touch(w.p.capacity, living)
    w.set_touch(T)
    want("a table's own number for touch is used", np.array_equal(w.read_senses()[:, 20:23], key_rows(T, living, 9, 1, [13107, 999, 65536])))
    w.set_spacing(0)
    want("    and that row reads 0 with spacing off", not w.read_senses()[:, 20:23].any())


def g_signs():
    """On every face, in all four directions: shoved from behind while crossing the edge, and shoved aside in the middle."""
    import globe_cpu as gc
    w, _living = small()
    w.set_spacing(8)
    L, sq = w.p.L, 65536
    for axis, sign in ((0, 1), (0, -1), (1, 1), (1, -1)):
        P = np.zeros_like(w.get_parts())
        for face in range(6):
            # 4 face, 4 face + 1: the front one starts a tenth of a square before the edge, the other a fifth behind it; both go half
            # a square on. 4 face + 2, + 3: two at rest in the middle of the face, a fifth of a square apart along the first axis.
            for back in (0, 1):
                k, pos = 4 * face + back, [(8 + 3 * face) * sq // 2] * 2   # no two pairs come over one edge at the same place
                pos[axis] = (L - 6554 - 13107 * back) if sign == 1 else (6554 + 13107 * back)
                P[gc.ROW_FACE, k], P[gc.ROW_PU, k], P[gc.ROW_PV, k] = face, pos[0], pos[1]
                P[gc.ROW_VU + axis, k] = (sign * 32768) % 2 ** 32
                P[gc.ROW_FACE, k + 2], P[gc.ROW_PU, k + 2], P[gc.ROW_PV, k + 2] = face, L // 2 + 13107 * back, L // 2
        P[gc.ROW_E, :24], P[gc.ROW_ALIVE, :24] = 1 << 20, 1
        w.set_parts(P)
        w._spacing.run(w.t, 8, 10923)
        w.t += 1
        Q, X = w.get_parts(), w.read_senses()[:24, 20:23].astype(np.int64)
        V = Q[gc.ROW_VU:gc.ROW_VV + 1, :24].view(np.int32).T.astype(np.int64)
        front = np.arange(0, 24, 4)
        ahead = (X[front, :2] * V[front]).sum(1)
        across = X[front, 0] * V[front, 1] - X[front, 1] * V[front, 0]
        tag = "axis %d, direction %d: " % (axis, sign)
        want(tag + "six creatures went over an edge", bool((Q[gc.ROW_FACE, front] != np.arange(6)).all()), str(Q[gc.ROW_FACE, front]))
        want("    shoved from behind reads as a shove forward, in the axes of the new face",
             bool(((ahead > 0) & (np.abs(across) * 8 <= ahead) & (X[front, 2] > 0)).all()), str(X[front].tolist()))
        a, b = X[front + 2], X[front + 3]
        want("    the left one is shoved left, the right one right", bool((a[:, 0] < 0).all() and (b[:, 0] > 0).all() and (a[:, 2] > 0).all()
             and (b[:, 2] > 0).all() and not a[:, 1].any() and not b[:, 1].any()), str([a.tolist(), b.tolist()]))


def g_middle():
    """Spacing switched on and off in the middle of a run: the same again, byte for byte, books right on every step."""
    import full_world as fw

    def go():
        w = fw.world()
        fw.run(w, 30)
        w.set_spacing(8, 10923, 2)
        fw.run(w, 15)
        w.set_spacing(4, 8000, 1)
        fw.run(w, 10)
        w.set_spacing(0)
        fw.run(w, 10)
        return w
    a, b = go(), go()
    d = differs(a, b)
    want("on, changed and off again: twice the same world", d == [], str(d))


# ---------------------------------------------------------------- part 4: saves and the switch in the recipe

def packed_same(a, b):
    import savegame
    return savegame.differences(savegame.pack(a), savegame.pack(b))


def g_save():
    import full_world as fw
    import savegame
    path = os.path.join(tempfile.gettempdir(), "test_touch.npz")
    for n, r16, mode in ((8, 10923, 1), (4, 9000, 2), (8, 10923, 0)):
        w = fw.world()
        fw.run(w, 20)
        w.set_spacing(n, r16, mode)
        fw.run(w, 12)
        savegame.save(w, path)
        v, _ = savegame.load(path)
        want("mode %d: the save opens with its settings" % mode, (v.spacing, v.body_r16, v.touch_mode, v.brains.n_ref) == (n, r16, mode, 21))
        want("mode %d: and with its touch" % mode, bool(w.touch().any()) and np.array_equal(v.touch(), w.touch()))
        want("mode %d: packed again it is the same" % mode, packed_same(w, v) == [], str(packed_same(w, v)))
        fw.run(w, 12)
        fw.run(v, 12)
        d = packed_same(w, v)
        want("mode %d: both go on as one world" % mode, d == [] and np.array_equal(w.touch(), v.touch()), str(d))
        if mode == 2:
            w.set_spacing(0)
            savegame.save(w, path)
            v, _ = savegame.load(path)
            fw.run(w, 10)
            fw.run(v, 10)
            d = packed_same(w, v)
            want("switched off: nothing of spacing is left behind", d == [] and v.spacing == 0, str(d))
            want("switched off: the save has no new names", not {"spacing", "touch"} & set(savegame.pack(w)))
        del w, v
        pygc.collect()


def g_old_save():
    """A save from before touch: spacing is switched on after the load; nothing is rewired (spec C4)."""
    import brain_v2
    import full_world as fw
    import savegame
    path = os.path.join(tempfile.gettempdir(), "test_touch.npz")
    w = fw.world()
    fw.run(w, 20)
    savegame.save(w, path)
    v, _ = savegame.load(path)
    for x in (w, v):
        x.set_spacing(8)
    b = brain_v2.unpack(v.brains.get_rows(alive_of(v))[0])
    want("an old save: direct weights of touch 0, weights into the hidden cells there", not b["wr"][:, 20:23].any() and bool(b["win"][:, 20:23].any()))
    want("switching on changes no brain", packed_same(w, v) == [])
    fw.run(w, 12)
    fw.run(v, 12)
    d = packed_same(w, v)
    want("the old save and the running world go on as one", d == [] and np.array_equal(w.touch(), v.touch()) and bool(w.touch().any()), str(d))


def g_damaged():
    import full_world as fw
    import globe_cpu as gc
    import savegame
    path = os.path.join(tempfile.gettempdir(), "test_touch.npz")
    w = fw.world()
    w.set_spacing(8)
    fw.run(w, 5)
    good = savegame.pack(w)
    want("the names in a save", good["spacing"].tolist() == [8, 10923, 1] and good["touch"].shape == (alive_of(w).size, 3)
         and good["touch"].dtype == np.int32 and np.array_equal(good["touch"], w.touch()[alive_of(w)]))
    del w
    changes = (("touch", None), ("spacing", None), ("touch", good["touch"][1:]), ("spacing", np.array([8, 10923])),
               ("spacing", np.array([17, 10923, 1])), ("spacing", np.array([0, 10923, 1])), ("spacing", np.array([8, 10923, 3])),
               ("spacing", np.array([8, 10924, 1])))
    for name, value in changes:
        bad = dict(good)
        if value is None:
            del bad[name]
        else:
            bad[name] = value
        with open(path, "wb") as fh:
            np.savez(fh, **bad)
        pygc.collect()
        refused("damaged save: %s %s" % (name, None if value is None else value.shape if name == "touch" else value), savegame.load, path)
    # a plain world without brains: on the card yes, on the processor no
    p = gc.GlobeParams(N=16, F=4, n0=600, capacity=8000, seed=3, sun_total=1500.0)
    w = savegame.make("gpu", p)
    w.set_spacing(8)
    fw.run(w, 10)
    savegame.save(w, path)
    v, _ = savegame.load(path)
    want("a world without brains: saved with its touch", packed_same(w, v) == [] and v.spacing == 8 and np.array_equal(v.touch(), w.touch()))
    refused("the processor does not open it", savegame.load, path, "cpu")
    c = savegame.make("cpu", p)
    want("a processor world without spacing is saved as before", not {"spacing", "touch"} & set(savegame.pack(c)))
    c.spacing = 8
    refused("a processor world with spacing is not saved", savegame.pack, c)


def g_recipe():
    import full_world as fw
    import globe_cpu as gc
    import recipe
    import savegame

    def offer(w):
        return [(s["name"], s["on"]) for s in recipe.switches(w) if s["key"] == "spacing"]
    p = recipe.lowlands_params(32, seed=7)
    w = recipe.new("lowlands", p)
    want("offered, and off", offer(w) == [("Bodies take room", False)])
    fw.run(w, 20)
    want("on", recipe.flip(w, "spacing", True) and (w.spacing, w.body_r16, w.touch_mode) == (8, 10923, 1) and offer(w)[0][1])
    fw.run(w, 30)
    want("on again writes nothing", not recipe.flip(w, "spacing", True) and len(w.record["changes"]) == 1)
    want("off", recipe.flip(w, "spacing", False) and w.spacing == 0)
    fw.run(w, 5)
    recipe.flip(w, "spacing", True)
    fw.run(w, 15)
    want("written down", w.record["changes"] == [[20, "spacing", [8, 10923, 1]], [50, "spacing", False], [55, "spacing", [8, 10923, 1]]],
         str(w.record["changes"]))
    d = packed_same(w, recipe.rerun(w.record, 70))
    want("made again from its record: the same world", d == [], str(d))
    w.set_spacing(8, 9000, 2)
    want("borrowed counts as on and stays borrowed", not recipe.flip(w, "spacing", True) and w.touch_mode == 2)
    w.set_spacing(0)
    w.set_brain_walk(1, 1000)
    want("not offered with the blind walk", offer(w) == [])
    del w
    c = savegame.make("cpu", gc.GlobeParams(N=8, n0=20, capacity=2000, seed=3))
    want("not offered by the processor's world", offer(c) == [])

    def rec(value):
        return dict(rules="0.3.6", start=None, changes=[[5, "spacing", value]])
    for good in (False, [8, 10923, 1], [4, 0, 2], [16, 10923, 0]):
        want("a good record: %s" % (good,), recipe.check(rec(good)) == rec(good))
    for bad in (True, 8, [8], [8, 10923], [0, 10923, 1], [17, 10923, 1], [8, 10924, 1], [8, -1, 1], [8, 10923, 3], [8, 10923, -1], [-1, 10923, 1],
                [8, 10923, True], [8.0, 10923, 1]):
        refused("a damaged record: %s" % (bad,), recipe.check, rec(bad))


# ---------------------------------------------------------------- part 5: rewind

def _ways():
    import rewind
    import rewind_card

    def whole(h, w):
        h.take(w)

    def smooth(h, w):
        h.take_smooth(w)

    def card(h, w):
        h.take_card(w, 6 * 10 ** 9)   # the room is given, not measured: a loaded model must not change what is tested
    return (("whole", rewind.Snaps, whole), ("smooth", rewind.Snaps, smooth), ("card", rewind_card.CardHistory, card))


def g_rewind():
    import full_world as fw
    for name, make, take in _ways():
        for before, after in (((8, 10923, 1), None), ((4, 9000, 2), (0, 10923, 1)), ((0, 10923, 1), (8, 10923, 2)), ((8, 10923, 0), (8, 5000, 2))):
            pygc.collect()
            w, h = fw.world(), make()
            fw.run(w, 15)
            w.set_spacing(*before)
            fw.run(w, 10)
            take(h, w)
            at, T = fw.state(w), w.touch()
            if after is not None:
                w.set_spacing(*after)
            fw.run(w, 12)
            end = fw.state(w)
            tag = "%s history, %s%s" % (name, before, "" if after is None else ", then " + str(after))
            t = h.rewind(w)
            d = fw.same(at, fw.state(w))
            want(tag + ": back at step 25", t == 25 and d == [], "%s %s" % (t, d))
            want("    spacing as it was", (w.spacing, w.body_r16, w.touch_mode, w.brains.n_ref) == before + (21 if before[0] else 18,),
                 str((w.spacing, w.body_r16, w.touch_mode, w.brains.n_ref)))
            want("    touch as it was", np.array_equal(w.touch(), T) and bool(T.any()) == bool(before[0]))
            if after is not None:
                w.set_spacing(*after)
            fw.run(w, 12)
            d = fw.same(end, fw.state(w))
            want("    and the same future", d == [], str(d))
            h.clear()
            del w, h


PARTS = ((g_words, g_brains_18, g_brains_21, g_brains_change), (g_pass,),
         (g_switch, g_senses, g_same_until_felt, g_one_alone, g_signs, g_middle), (g_save, g_old_save, g_damaged, g_recipe), (g_rewind,))


def main():
    kin_tmp.use()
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
    print("TOUCH OK" if not BAD else "TOUCH FAILED %d" % len(BAD))
    return 1 if BAD else 0


if __name__ == "__main__":
    sys.exit(main())
