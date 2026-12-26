# test_think_living.py -- only the living think, and b_senses no longer zeroes: the world must not change by one bit.
# Run from gpu/:  python -B test_think_living.py   -> last line: THINK LIVING OK
import os
import sys

import kin_tmp; kin_tmp.use()
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import globe_cpu as gc
import tr1_world
import globe_gpu

STEPS = 60
fails = []


def need(cond, msg):
    if not cond:
        fails.append(msg)
        print("FAIL " + msg)


def make(living, scr=0, grow=0, **kw):
    w = globe_gpu.GpuGlobe(tr1_world.params(**kw))
    need(w.think_living, "a v2 world must use the living list by default")
    w.think_living = living
    if scr:
        w.set_brain_scramble(True)
    if grow:
        w.set_brain_size(6553, 0)
    return w


def state(w):
    """Every array of the world, the whole X table, and the outputs of the creatures that thought in the last step."""
    s = tr1_world.snapshot(w)
    s["X"] = np.frombuffer(w.device.queue.read_buffer(w.brains.X), np.int32).copy()
    return s


def same(a, b, msg):
    bad = [k for k in a if not np.array_equal(a[k], b[k])]
    need(not bad, "%s: %s differ" % (msg, ", ".join(bad)))


def edit(w):
    """Kill every third creature from outside: the world has to count the living again."""
    P = w.get_parts()
    al = np.flatnonzero(P[gc.ROW_ALIVE] == 1)
    P[gc.ROW_ALIVE][al[::3]] = 0
    w.set_parts(P)


for tag, kw in (("plain", {}), ("scrambled", dict(scr=1)), ("sizes change", dict(grow=1))):
    a, b = make(False, **kw), make(True, **kw)
    born = 0
    for i in range(STEPS):
        ra, rb = a.step(), b.step()
        born += ra["births"]
        need(tr1_world.report(ra) == tr1_world.report(rb), "%s: step %d reports differ" % (tag, i))
        if i in (0, STEPS // 2):
            same(state(a), state(b), "%s step %d" % (tag, i))
        if i == STEPS // 2:
            edit(a)
            edit(b)
    same(state(a), state(b), tag + " end")
    need(born > 0, tag + ": no births, the test shows nothing")
    lst, n = b.last_scramble_debug()
    need(n > 0 and np.all(np.diff(lst.astype(np.int64)) > 0), tag + ": the living list is not ascending")
    # inputs without a table row are 0 for every slot
    used = np.unique(b.sense_rows[:b.n_sense, 0] & 255)
    X = state(b)["X"].reshape(-1, 64)
    need(not np.delete(X, used, axis=1).any(), tag + ": an input without a table row is not 0")
    need(X[:, used].any(), tag + ": all senses are 0")

# a stale X is cleaned when the table is written
b.queue.write_buffer(b.brains.X, 0, np.full(64 * b.p.capacity, 7, np.int32))
b._write_pparams()
a.step()   # keep the two worlds at the same step
b.step()
need(not np.delete(state(b)["X"].reshape(-1, 64), used, axis=1).any(), "stale inputs survive a table write")

# nobody alive: no think, no crash
for w in (a, b):
    P = w.get_parts()
    P[gc.ROW_ALIVE] = 0
    w.set_parts(P)
need(tr1_world.report(a.step()) == tr1_world.report(b.step()), "empty world: reports differ")

# the test can see a mistake: leave the last living creature out
a, b = make(False), make(True)
for i in range(20):
    a.step()
    b._living = b.n_alive() - 1
    b.step()
sa, sb = state(a), state(b)
need(any(not np.array_equal(sa[k], sb[k]) for k in ("parts", "mem")), "leaving a creature out was not noticed")

print("THINK LIVING FAILED (%d)" % len(fails) if fails else "THINK LIVING OK")
sys.exit(1 if fails else 0)
