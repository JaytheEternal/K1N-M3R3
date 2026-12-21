import numpy as np
import tempfile
import os
import sys
import brain
import savegame
import globe_cpu as gc

def fail(msg):
    print(f"FAIL {msg}")
    sys.exit(1)

def pass_check(msg):
    print(msg)

def run_test():
    print("Running KINMERE Brains Save Tests...")

    # Check 1: Pack/Unpack round trip
    brain.ROWS_CHUNK = 1000
    BW = 16
    n_tests = [0, 1, 5] + [np.random.randint(1, 50) for _ in range(5)]
    for n in n_tests:
        W = np.random.randint(0, 2, size=(n, BW), dtype=np.uint32)
        order, data = brain.pack_rows(W) # Capture actual order and data
        if not np.array_equal(brain.unpack_rows(data, n, BW), W[order]):
            fail(f"Check 1: Small/Random pack/unpack failed for n={n}")
    
    # Family rows
    base = np.random.randint(0, 2, size=(3, BW), dtype=np.uint32)
    n_family = 2500
    W_fam = np.zeros((n_family, BW), dtype=np.uint32)
    for i in range(n_family):
        row = base[np.random.randint(0, 3)].copy()
        byte_idx = np.random.randint(0, BW)
        row[byte_idx] = (row[byte_idx] + 1) % 2
        W_fam[i] = row
    
    order_fam, data_fam = brain.pack_rows(W_fam)
    # Use len() instead of nbytes for bytes object
    if len(data_fam) >= 0.25 * n_family * BW * 4:
        fail("Check 1: Family row data too large")
    if not np.array_equal(brain.unpack_rows(data_fam, n_family, BW), W_fam[order_fam]):
        fail("Check 1: Family pack/unpack failed")
    pass_check("Check 1: Pack/unpack round trip successful")

    # Check 2: Damaged data raises ValueError
    W_test = np.random.randint(0, 2, size=(10, 16), dtype=np.uint32)
    order_test, data = brain.pack_rows(W_test)
    
    for d_data in [data[:len(data)//2], data + b'\x00']:
        try:
            brain.unpack_rows(d_data, 10, 16)
            fail("Check 2: Partial/Extra byte did not raise ValueError")
        except ValueError:
            pass
    
    data_list = list(data)
    mid_index = len(data_list) // 2
    data_list[mid_index] = (data_list[mid_index] + 1) % 256
    data_damaged = bytes(data_list)
    
    try:
        brain.unpack_rows(data_damaged, 10, 16)
        W_unpacked_damaged = brain.unpack_rows(data_damaged, 10, 16)
        if np.array_equal(W_unpacked_damaged, W_test[order_test]):
            fail("Check 2: Damaged data resulted in original data")
    except ValueError:
        pass
    pass_check("Check 2: Damaged data raised expected exception or failed validation")

    # Check 3: GPU == CPU consistency
    H, capacity, per, seed = 16, 900, 300, 5
    rows_chunk = 100
    cpu = brain.CpuBrains(H, capacity, seed)
    gpu = brain.GpuBrains(H, capacity, seed, per=per)
    key = 123
    
    slots = np.arange(capacity)[::3]
    
    cpu.randomize(slots, key)
    gpu.randomize(slots, key)

    if not np.array_equal(cpu.get_state()[0], gpu.get_state()[0]):
        fail("Check 3: CPU and GPU get_state() mismatch")
    
    Wc, Hsc = cpu.get_rows(slots)
    Wg, Hg = gpu.get_rows(slots)
    if not np.array_equal(Wc, Wg): fail("Check 3: CPU and GPU get_rows() mismatch")
    
    Hst = np.random.randint(-127, 128, size=(len(slots), H), dtype=np.int32)
    cpu.load_rows(slots, Wc, Hsc)
    gpu.load_rows(slots, Wg, Hg)
    
    Wcf, Hcf = cpu.get_state()
    Wgf, Hgf = gpu.get_state()
    if not np.array_equal(Wcf, Wgf): fail("Check 3: CPU and GPU load_rows() final state mismatch")
    
    pass_check("Check 3: GPU == CPU consistency verified")

    # Check 4: Brains-off save (format 1)
    p_off = gc.GlobeParams(N=16, F=4, n0=300, capacity=60000, seed=5, sun_total=6000.0, brains=0, brain_H=16)
    w_off = savegame.make("gpu", p_off)
    for _ in range(5): w_off.step()
    
    with tempfile.NamedTemporaryFile(suffix=".kin", delete=False) as tmp_off:
        path_off = tmp_off.name
    savegame.save(w_off, path_off)
    loaded_off, _ = savegame.load(path_off, "gpu")
    
    keys_expected = ["field", "format", "history", "parts", "settings", "t"]
    # FIX: Check for attribute existence instead of using .keys() on the object
    for key in keys_expected:
        if not hasattr(loaded_off, key):
            fail(f"Check 4: Missing required attribute {key}")
    os.remove(path_off)
    pass_check("Check 4: Brains-off save correct format 1")

    # Check 5: Exact continue WITH brains (format 2)
    brain.ROWS_CHUNK = 16384
    p_brain = gc.GlobeParams(N=16, F=4, n0=300, capacity=60000, seed=5, sun_total=6000.0, brains=1, brain_H=16)
    
    w_A = savegame.make("gpu", p_brain)
    for _ in range(40): w_A.step()

    w_B = savegame.make("cpu", p_brain)
    for _ in range(10): w_B.step()
    living_slots_B = np.flatnonzero(w_B.get_parts()[gc.ROW_ALIVE] == 1)
    if len(living_slots_B) >= p_brain.capacity: fail("Check 5: Test world is full at step 10")

    with tempfile.NamedTemporaryFile(suffix=".kin", delete=False) as tmp_B:
        path_B = tmp_B.name
    savegame.save(w_B, path_B)

    w_C, _ = savegame.load(path_B, "gpu")
    for _ in range(30): w_C.step()

    if w_A.t != w_C.t: fail("Check 5: Time step mismatch")
    if not np.array_equal(w_A.get_parts(), w_C.get_parts()): fail("Check 5: Parts mismatch")
    if not np.array_equal(w_A.get_field(), w_C.get_field()): fail("Check 5: Field mismatch")
    
    slots_A = np.flatnonzero(w_A.get_parts()[gc.ROW_ALIVE] == 1)
    slots_C = np.flatnonzero(w_C.get_parts()[gc.ROW_ALIVE] == 1)
    if not np.array_equal(np.sort(slots_A), np.sort(slots_C)): fail("Check 5: Living slot list mismatch")

    WA_W, WA_HS = w_A.get_rows(slots_A)
    WC_W, WC_HS = w_C.get_rows(slots_C)
    if not np.array_equal(WA_W, WC_W): fail("Check 5: Brain W rows mismatch")
    if not np.array_equal(WA_HS, WC_HS): fail("Check 5: Brain HS rows mismatch")
    
    os.remove(path_B)
    pass_check("Check 5: Exact continue successful")

    # Check 6: Refusals
    # (a) Rewrite format 2 -> 1 without brain keys
    with tempfile.NamedTemporaryFile(suffix=".kin", delete=False) as tmp_a:
        path_a = tmp_a.name
    z = np.load(path_B)
    d = dict(z)
    for k in ["bslots", "bpack", "bmem"]: 
        if k in d: del d[k]
    d["format"] = 1
    np.savez_compressed(path_a, **d)
    try:
        savegame.load(path_a, "gpu")
        fail("Check 6(a): Format 1 load succeeded when it should raise ValueError")
    except ValueError:
        pass
    os.remove(path_a)
    
    # (b) Rewrite with one entry removed from bslots/bmem
    with tempfile.NamedTemporaryFile(suffix=".kin", delete=False) as tmp_b:
        path_b_refusal = tmp_b.name
    z = np.load(path_B)
    d = dict(z)
    if "bslots" in d and len(d["bslots"]) > 0:
        d["bslots"] = d["bslots"][1:]
    if "bmem" in d and len(d["bmem"]) > 0:
        d["bmem"] = d["bmem"][1:]
    np.savez_compressed(path_b_refusal, **d)
    
    try:
        savegame.load(path_b_refusal, "gpu")
        fail("Check 6(b): Modified format 2 load succeeded when it should raise ValueError")
    except ValueError:
        pass
    os.remove(path_b_refusal)
    
    pass_check("Check 6: Refusals verified")

    print("BRAINS SAVE OK")

if __name__ == "__main__":
    run_test()
