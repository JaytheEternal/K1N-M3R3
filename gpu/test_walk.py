# test_walk.py -- consult 23 blind-walk dial (GpuGlobe.set_brain_walk). Run: python -B test_walk.py -> last line WALK OK
import dataclasses

import numpy as np

import globe_cpu as gc
import globe_gpu
import make_ref_scr


def world(**kw):
    p = dataclasses.replace(make_ref_scr.world_a(), bp_on=1, taxis_gain=0.0, **kw)
    return globe_gpu.GpuGlobe(p)


def go(w, n):
    births = 0
    for _ in range(n):
        r = w.step()
        assert r["error"] == 0 and not r["overflow"], r
        births += r["births"]
    return births


def vec(h):
    return (h & 65535).astype(np.int64) - 32768, (h >> 16).astype(np.int64) - 32768


# a. size 0 = the 'no push' arm of consult 22, byte for byte (taxis 0), in both modes
w = world()
w.set_brain_dials(1, 0)
assert go(w, 150) > 0
ref = w.get_parts()
for mode in (1, 2):
    w = world()
    w.set_brain_walk(mode, 0)
    go(w, 150)
    assert np.array_equal(w.get_parts(), ref), "a mode %d size 0 differs from no push" % mode
print("OK a size 0 == no push (150 steps, both modes)")

# b. off again = today: a walk switched on and off before any step changes nothing
w = world()
go(w, 100)
ref = w.get_parts()
w = world()
w.set_brain_walk(1, 3000)
w.set_brain_walk(0)
go(w, 100)
assert np.array_equal(w.get_parts(), ref), "b on-off differs"
print("OK b on then off == today")

# c. fixed heading: unit length, uniform, kept while a creature stays on its face, turned (not redrawn) at an edge
w = world(noise=0.0)
w.set_brain_walk(1, 4000)
go(w, 1)
P0, h0 = w.get_parts(), w.walk_headings()
al = (P0[gc.ROW_ALIVE] == 1) & (h0 != 0)   # step 1's newborns (0) draw on their first step
assert al.sum() > 4000
x, y = vec(h0[al])
assert abs(np.hypot(x, y) - 16384).max() < 20, "c length"   # whole-number roots: up to ~0.1% off for a tiny draw
assert np.hypot(x.mean(), y.mean()) < 16384 * 0.05, "c not uniform"
same = al.copy()
turned = 0
for _ in range(120):
    r = w.step()
    P1, h1 = w.get_parts(), w.walk_headings()
    n = int(r["births"])
    if n:
        kids = np.frombuffer(w.device.queue.read_buffer(w.brains.LIST, 0, 8 * n), np.uint32).reshape(n, 2)[:, 0]
        assert (h1[kids] == 0).all(), "c a newborn kept a heading"
        same[kids] = False
    same &= P1[gc.ROW_ALIVE] == 1
    stay = same & (P1[gc.ROW_FACE] == P0[gc.ROW_FACE])
    move = same & (P1[gc.ROW_FACE] != P0[gc.ROW_FACE])
    assert np.array_equal(h1[stay], h0[stay]), "c heading changed inside a face"
    a, b = vec(h0[move])
    c, d = vec(h1[move])
    assert ((np.abs(a) == np.abs(c)) & (np.abs(b) == np.abs(d)) | (np.abs(a) == np.abs(d)) & (np.abs(b) == np.abs(c))).all()
    turned += int(move.sum())
    # with no noise the velocity points along the heading, also after a crossing
    vx, vy = P1[gc.ROW_VU][same].astype(np.int32), P1[gc.ROW_VV][same].astype(np.int32)
    hx, hy = vec(h1[same])
    s = np.hypot(vx, vy)
    assert (vx * hx + vy * hy > 0.999 * s * np.hypot(hx, hy) - 1e5).all(), "c velocity left the heading"
    P0, h0 = P1, h1
assert turned > 0
spd = np.hypot(vx, vy)
assert abs(np.median(spd) - 40000) < 400, "c speed %f, want size / (1 - 0.9)" % np.median(spd)
print("OK c fixed heading: kept, turned at %d edge crossings, speed %.0f = 10 x size" % (turned, np.median(spd)))

# d. fresh heading: mean speed^2 = size^2 / (1 - 0.9^2); a new direction every step
w = world(noise=0.0)
w.set_brain_walk(2, 4000)
go(w, 80)
P = w.get_parts()
al = P[gc.ROW_ALIVE] == 1
v2 = (P[gc.ROW_VU][al].astype(np.int32) ** 2.0 + P[gc.ROW_VV][al].astype(np.int32) ** 2.0).mean()
assert abs(v2 / (4000 ** 2 / 0.19) - 1) < 0.08, "d speed^2 ratio %f" % (v2 / (4000 ** 2 / 0.19))
assert not w.walk_headings().any(), "d mode 2 wrote headings"
print("OK d fresh heading: speed^2 ratio %.3f" % (v2 / (4000 ** 2 / 0.19)))

# e. guards
for bad in (lambda: dataclasses.replace(make_ref_scr.world_a(), brain_walk=1),
            lambda: world().set_brain_walk(3, 1), lambda: world().set_brain_walk(1, 2 ** 24)):
    try:
        bad()
    except AssertionError:
        continue
    raise SystemExit("e a bad walk was accepted")
print("OK e guards")
print("WALK OK")
