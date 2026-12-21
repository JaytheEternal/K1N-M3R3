import os
import sys
import tempfile

import numpy as np

import brain
import savegame
import globe_cpu as gc

CAP = 60000
H = 16

def fail(msg):
    print("FAIL " + msg)
    sys.exit(1)

def same(a, b, label):
    a = np.asarray(a)
    b = np.asarray(b)
    if a.shape != b.shape or not np.array_equal(a, b):
        fail(label + " not identical")

def expect_value_error(label, fn):
    try:
        fn()
    except ValueError:
        return
    except Exception as e:
        fail("expected ValueError for " + label + ", got " + repr(e))
    fail("expected ValueError for " + label + ", none raised")

def mkp(brains):
    return gc.GlobeParams(N=16, F=4, n0=300, capacity=CAP, seed=5,
                          sun_total=6000.0, brains=brains, brain_H=16)

rng = np.random.default_rng(42)
BW = brain.layout(H)["BW"]
if BW < 1:
    fail("bad BW from brain.layout")

td = tempfile.TemporaryDirectory()

def tp(name):
    return os.path.join(td.name, name)

# check 1: pack/unpack round trip with ROWS_CHUNK = 1000
brain.ROWS_CHUNK = 1000

def rt(W):
    order, data = brain.pack_rows(W)
    order = np.asarray(order, dtype=np.int64)
    data = bytes(data)
    U = brain.unpack_rows(data, W.shape[0], BW)
    same(U, W[order], "unpack != W[order]")
    if sorted(order.tolist()) != list(range(W.shape[0])):
        fail("order is not a permutation")
    return order, data

rt(np.zeros((0, BW), np.uint32))
W1 = rng.integers(0, 2**32, size=(1, BW)).astype(np.uint32)
rt(W1)
W5 = rng.integers(0, 2**32, size=(5, BW)).astype(np.uint32)
order5, data5 = rt(W5)
NF = 2500
base = rng.integers(0, 2**32, size=(3, BW)).astype(np.uint32)
Wf = np.empty((NF, BW), np.uint32)
for i in range(NF):
    r = base[int(rng.integers(0, 3))].copy()
    b = r.view(np.uint8)
    k = max(1, b.size // 100)
    pos = rng.integers(0, b.size, size=k)
    dd = rng.integers(1, 9, size=k) * np.where(rng.integers(0, 2, size=k), 1, -1)
    b[pos] = ((b[pos].astype(np.int32) + dd) % 256).astype(np.uint8)
    Wf[i] = r
of, dataf = rt(Wf)
if 4 * len(dataf) >= Wf.nbytes:
    fail("family data not small: %d bytes" % len(dataf))
print("OK 1 pack/unpack round trip")

# check 2: damaged data
expect_value_error("cut-short data",
                   lambda: brain.unpack_rows(data5[:len(data5) // 2], 5, BW))
expect_value_error("too-long data",
                   lambda: brain.unpack_rows(data5 + bytes([0]), 5, BW))
mid = bytearray(data5)
mid[len(mid) // 2] = (mid[len(mid) // 2] + 1) % 256
try:
    U = brain.unpack_rows(bytes(mid), 5, BW)
    if np.array_equal(U, W5[order5]):
        fail("damaged middle byte accepted unchanged")
except ValueError:
    pass
print("OK 2 damaged data refused")

# check 3: gpu == cpu brains with several blocks and pieces
brain.ROWS_CHUNK = 100
cap = 900
cpu = brain.CpuBrains(H, cap, 7)
gpu = brain.GpuBrains(H, cap, 7, per=300)
slots_r = np.arange(0, cap, 3)
cpu.randomize(slots_r, 987654321)
gpu.randomize(slots_r, 987654321)
if not (np.any(cpu.get_state()[0] != 0) or np.any(cpu.get_state()[1] != 0)):
    fail("randomize had no effect")
idx = rng.permutation(np.arange(cap))
Wc, HSc = cpu.get_state()
Wg, Hsg = gpu.get_state()
wc, hc = cpu.get_rows(idx)
wg, hg = gpu.get_rows(idx)
same(wc, Wc[idx], "cpu get_rows W")
same(hc, HSc[idx], "cpu get_rows HS")
same(wc, wg, "gpu vs cpu get_rows W")
same(hc, hg, "gpu vs cpu get_rows HS")
ls = np.arange(0, cap, 7)
Wr = rng.integers(0, 2**32, size=(ls.size, BW)).astype(np.uint32)
Hr = rng.integers(-127, 128, size=(ls.size, H)).astype(np.int32)
cpu.load_rows(ls, Wr, Hr)
gpu.load_rows(ls, Wr, Hr)
Wc2, HSc2 = cpu.get_state()
Wg2, Hsg2 = gpu.get_state()
same(Wc2, Wg2, "get_state W after load_rows")
same(HSc2, Hsg2, "get_state HS after load_rows")
same(Wc2[ls], Wr, "loaded W rows")
same(HSc2[ls], Hr, "loaded HS rows")
mask = np.zeros(cap, bool)
mask[ls] = True
if not np.all(Wc2[~mask] == 0) or not np.all(HSc2[~mask] == 0):
    fail("unlisted slots not all zero")
print("OK 3 gpu/cpu brains agree")

# check 4: brains-off save is format 1 with the old keys only
w0 = savegame.make("gpu", mkp(0))
for _ in range(5):
    w0.step()
f0 = tp("no_brains.kin")
savegame.save(w0, f0)
z = np.load(f0)
keys = set(z.files)
fmt = int(z["format"])
z.close()
want = set(["field", "format", "history", "parts", "settings", "t"])
if keys != want:
    fail("brains-off keys: " + repr(sorted(keys)))
if fmt != 1:
    fail("brains-off format is %d" % fmt)
print("OK 4 brains-off save is format 1")

# check 5: exact continue with brains (ROWS_CHUNK back to 16384)
brain.ROWS_CHUNK = 16384
paths = {}
for kind in ("gpu", "cpu"):
    A = savegame.make(kind, mkp(1))
    B = savegame.make(kind, mkp(1))
    for _ in range(10):
        A.step()
        B.step()
    fp = tp(kind + "_brains.kin")
    savegame.save(B, fp)
    z = np.load(fp)
    fmt = int(z["format"])
    z.close()
    if fmt != 2:
        fail(kind + " save format is %d, want 2" % fmt)
    liv = np.flatnonzero(np.asarray(B.get_parts())[gc.ROW_ALIVE] == 1)
    if liv.size >= CAP:
        fail("test world is full")
    paths[kind] = fp
    for _ in range(30):
        A.step()
    livA = np.flatnonzero(np.asarray(A.get_parts())[gc.ROW_ALIVE] == 1)
    for kind2 in ("gpu", "cpu"):
        w2, hist = savegame.load(fp, kind2)
        for _ in range(30):
            w2.step()
        if int(w2.t) != int(A.t):
            fail(kind + " as " + kind2 + ": t mismatch")
        same(w2.get_parts(), A.get_parts(), kind + "/" + kind2 + " parts")
        same(w2.get_field(), A.get_field(), kind + "/" + kind2 + " field")
        liv2 = np.flatnonzero(np.asarray(w2.get_parts())[gc.ROW_ALIVE] == 1)
        same(liv2, livA, kind + "/" + kind2 + " living list")
        WA, HA = A.brains.get_rows(livA)
        W2, H2 = w2.brains.get_rows(liv2)
        same(W2, WA, kind + "/" + kind2 + " brain W")
        same(H2, HA, kind + "/" + kind2 + " brain HS")
print("OK 5 exact continue with brains")

# check 6: bad saves are refused
z = np.load(paths["gpu"])
d = {k: z[k] for k in z.files}
z.close()
d1 = dict(d)
for k in ("bslots", "bpack", "bmem"):
    del d1[k]
d1["format"] = np.array(1, dtype=d["format"].dtype)
fa = tp("bad_format1.kin")
np.savez_compressed(fa, **d1)
expect_value_error("format-1 rewrite of a brains save",
                   lambda: savegame.load(fa, "gpu"))
d2 = dict(d)
d2["bslots"] = d["bslots"][1:]
d2["bmem"] = d["bmem"][1:]
fb = tp("bad_short.kin")
np.savez_compressed(fb, **d2)
expect_value_error("bslots/bmem with one entry removed",
                   lambda: savegame.load(fb, "gpu"))
print("OK 6 bad saves refused")

td.cleanup()
print("BRAINS SAVE OK")
