import sys
import time
import numpy as np
from brain import CpuBrains, GpuBrains, layout


def ok(n, name):
    print("OK: check%d %s" % (n, name))


def fail(n, reason):
    print("FAIL: check%d %s" % (n, reason))
    sys.exit(1)


def eq(a, b):
    return np.array_equal(np.asarray(a), np.asarray(b))


def snap(a):
    return np.array(np.asarray(a), copy=True)


rng = np.random.default_rng(20261210)

H = 16
CAP = 600
PER = 250
BW = layout(H)["BW"]


def rand_state(cap, h, bw, key):
    r = np.random.default_rng(key)
    W = r.integers(0, 2 ** 32, size=(cap, bw), dtype=np.uint32)
    HS = r.integers(-127, 128, size=(cap, h), dtype=np.int32)
    return W, HS


W0, HS0 = rand_state(CAP, H, BW, 1)
cpu = CpuBrains(H, CAP, seed=11)
gpu = GpuBrains(H, CAP, seed=11, per=PER)
cpu.set_state(W0, HS0)
gpu.set_state(W0, HS0)

# ---- check 1: get_rows_fast == get_rows, both engines
want = [0, 249, 250, 499, 500, 599]
have = set(want)
pool = [int(s) for s in rng.permutation(CAP) if int(s) not in have]
slots = want + pool[: 60 - len(want)]
rng.shuffle(slots)
slots = np.asarray(slots, dtype=np.int64)
for name, x in (("gpu", gpu), ("cpu", cpu)):
    Wf, Hf = x.get_rows_fast(slots)
    Ws, Hs = x.get_rows(slots)
    Wf = np.asarray(Wf)
    Hf = np.asarray(Hf)
    if Wf.shape != (60, BW) or Hf.shape != (60, H):
        fail(1, name + " fast shape " + str(Wf.shape) + "/" + str(Hf.shape))
    if Wf.dtype != np.dtype(np.uint32) or Hf.dtype != np.dtype(np.int32):
        fail(1, name + " fast dtype " + str(Wf.dtype) + "/" + str(Hf.dtype))
    if not eq(Wf, Ws) or not eq(Hf, Hs):
        fail(1, name + " fast != slow")
ok(1, "get_rows_fast equals get_rows")

# ---- check 2: listed_children after copy_mutate
kids = rng.choice(CAP, size=25, replace=False).astype(np.int64)
kidset = set(int(k) for k in kids)
others = np.asarray([s for s in range(CAP) if s not in kidset], dtype=np.int64)
pars = rng.choice(others, size=25, replace=False).astype(np.int64)
KEY = 987654321
gpu.copy_mutate(kids, pars, KEY, 1000, H)
lc = np.asarray(gpu.listed_children(len(kids)))
if lc.dtype != np.dtype(np.int64) or lc.shape != (len(kids),):
    fail(2, "listed_children dtype/shape " + str(lc.dtype) + "/" + str(lc.shape))
if not eq(lc, kids):
    fail(2, "listed_children != kids")
if len(np.asarray(gpu.listed_children(0))) != 0:
    fail(2, "listed_children(0) not empty")
ok(2, "listed_children")

# ---- check 3: undo via put_rows
W3, HS3 = rand_state(CAP, H, BW, 2)
for name, x in (("cpu", cpu), ("gpu", gpu)):
    x.set_state(W3, HS3)
    bW, bH = snap(x.get_state()[0]), snap(x.get_state()[1])
    oW, oH = x.get_rows_fast(kids)
    oW, oH = snap(oW), snap(oH)
    x.copy_mutate(kids, pars, KEY, 1000, H)
    x.put_rows(kids, oW, oH)
    nW, nH = x.get_state()
    if not eq(nW, bW) or not eq(nH, bH):
        fail(3, name + " undo mismatch")
ok(3, "undo via put_rows")

# ---- check 4: put_rows writes only the given slots
W4, HS4 = rand_state(CAP, H, BW, 3)
cpu.set_state(W4, HS4)
gpu.set_state(W4, HS4)
bW, bH = snap(gpu.get_state()[0]), snap(gpu.get_state()[1])
slots40 = rng.choice(CAP, size=40, replace=False).astype(np.int64)
r4 = np.random.default_rng(4)
Wn4 = r4.integers(0, 2 ** 32, size=(40, BW), dtype=np.uint32)
Hn4 = r4.integers(-127, 128, size=(40, H), dtype=np.int32)
gpu.put_rows(slots40, Wn4, Hn4)
cpu.put_rows(slots40, Wn4, Hn4)
for name, x in (("gpu", gpu), ("cpu", cpu)):
    Wr, Hr = x.get_rows(slots40)
    if not eq(Wr, Wn4) or not eq(Hr, Hn4):
        fail(4, name + " readback mismatch")
mask = np.ones(CAP, dtype=bool)
mask[slots40] = False
gW, gH = snap(gpu.get_state()[0]), snap(gpu.get_state()[1])
cW, cH = snap(cpu.get_state()[0]), snap(cpu.get_state()[1])
if not eq(gW[mask], bW[mask]) or not eq(gH[mask], bH[mask]):
    fail(4, "gpu other slots changed")
if not eq(cW[mask], bW[mask]) or not eq(cH[mask], bH[mask]):
    fail(4, "cpu other slots changed")
if not eq(gW, cW) or not eq(gH, cH):
    fail(4, "gpu table != cpu table")
ok(4, "put_rows isolated")

# ---- check 5: empty slots
empty = np.asarray([], dtype=np.int64)
eW = np.zeros((0, BW), dtype=np.uint32)
eH = np.zeros((0, H), dtype=np.int32)
for name, x in (("gpu", gpu), ("cpu", cpu)):
    Wf, Hf = x.get_rows_fast(empty)
    if np.asarray(Wf).shape != (0, BW) or np.asarray(Hf).shape != (0, H):
        fail(5, name + " empty shape " + str(np.asarray(Wf).shape))
bW, bH = snap(gpu.get_state()[0]), snap(gpu.get_state()[1])
gpu.put_rows(empty, eW, eH)
cpu.put_rows(empty, eW, eH)
gW, gH = snap(gpu.get_state()[0]), snap(gpu.get_state()[1])
cW, cH = snap(cpu.get_state()[0]), snap(cpu.get_state()[1])
if not eq(gW, bW) or not eq(gH, bH) or not eq(cW, bW) or not eq(cH, bH):
    fail(5, "empty put_rows changed state")
ok(5, "empty")

# ---- check 6: speed, H=64 cap=60000 default per
H6, CAP6 = 64, 60000
gpu6 = GpuBrains(H6, CAP6, seed=11)
s6 = rng.choice(CAP6, size=240, replace=False).astype(np.int64)
gpu6.get_rows(s6)
gpu6.get_rows_fast(s6)


def sync():
    try:
        import torch
        if torch.cuda.is_available():
            torch.cuda.synchronize()
    except Exception:
        pass
    try:
        import cupy
        cupy.cuda.Stream().synchronize()
    except Exception:
        pass


def best(fn, runs=5):
    t = 1e9
    for _ in range(runs):
        sync()
        t0 = time.perf_counter()
        fn()
        sync()
        t = min(t, time.perf_counter() - t0)
    return t


t_slow = best(lambda: gpu6.get_rows(s6))
t_fast = best(lambda: gpu6.get_rows_fast(s6))
print("  get_rows %.3e s, get_rows_fast %.3e s" % (t_slow, t_fast))
speedup = t_slow / t_fast if t_fast > 0 else float("inf")
if speedup < 5.0:
    fail(6, "speedup %.2fx < 5x" % speedup)
ok(6, "speed at least 5x")
print("BRAIN ROWS OK")
