import brain
import savegame
import globe_cpu as gc
import numpy as np
import os
import tempfile
import sys

def fail(msg):
    print(msg)
    sys.exit(1)

# Check 1: pack/unpack round trip
brain.ROWS_CHUNK = 1000
BW = brain.layout(16)["BW"]
for n in [0, 1, 5]:
    W = np.random.randint(0, 2**31, (n, BW), dtype=np.uint32)
    order, data = brain.pack_rows(W)
    res = brain.unpack_rows(data, n, BW)
    if not np.array_equal(res, W[order]):
        fail("Check 1: unpack_rows mismatch for n=" + str(n))
    if not sorted(order) == list(range(n)):
        fail("Check 1: order mismatch for n=" + str(n))

W_base = np.random.randint(0, 2**31, (3, BW), dtype=np.uint32)
W_fam = np.empty((2500, BW), dtype=np.uint32)
for i in range(2500):
    base_idx = i % 3
    W_fam[i] = W_base[base_idx].copy()
    num_bytes = BW * 4
    num_to_change = max(1, int(num_bytes * 0.01))
    for _ in range(num_to_change):
        byte_idx = np.random.randint(0, num_bytes)
        W_fam[i, byte_idx // 4] ^= (1 << (byte_idx % 4))

order_fam, data_fam = brain.pack_rows(W_fam)
if len(data_fam) >= 0.25 * W_fam.nbytes:
    fail("Check 1: data not compressed enough")
res_fam = brain.unpack_rows(data_fam, 2500, BW)
if not np.array_equal(res_fam, W_fam[order_fam]):
    fail("Check 1: family row unpack mismatch")
print("OK: pack/unpack round trip")

# Check 2: Damaged data
W_err = np.random.randint(0, 2**31, (5, BW), dtype=np.uint32)
order_err, data_err = brain.pack_rows(W_err)
try:
    brain.unpack_rows(data_err[:len(data_err)//2], 5, BW)
    fail("Check 2: half data should raise ValueError")
except ValueError: pass
try:
    brain.unpack_rows(data_err + b'\x00', 5, BW)
    fail("Check 2: extra byte should raise ValueError")
except ValueError: pass
print("OK: damaged data")

# Check 3: GPU == CPU
H = 16
cap = 900
per = 300
brain.ROWS_CHUNK = 100
seed = 42
slots_to_rand = [i for i in range(0, cap, 3)]
key = 12345
gb = brain.GpuBrains(H, cap, seed, per=per)
cb = brain.CpuBrains(H, cap, seed)
gb.randomize(slots_to_rand, key)
cb.randomize(slots_to_rand, key)
shuffled_slots = np.random.permutation(slots_to_rand).tolist()
w_gb, hs_gb = gb.get_state()
w_cb, hs_cb = cb.get_state()
r_gb = gb.get_rows(shuffled_slots)
r_cb = cb.get_rows(shuffled_slots)
if not np.array_equal(r_gb[0], w_gb[shuffled_slots]):
    fail("Check 3: GPU get_rows mismatch")
if not np.array_equal(r_cb[0], w_cb[shuffled_slots]):
    fail("Check 3: CPU get_rows mismatch")
if not np.array_equal(r_gb[0], r_cb[0]):
    fail("Check 3: GPU != CPU")
test_w = np.random.randint(0, 2**31, (len(shuffled_slots), BW), dtype=np.uint32)
test_hs = np.random.randint(-127, 128, (len(shuffled_slots), H), dtype=np.int32)
gb.load_rows(shuffled_slots, test_w, test_hs)
cb.load_rows(shuffled_slots, test_w, test_hs)
w_gb_p, hs_gb_p = gb.get_state()
w_cb_p, hs_cb_p = cb.get_state()
if not np.array_equal(w_gb_p, w_cb_p):
    fail("Check 3: load_rows state mismatch")
mask = np.isin(np.arange(cap), shuffled_slots)
if not np.all(w_gb_p[~mask] == 0) or not np.all(hs_gb_p[~mask] == 0):
    fail("Check 3: non-listed slots not zero")
if not np.array_equal(w_gb_p[shuffled_slots], test_w) or \
   not np.array_equal(hs_gb_p[shuffled_slots], test_hs):
    fail("Check 3: listed slots mismatch")
print("OK: GPU == CPU")

# Check 4: Brains-off
p_off = gc.GlobeParams(N=16, F=4, n0=300, capacity=60000, seed=5, sun_total=6000.0, brains=0, brain_H=16)
w_off = savegame.make("gpu", p_off)
for _ in range(5): w_off.step()
path_off = tempfile.mktemp(suffix=".kin")
savegame.save(w_off, path_off)
data_off = np.load(path_off, allow_pickle=True)
if set(data_off.files) != set(["field", "format", "history", "parts", "settings", "t"]):
    fail("Check 4: keys mismatch")
print("OK: Brains-off")

# Check 5: Exact continue
brain.ROWS_CHUNK = 16384
for kind in ["gpu", "cpu"]:
    p_on = gc.GlobeParams(N=16, F=4, n0=300, capacity=60000, seed=5, sun_total=6000.0, brains=1, brain_H=16)
    w_a = savegame.make(kind, p_on)
    for _ in range(40): w_a.step()
    w_b = savegame.make(kind, p_on)
    for _ in range(10): w_b.step()
    living_b = np.flatnonzero(w_b.get_parts()[gc.ROW_ALIVE] == 1)
    if len(living_b) >= p_on.capacity:
        fail("test world is full")
    path_b = tempfile.mktemp(suffix=".kin")
    savegame.save(w_b, path_b)
    for kind2 in ["gpu", "cpu"]:
        w_b_loaded = savegame.load(path_b, kind2)[0]
        for _ in range(30): w_b_loaded.step()
        if w_b_loaded.t != 40: fail("Check 5: step mismatch")
        if not np.array_equal(w_b_loaded.get_parts(), w_a.get_parts()): fail("Check 5: parts mismatch")
        if not np.array_equal(w_b_loaded.get_field(), w_a.get_field()): fail("Check 5: field mismatch")
        living_a = np.flatnonzero(w_a.get_parts()[gc.ROW_ALIVE] == 1)
        living_b_l = np.flatnonzero(w_b_loaded.get_parts()[gc.ROW_ALIVE] == 1)
        if not np.array_equal(living_a, living_b_l): fail("Check 5: living mismatch")
        if not np.array_equal(w_a.brains.get_rows(living_a)[0], w_b_loaded.brains.get_rows(living_b_l)[0]):
            fail("Check 5: brain W mismatch")
        if not np.array_equal(w_a.brains.get_rows(living_a)[1], w_b_loaded.brains.get_rows(living_b_l)[1]):
            fail("Check 5: brain HS mismatch")
print("OK: Exact continue")

# Check 6: Refusals
p_ref = gc.GlobeParams(N=16, F=4, n0=300, capacity=60000, seed=5, sun_total=6000.0, brains=1, brain_H=16)
w_ref = savegame.make("gpu", p_ref)
w_ref.step()
path_ref = tempfile.mktemp(suffix=".kin")
savegame.save(w_ref, path_ref)
z = np.load(path_ref, allow_pickle=True)
d = dict(z.items())
for k in ["bslots", "bpack", "bmem"]:
    if k in d: del d[k]
d["format"] = 1
path_bad1 = tempfile.mktemp(suffix=".kin")
np.savez_compressed(path_bad1, **d)
try:
    savegame.load(path_bad1, "gpu")
    fail("Check 6a: should have failed")
except ValueError: pass
z = np.load(path_ref, allow_pickle=True)
d = dict(z.items())
if "bslots" in d and "bmem" in d:
    d["bslots"] = d["bslots"][:-1]
    d["bmem"] = d["bmem"][:-1]
path_bad2 = tempfile.mktemp(suffix=".kin")
np.savez_compressed(path_bad2, **d)
try:
    savegame.load(path_bad2, "gpu")
    fail("Check 6b: should have failed")
except ValueError: pass
print("OK: Refusals")
print("BRAINS SAVE OK")
