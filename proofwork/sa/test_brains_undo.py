import sys
import numpy as np
import globe_cpu as gc
import savegame
import brain

BW = brain.layout(16)['BW']
STEPS = 40


def fail(n, reason):
    print('FAIL: check%d %s' % (n, reason))
    sys.exit(1)


def ok(n, name):
    print('OK: check%d %s' % (n, name))


def make_world(kind, brains=1):
    p = gc.GlobeParams(N=16, F=4, n0=300, capacity=60000, seed=5,
                       sun_total=6000.0, brains=brains, brain_H=16)
    return savegame.make(kind, p)


def snapshot(w):
    W, HS = w.brains.get_state()
    return w.get_parts(), w.get_field(), W, HS


def run40(kind, undo_on):
    w = make_world(kind)
    if undo_on:
        w.undo = []
    infos = []
    for _ in range(STEPS):
        info = w.step()
        infos.append((info['t'], info['births']))
    return w, infos


def check1():
    if make_world('gpu').undo is not None:
        fail(1, 'gpu world.undo is not None after make')
    if make_world('cpu').undo is not None:
        fail(1, 'cpu world.undo is not None after make')
    ok(1, 'default off')


def check2():
    for kind in ('gpu', 'cpu'):
        wa, _ = run40(kind, False)
        wb, _ = run40(kind, True)
        pa, fa, Wa, Hsa = snapshot(wa)
        pb, fb, Wb, Hsb = snapshot(wb)
        if not (np.array_equal(pa, pb) and np.array_equal(fa, fb)):
            fail(2, 'undo on changes parts or field on %s' % kind)
        if not (np.array_equal(Wa, Wb) and np.array_equal(Hsa, Hsb)):
            fail(2, 'undo on changes brain tables on %s' % kind)
    ok(2, 'no effect')


def check3():
    for kind in ('gpu', 'cpu'):
        w, infos = run40(kind, True)
        log = w.undo
        birth_idx = [i for i in range(len(infos)) if infos[i][1] > 0]
        if len(log) != len(birth_idx):
            fail(3, '%s: %d entries for %d birth steps' % (kind, len(log), len(birth_idx)))
        if len(log) < 5:
            fail(3, '%s: only %d entries, check proves nothing' % (kind, len(log)))
        prev_t = None
        for e, i in zip(log, birth_idx):
            t, slots, W = e
            if t != infos[i][0]:
                fail(3, '%s: entry t %s != step t %s' % (kind, t, infos[i][0]))
            if prev_t is not None and t <= prev_t:
                fail(3, '%s: entry t not strictly rising' % kind)
            prev_t = t
            if slots.dtype != np.int64:
                fail(3, '%s: slots dtype %s is not int64' % (kind, slots.dtype))
            if len(slots) != infos[i][1]:
                fail(3, '%s: %d slots but %d births' % (kind, len(slots), infos[i][1]))
            if W.dtype != np.uint32 or W.shape != (len(slots), BW):
                fail(3, '%s: W dtype %s shape %s is wrong' % (kind, W.dtype, W.shape))
    ok(3, 'entries')


def check4():
    wg, _ = run40('gpu', True)
    wc, _ = run40('cpu', True)
    if [e[0] for e in wg.undo] != [e[0] for e in wc.undo]:
        fail(4, 'entry t lists differ between gpu and cpu')
    for ge, ce in zip(wg.undo, wc.undo):
        og = np.argsort(ge[1])
        oc = np.argsort(ce[1])
        if not np.array_equal(ge[1][og], ce[1][oc]):
            fail(4, 'sorted slots differ at t %s' % ge[0])
        if not np.array_equal(ge[2][og], ce[2][oc]):
            fail(4, 'W rows differ at t %s' % ge[0])
    ok(4, 'gpu == cpu')


def check5():
    for kind in ('gpu', 'cpu'):
        w = make_world(kind)
        for _ in range(10):
            w.step()
        W0 = w.brains.get_state()[0].copy()
        w.undo = []
        for _ in range(STEPS):
            w.step()
        for t, slots, W in reversed(w.undo):
            w.brains.put_rows(slots, W, w.brains.get_rows_fast(slots)[1])
        W1 = w.brains.get_state()[0]
        if W1.shape != W0.shape or not np.array_equal(W1, W0):
            fail(5, 'weights not restored exactly on %s' % kind)
    ok(5, 'exact undo')


def check6():
    for kind in ('gpu', 'cpu'):
        w = make_world(kind, brains=0)
        w.undo = []
        for _ in range(20):
            w.step()
        if len(w.undo) != 0:
            fail(6, 'brains-off %s logged %d entries' % (kind, len(w.undo)))
    ok(6, 'brains off')


check1()
check2()
check3()
check4()
check5()
check6()
print('BRAINS UNDO OK')
