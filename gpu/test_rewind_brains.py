import sys
import numpy as np
import globe_cpu as gc
import savegame
import rewind as rw


def fail(n, reason):
    print('FAIL: check' + str(n) + ' ' + reason)
    sys.exit(1)


def ok(n, name):
    print('OK: check' + str(n) + ' ' + name)


def params(brains):
    return gc.GlobeParams(N=16, F=4, n0=300, capacity=60000, seed=5,
                          sun_total=6000.0, brains=brains, brain_H=16)


def grab(w, with_brains):
    if not with_brains:
        return (w.get_parts().copy(), w.get_field().copy(), None, None)
    W, HS = w.brains.get_state()
    return (w.get_parts().copy(), w.get_field().copy(), W.copy(), HS.copy())


def state_eq(w, a, with_brains):
    if not np.array_equal(w.get_parts(), a[0]):
        return 'parts'
    if not np.array_equal(w.get_field(), a[1]):
        return 'field'
    if not with_brains:
        return None
    W, HS = w.brains.get_state()
    if not np.array_equal(W, a[2]):
        return 'W'
    if not np.array_equal(HS, a[3]):
        return 'HS'
    return None


def pair_eq(a, b, with_brains):
    if not np.array_equal(a.get_parts(), b.get_parts()):
        return 'parts'
    if not np.array_equal(a.get_field(), b.get_field()):
        return 'field'
    if not with_brains:
        return None
    Wa, HSa = a.brains.get_state()
    Wb, HSb = b.brains.get_state()
    if not np.array_equal(Wa, Wb):
        return 'W'
    if not np.array_equal(HSa, HSb):
        return 'HS'
    return None


def steps(w, n):
    for i in range(n):
        w.step()


def undo_of(w):
    if not hasattr(w, 'undo'):
        return 'MISSING'
    return w.undo


def check1():
    keep = None
    for kind in ('gpu', 'cpu'):
        w = savegame.make(kind, params(1))
        s = rw.Snaps()
        s.take(w)
        steps(w, 30)
        s.take(w)
        a30 = grab(w, True)
        births = 0
        for i in range(30):
            births += int(w.step()['births'])
        s.take(w)
        for i in range(20):
            births += int(w.step()['births'])
        if births <= 0:
            fail(1, kind + ' no births in steps 30..80')
        r1 = s.rewind(w)
        if r1 != 60:
            fail(1, kind + ' first rewind returned ' + str(r1) + ' not 60')
        r2 = s.rewind(w)
        if r2 != 30:
            fail(1, kind + ' second rewind returned ' + str(r2) + ' not 30')
        bad = state_eq(w, a30, True)
        if bad is not None:
            fail(1, kind + ' state after rewind to 30 differs in ' + bad)
        if w.t != 30:
            fail(1, kind + ' w.t after rewind is ' + str(w.t) + ' not 30')
        if len(s) != 2:
            fail(1, kind + ' len(s) is ' + str(len(s)) + ' not 2 after rewinds')
        steps(w, 50)
        w2 = savegame.make(kind, params(1))
        steps(w2, 80)
        bad = pair_eq(w, w2, True)
        if bad is not None:
            fail(1, kind + ' 50 steps after rewind differ from straight 80 in ' + bad)
        if kind == 'gpu':
            keep = (w, s, a30)
    ok(1, 'exact')
    return keep


def check2():
    w = savegame.make('gpu', params(0))
    s = rw.Snaps()
    s.take(w)
    u = undo_of(w)
    if u is not None:
        fail(2, 'w.undo not None right after take with brains off')
    steps(w, 30)
    s.take(w)
    a30 = grab(w, False)
    steps(w, 30)
    s.take(w)
    steps(w, 20)
    r1 = s.rewind(w)
    if r1 != 60:
        fail(2, 'first rewind returned ' + str(r1) + ' not 60')
    r2 = s.rewind(w)
    if r2 != 30:
        fail(2, 'second rewind returned ' + str(r2) + ' not 30')
    bad = state_eq(w, a30, False)
    if bad is not None:
        fail(2, 'state after rewind to 30 differs in ' + bad)
    if w.t != 30:
        fail(2, 'w.t after rewind is ' + str(w.t) + ' not 30')
    if len(s) != 2:
        fail(2, 'len(s) is ' + str(len(s)) + ' not 2 after rewinds')
    for item in s.items:
        if 'memories' in item.arrays or item.undo is not None:
            fail(2, 'snapshot at t ' + str(item.t) + ' has mem or undo not None')
    u = undo_of(w)
    if u is not None:
        fail(2, 'w.undo not None with brains off')
    steps(w, 50)
    w2 = savegame.make('gpu', params(0))
    steps(w2, 80)
    bad = pair_eq(w, w2, False)
    if bad is not None:
        fail(2, '50 steps after rewind differ from straight 80 in ' + bad)
    ok(2, 'brains off')


def check3():
    w = savegame.make('gpu', params(1))
    s = rw.Snaps()
    s.take(w)
    steps(w, 10)
    s.take(w)
    sl = np.array([7], dtype=np.int64)
    w0, hs0 = w.brains.get_rows_fast(sl)
    orig = w0.astype(np.uint32).copy()
    w.undo.append((w.t, sl, w0.copy()))
    w.brains.put_rows(sl, orig ^ np.uint32(0x55), hs0)
    w1, hs1 = w.brains.get_rows_fast(sl)
    w.undo.append((w.t, sl, w1.copy()))
    w.brains.put_rows(sl, orig ^ np.uint32(0xAA), hs1)
    steps(w, 5)
    r = s.rewind(w)
    if r != 10:
        fail(3, 'rewind returned ' + str(r) + ' not 10')
    wr, hsr = w.brains.get_rows_fast(sl)
    if not np.array_equal(wr.astype(np.uint32), orig):
        fail(3, 'slot 7 W row not restored to its value at t 10')
    ok(3, 'newest first')


def check4(keep):
    w, s, a30 = keep
    steps(w, 20)
    r = s.rewind(w)
    if r != 30:
        fail(4, 'rewind returned ' + str(r) + ' not 30')
    if w.undo is not s.items[-1].undo:
        fail(4, 'w.undo is not the undo list of s.items[-1] after rewind to 30')
    if len(w.undo) != 0:
        fail(4, 'undo list after rewind to 30 has ' + str(len(w.undo)) + ' entries')
    bad = state_eq(w, a30, True)
    if bad is not None:
        fail(4, 'state after rewind to 30 differs in ' + bad)
    ok(4, 'again')


def check5():
    w = savegame.make('gpu', params(0))
    s = rw.Snaps(keep=3)
    for i in range(5):
        s.take(w)
        w.step()
    if len(s) != 3:
        fail(5, 'len(s) is ' + str(len(s)) + ' not 3')
    ts = [item.t for item in s.items]
    if ts != [2, 3, 4]:
        fail(5, 'snapshot t are ' + str(ts) + ' not the newest three')
    ok(5, 'keep')


def held(items):
    """The bytes of some snapshots, counted here on our own: each piece once, and the old brains."""
    seen, tot = set(), 0
    for item in items:
        for axis, pieces in item.arrays.values():
            for a in pieces:
                if id(a) not in seen:
                    seen.add(id(a))
                    tot += a.nbytes
        if item.undo is not None:
            tot += item.undo.seen.nbytes + sum(a.nbytes for e in item.undo for a in e if isinstance(a, np.ndarray))
    return tot


def check6():
    # spec REWIND R6: equal pieces are shared between snapshots and count once
    w = savegame.make('gpu', params(0))
    s0 = rw.Snaps()
    for i in range(3):
        s0.take(w)
        w.step()
    two = held(s0.items[1:])
    for budget, want in ((two, 2), (two - 1, 1)):
        w = savegame.make('gpu', params(0))
        s1 = rw.Snaps(budget=budget)
        for i in range(3):
            s1.take(w)
            w.step()
        if len(s1) != want:
            fail(6, 'budget ' + str(budget) + ': len is ' + str(len(s1)) + ' not ' + str(want))
        if s1.nbytes() != held(s0.items[3 - want:]):
            fail(6, 'budget ' + str(budget) + ': nbytes is ' + str(s1.nbytes()))
    w = savegame.make('gpu', params(1))
    s = rw.Snaps()
    s.take(w)
    steps(w, 5)
    s.take(w)
    steps(w, 5)
    s.take(w)
    if s.nbytes() != held(s.items):
        fail(6, 'brains-on nbytes is ' + str(s.nbytes()) + ' not ' + str(held(s.items)))
    ok(6, 'budget edges')


def check7():
    for kind in ('gpu', 'cpu'):
        w = savegame.make(kind, params(1))
        steps(w, 20)
        wb, hsb = w.brains.get_state()
        w.reset(keep_brains=True)
        if w.t != 0:
            fail(7, kind + ' w.t after keep-brains reset is ' + str(w.t) + ' not 0')
        wk, hsk = w.brains.get_state()
        if not np.array_equal(wk, wb):
            fail(7, kind + ' W changed by keep-brains reset')
        if not np.array_equal(hsk, hsb):
            fail(7, kind + ' HS changed by keep-brains reset')
        wn = savegame.make(kind, params(1))
        if not np.array_equal(w.get_parts(), wn.get_parts()):
            fail(7, kind + ' parts after reset differ from a new world parts')
        w.reset()
        wf, hsf = w.brains.get_state()
        wnf, hsfn = wn.brains.get_state()
        if not np.array_equal(wf, wnf):
            fail(7, kind + ' W after full reset differs from new world W')
        if not np.array_equal(hsf, hsfn):
            fail(7, kind + ' HS after full reset differs from new world HS')
    ok(7, 'reset')


def check8():
    w = savegame.make('gpu', params(1))
    s = rw.Snaps()
    s.take(w)
    r = s.rewind(w)
    if r is not None:
        fail(8, 'rewind returned ' + str(r) + ' not None')
    if w.t != 0:
        fail(8, 'w.t is ' + str(w.t) + ' not 0')
    if len(s) != 1:
        fail(8, 'len(s) is ' + str(len(s)) + ' not 1')
    ok(8, 'nothing older')


keep = check1()
check2()
check3()
check4(keep)
check5()
check6()
check7()
check8()
print('REWIND BRAINS OK')
