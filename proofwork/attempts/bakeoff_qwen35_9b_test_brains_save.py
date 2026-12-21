import sys
import numpy as np
import tempfile
import os

import brain
import savegame
import globe_cpu as gc

def fail(msg):
    print("FAIL:", msg)
    sys.exit(1)

# Test 1: pack/unpack round trip
print("Test 1: pack/unpack round trip...", end=" ")
old_chunk = brain.ROWS_CHUNK
try:
    brain.ROWS_CHUNK = 1000
    H = 16
    BW = brain.layout(H)["BW"]

    # n=0
    order, data = brain.pack_rows(np.zeros((0, BW), dtype=np.uint32))
    W = brain.unpack_rows(data, 0, BW)
    if not (len(W) == 0 and list(order) == []):
        fail("n=0 pack/unpack")

    # n=1
    W = np.random.randint(0, 2**32, size=(1, BW), dtype=np.uint32)
    order, data = brain.pack_rows(W)
    U = brain.unpack_rows(data, 1, BW)
    if not (np.array_equal(U, W[order]) and list(order) == [0]):
        fail("n=1 pack/unpack")

    # n=5 random rows
    W = np.random.randint(0, 2**32, size=(5, BW), dtype=np.uint32)
    order, data = brain.pack_rows(W)
    U = brain.unpack_rows(data, 5, BW)
    if not (np.array_equal(U, W[order]) and sorted(order) == list(range(5))):
        fail("n=5 random pack/unpack")

    # n=2500 family rows
    base = np.random.randint(0, 2**32, size=(3, BW), dtype=np.uint32)
    W = np.zeros((2500, BW), dtype=np.uint32)
    for i in range(2500):
        idx = i % 3
        W[i] = base[idx].copy()
        # Change about 1% of bytes
        changes_needed = int(W[i].nbytes * 0.01 / 4)
        if changes_needed > 0:
            for _ in range(changes_needed):
                j = np.random.randint(0, BW)
                W[i][j] ^= np.random.randint(1, 2**32, dtype=np.uint32)

    order, data = brain.pack_rows(W)
    U = brain.unpack_rows(data, 2500, BW)
    if not (np.array_equal(U, W[order]) and sorted(order) == list(range(2500))):
        fail("n=2500 family pack/unpack")

    # Check data size < 25% of W.nbytes
    if len(data) * 4 >= W.nbytes * 0.25:
        fail("family rows data not compressed enough")

finally:
    brain.ROWS_CHUNK = old_chunk

print("OK")

# Test 2: Damaged data raises ValueError
print("Test 2: Damaged data...", end=" ")
try:
    brain.ROWS_CHUNK = 1000
    H = 16
    BW = brain.layout(H)["BW"]
    W = np.random.randint(0, 2**32, size=(5, BW), dtype=np.uint32)
    order, data = brain.pack_rows(W)

    # First half only
    bad_data = data[:len(data)//2]
    try:
        brain.unpack_rows(bad_data, 5, BW)
        fail("half data should raise ValueError")
    except ValueError:
        pass

    # Extra byte
    bad_data = data + bytes([1])
    try:
        brain.unpack_rows(bad_data, 5, BW)
        fail("extra byte should raise ValueError")
    except ValueError:
        pass

    # Middle byte changed
    bad_data = bytearray(data)
    mid = len(bad_data) // 2
    bad_data[mid] ^= 1
    try:
        brain.unpack_rows(bytes(bad_data), 5, BW)
        fail("changed data should raise ValueError or differ")
    except ValueError:
        pass

finally:
    brain.ROWS_CHUNK = old_chunk

print("OK")

# Test 3: GPU == CPU for get_rows / load_rows
print("Test 3: GPU == CPU...", end=" ")
try:
    brain.ROWS_CHUNK = 100
    H = 16
    capacity = 900
    per = 300

    cpu_brains = brain.CpuBrains(H, capacity, seed=5)
    gpu_brains = brain.GpuBrains(H, capacity, seed=5, per=per)

    slots = list(range(0, capacity, 3))  # every 3rd slot

    key = 12345
    cpu_brains.randomize(slots, key)
    gpu_brains.randomize(slots, key)

    get_rows_cpu = cpu_brains.get_rows(slots)
    get_rows_gpu = gpu_brains.get_rows(slots)

    if not (np.array_equal(get_rows_cpu[0], get_rows_gpu[0]) and np.array_equal(get_rows_cpu[1], get_rows_gpu[1])):
        fail("get_rows differ GPU vs CPU")

    # Check against get_state for those slots
    state_cpu = cpu_brains.get_state()
    state_gpu = gpu_brains.get_state()
    if not (np.array_equal(state_cpu[0][slots], get_rows_cpu[0]) and np.array_equal(state_cpu[1][slots], get_rows_cpu[1])):
        fail("get_rows not equal to get_state")

    HS = np.random.randint(-127, 128, size=(len(slots), H), dtype=np.int32)
    W = get_rows_cpu[0]
    HS_arr = get_rows_cpu[1]

    cpu_brains.load_rows(slots, W, HS)
    gpu_brains.load_rows(slots, W, HS)

    if not (np.array_equal(cpu_brains.get_state()[0], gpu_brains.get_state()[0]) and np.array_equal(cpu_brains.get_state()[1], gpu_brains.get_state()[1])):
        fail("load_rows result differ GPU vs CPU")

    # Check listed slots have values, others are 0
    for i in range(capacity):
        if i not in slots:
            if not (np.array_equal(cpu_brains.get_state()[0][i], np.zeros(BW, dtype=np.uint32)) and np.array_equal(cpu_brains.get_state()[1][i], np.zeros(H, dtype=np.int32))):
                fail("slot " + str(i) + " should be zero after load_rows")

finally:
    brain.ROWS_CHUNK = old_chunk

print("OK")

# Test 4: Brains-off save (format 1)
print("Test 4: Brains-off save...", end=" ")
try:
    p = gc.GlobeParams(N=16, F=4, n0=300, capacity=6000, seed=5, sun_total=6000.0, brains=0)
    w = savegame.make("cpu", p)
    for _ in range(5):
        w.step()

    with tempfile.NamedTemporaryFile(suffix=".kin", delete=False) as f:
        path = f.name

    savegame.save(w, path)
    del w
    z = np.load(path, allow_pickle=True)

    expected_keys = set(["field", "format", "history", "parts", "settings", "t"])
    actual_keys = set(z.keys())
    if not (actual_keys == expected_keys):
        fail("keys mismatch: got " + str(actual_keys) + ", expected " + str(expected_keys))

    if z["format"] != 1:
        fail("format should be 1 for brains-off")

    del z
    os.unlink(path)

finally:
    brain.ROWS_CHUNK = old_chunk

print("OK")

# Test 5: Exact continue WITH brains (cross-kind loading)
print("Test 5: Exact continue WITH brains...", end=" ")
try:
    p = gc.GlobeParams(N=16, F=4, n0=300, capacity=6000, seed=5, sun_total=6000.0, brains=1, brain_H=16)
    w_a_cpu = savegame.make("cpu", p)
    w_b_cpu = savegame.make("cpu", p)

    for _ in range(40):
        w_a_cpu.step()

    for _ in range(10):
        w_b_cpu.step()

    with tempfile.NamedTemporaryFile(suffix=".kin", delete=False) as f:
        path_b_cpu = f.name

    savegame.save(w_b_cpu, path_b_cpu)
    z = np.load(path_b_cpu, allow_pickle=True)

    if z["format"] != 2:
        fail("save format should be 2 for brains-on")

    living_b = np.flatnonzero(w_b_cpu.get_parts()[gc.ROW_ALIVE] == 1)
    if len(living_b) >= w_b_cpu.brains.capacity:
        fail("test world is full - need empty slots at step 10")

    del z
    del w_b_cpu
    os.unlink(path_b_cpu)

    # Load back as different kind
    for kind2 in ["gpu", "cpu"]:
        with tempfile.NamedTemporaryFile(suffix=".kin", delete=False) as f:
            path = f.name

        savegame.save(w_a_cpu, path)
        z = np.load(path, allow_pickle=True)
        w_loaded, history = savegame.load(path, kind2)

        print("  t mismatch: w_a_cpu.t=", w_a_cpu.t, "w_loaded.t=", w_loaded.t)
        if not (w_a_cpu.t == w_loaded.t):
            fail("time step mismatch")

        for _ in range(30):
            w_loaded.step()

        # Compare with A
        if not (w_a_cpu.t == w_loaded.t):
            fail("time step mismatch")

        parts_a = w_a_cpu.get_parts()
        parts_l = w_loaded.get_parts()
        if not np.array_equal(parts_a, parts_l):
            fail("parts array mismatch")

        field_a = w_a_cpu.get_field()
        field_l = w_loaded.get_field()
        if not np.array_equal(field_a, field_l):
            fail("field array mismatch")

        living_a = np.flatnonzero(w_a_cpu.get_parts()[gc.ROW_ALIVE] == 1)
        living_l = np.flatnonzero(w_loaded.get_parts()[gc.ROW_ALIVE] == 1)
        if not (np.array_equal(living_a, living_l)):
            fail("living slot list mismatch")

        rows_a = w_a_cpu.brains.get_rows(living_a)
        rows_l = w_loaded.brains.get_rows(living_l)
        if not (np.array_equal(rows_a[0], rows_l[0]) and np.array_equal(rows_a[1], rows_l[1])):
            fail("brain rows mismatch")

        os.unlink(path)

finally:
    brain.ROWS_CHUNK = old_chunk

print("OK")

# Test 6: Refusals
print("Test 6: Refusals...", end=" ")
try:
    p = gc.GlobeParams(N=16, F=4, n0=300, capacity=6000, seed=5, sun_total=6000.0, brains=1, brain_H=16)
    w = savegame.make("cpu", p)
    for _ in range(5):
        w.step()

    with tempfile.NamedTemporaryFile(suffix=".kin", delete=False) as f:
        path_good = f.name
    with tempfile.NamedTemporaryFile(suffix=".kin", delete=False) as f:
        path_bad1 = f.name
    with tempfile.NamedTemporaryFile(suffix=".kin", delete=False) as f:
        path_bad2 = f.name

    savegame.save(w, path_good)
    z = np.load(path_good, allow_pickle=True)

    # Bad 1: rewrite without bslots/bpack/bmem and format 1
    d = dict(z)
    if "bslots" in d:
        del d["bslots"]
    if "bpack" in d:
        del d["bpack"]
    if "bmem" in d:
        del d["bmem"]
    d["format"] = 1
    np.savez_compressed(path_bad1, **d)

    try:
        savegame.load(path_bad1, "cpu")
        fail("bad format 1 should raise ValueError")
    except ValueError:
        pass

    # Bad 2: remove one entry from bslots and bmem
    d = dict(z)
    if len(d["bslots"]) > 0:
        keys_to_remove = list(range(len(d["bslots"])))
        idx = keys_to_remove[0]
        del d["bslots"][idx]
        del d["bmem"][idx]
        np.savez_compressed(path_bad2, **d)

    try:
        savegame.load(path_bad2, "cpu")
        fail("bad missing entry should raise ValueError")
    except ValueError:
        pass

    os.unlink(path_good)
    os.unlink(path_bad1)
    os.unlink(path_bad2)

finally:
    brain.ROWS_CHUNK = old_chunk

print("OK")

print("BRAINS SAVE OK")
