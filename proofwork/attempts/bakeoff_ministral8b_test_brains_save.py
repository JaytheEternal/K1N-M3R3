#!/usr/bin/env python3
import tempfile
import numpy as np
import brain
import savegame
import globe_cpu as gc

def test_pack_unpack_roundtrip():
    brain.ROWS_CHUNK = 1000
    H = 16
    BW = brain.layout(H)["BW"]
    
    # Test cases: n=0, n=1, n=5, n=2500 family rows
    test_cases = [0, 1, 5, 2500]
    
    for n in test_cases:
        if n == 2500:
            # Generate 3 random base rows
            base_rows = np.random.randint(0, 2**32, (3, BW), dtype=np.uint32)
            # Create 2500 family rows (copies with ~1% byte changes)
            family_rows = np.zeros((n, BW), dtype=np.uint32)
            for i in range(n):
                base_idx = i % 3
                family_rows[i] = base_rows[base_idx].copy()
                # Change ~1% of bytes
                change_bytes = np.random.choice(BW * 4, size=int(0.01 * BW * 4), replace=False)
                for byte_pos in change_bytes:
                    byte_idx = byte_pos // 4
                    bit_pos = byte_pos % 4
                    mask = 0xF << (4 * bit_pos)
                    family_rows[i, byte_idx] ^= (np.random.randint(1, 16) << (4 * bit_pos))
        else:
            family_rows = np.random.randint(0, 2**32, (n, BW), dtype=np.uint32)
        
        order, data = brain.pack_rows(family_rows)
        unpacked_rows = brain.unpack_rows(data, n, BW)
        
        if not np.array_equal(family_rows[order], unpacked_rows):
            print(f"FAIL: pack/unpack roundtrip failed for n={n}")
            return False
        
        if not np.array_equal(sorted(order), list(range(n))):
            print(f"FAIL: order permutation incorrect for n={n}")
            return False
        
        if n == 2500:
            expected_size = n * BW * 4  # bytes for n rows
            if len(data) >= expected_size * 0.25:
                print(f"FAIL: data size too large for n={n} (compression failed)")
                return False
    
    print("OK: pack/unpack roundtrip")
    return True

def test_damaged_data():
    brain.ROWS_CHUNK = 1000
    H = 16
    BW = brain.layout(H)["BW"]
    n = 5
    W = np.random.randint(0, 2**32, (n, BW), dtype=np.uint32)
    order, data = brain.pack_rows(W)
    
    # Test cases for damaged data
    damaged_cases = [
        ("first half", data[:len(data)//2]),
        ("extra byte", data + np.uint8(0).tobytes()),
        ("middle byte", data[:len(data)//2] + np.uint8(0xFF).tobytes() + data[len(data)//2:]),
    ]
    
    for desc, damaged_data in damaged_cases:
        try:
            brain.unpack_rows(damaged_data, n, BW)
            print(f"FAIL: {desc} data should raise ValueError")
            return False
        except ValueError:
            pass
    
    print("OK: damaged data raises ValueError")
    return True

def test_gpu_cpu_equivalence():
    H = 16
    capacity = 900
    seed = 42
    per = 300
    brain.ROWS_CHUNK = 100
    
    cpu_brains = brain.CpuBrains(H, capacity, seed)
    gpu_brains = brain.GpuBrains(H, capacity, seed, per=per)
    
    # Randomize the same slots on both
    slots = list(range(0, capacity, 3))  # Every 3rd slot
    key = np.random.randint(0, 2**32, dtype=np.uint32)
    cpu_brains.randomize(slots, key)
    gpu_brains.randomize(slots, key)
    
    # Get rows from shuffled slot list
    shuffled_slots = np.random.permutation(slots)
    cpu_rows = cpu_brains.get_rows(shuffled_slots)
    gpu_rows = gpu_brains.get_rows(shuffled_slots)
    
    if not np.array_equal(cpu_rows[0], gpu_rows[0]) or not np.array_equal(cpu_rows[1], gpu_rows[1]):
        print("FAIL: GPU and CPU get_rows results differ")
        return False
    
    # Load rows on both
    W, HS = cpu_brains.get_state()
    cpu_brains.load_rows(shuffled_slots, W[shuffled_slots], HS[shuffled_slots])
    gpu_brains.load_rows(shuffled_slots, W[shuffled_slots], HS[shuffled_slots])
    
    cpu_state = cpu_brains.get_state()
    gpu_state = gpu_brains.get_state()
    
    if not np.array_equal(cpu_state[0], gpu_state[0]) or not np.array_equal(cpu_state[1], gpu_state[1]):
        print("FAIL: GPU and CPU state after load_rows differ")
        return False
    
    # Check that listed slots hold the given rows and others are 0
    for brains in [cpu_brains, gpu_brains]:
        W, HS = brains.get_state()
        for i, slot in enumerate(shuffled_slots):
            if not np.array_equal(W[slot], cpu_rows[0][i]) or not np.array_equal(HS[slot], cpu_rows[1][i]):
                print("FAIL: listed slots do not hold the given rows")
                return False
        for slot in range(capacity):
            if slot not in shuffled_slots:
                if np.any(W[slot]) or np.any(HS[slot]):
                    print("FAIL: other slots are not all 0")
                    return False
    
    print("OK: GPU == CPU for get_rows / load_rows")
    return True

def test_brains_off_save():
    p = gc.GlobeParams(N=16, F=4, n0=300, capacity=60000, seed=5, sun_total=6000.0, brains=0)
    w = savegame.make("cpu", p)
    
    # Run 5 steps
    for _ in range(5):
        w.step()
    
    # Save the world
    with tempfile.NamedTemporaryFile(suffix='.kin', delete=False) as f:
        savegame.save(w, f.name)
        
        # Load the world
        loaded_w, _ = savegame.load(f.name, "cpu")
        
        # Check the format and keys in the saved file
        z = np.load(f.name)
        if "format" not in z or z["format"] != 1:
            print(f"FAIL: brains-off save format incorrect. Got format {z.get('format', 'missing')}")
            return False

        expected_keys = ["field", "format", "history", "parts", "settings", "t"]
        actual_keys = list(z.files)

        if sorted(actual_keys) != expected_keys:
            print(f"FAIL: brains-off save keys mismatch. Got {actual_keys}, expected {expected_keys}")
            return False
    
    print("OK: brains-off save")
    return True

def test_exact_continue_with_brains():
    p = gc.GlobeParams(N=16, F=4, n0=300, capacity=60000, seed=5, sun_total=6000.0, brains=1, brain_H=16)
    
    # Run world A for 40 steps
    wA = savegame.make("cpu", p)
    for _ in range(40):
        wA.step()
    
    # Run world B for 10 steps and save
    wB = savegame.make("cpu", p)
    for _ in range(10):
        wB.step()
    
    if np.sum(wB.get_parts()[gc.ROW_ALIVE]) >= p.capacity:
        print("FAIL: test world is full")
        return False
    
    with tempfile.NamedTemporaryFile(suffix='.kin', delete=False) as f:
        savegame.save(wB, f.name)
        
        # Load the file as kind2
        for kind2 in ["gpu", "cpu"]:
            loaded_w, _ = savegame.load(f.name, kind2)
            
            # Run 30 steps
            for _ in range(30):
                loaded_w.step()
            
            # Compare with world A
            if loaded_w.t != wA.t:
                print(f"FAIL: t mismatch for kind2={kind2}")
                return False
            
            if not np.array_equal(loaded_w.get_parts(), wA.get_parts()):
                print(f"FAIL: get_parts mismatch for kind2={kind2}")
                return False
            
            if not np.array_equal(loaded_w.get_field(), wA.get_field()):
                print(f"FAIL: get_field mismatch for kind2={kind2}")
                return False
            
            living_slots_A = np.flatnonzero(wA.get_parts()[gc.ROW_ALIVE] == 1)
            living_slots_B = np.flatnonzero(loaded_w.get_parts()[gc.ROW_ALIVE] == 1)
            
            if not np.array_equal(living_slots_A, living_slots_B):
                print(f"FAIL: living slot list mismatch for kind2={kind2}")
                return False
            
            W_A, HS_A = wA.brains.get_state()
            W_B, HS_B = loaded_w.brains.get_state()
            
            if not np.array_equal(W_A[living_slots_A], W_B[living_slots_B]):
                print(f"FAIL: brain weights mismatch for kind2={kind2}")
                return False
            
            if not np.array_equal(HS_A[living_slots_A], HS_B[living_slots_B]):
                print(f"FAIL: brain memory mismatch for kind2={kind2}")
                return False
    
    print("OK: exact continue with brains")
    return True

def test_refusals():
    p = gc.GlobeParams(N=16, F=4, n0=300, capacity=60000, seed=5, sun_total=6000.0, brains=1, brain_H=16)
    w = savegame.make("cpu", p)
    
    # Run world for 10 steps
    for _ in range(10):
        w.step()
    
    with tempfile.NamedTemporaryFile(suffix='.kin', delete=False) as f:
        savegame.save(w, f.name)
        
        # Load the file to get its data
        z = np.load(f.name)
        d = {key: z[key] for key in z.files}
        
        # Test (a): Rewrite without bslots/bpack/bmem and with format 1
        d.pop("bslots", None)
        d.pop("bpack", None)
        d.pop("bmem", None)
        d["format"] = 1
        
        new_path = f.name + "_a.kin"
        np.savez_compressed(new_path, **d)
        
        try:
            savegame.load(new_path, "cpu")
            print("FAIL: load should raise ValueError for format 1 without brain keys")
            return False
        except ValueError:
            pass
        
        # Test (b): Rewrite with one entry removed from bslots and bmem
        if "bslots" in d and "bmem" in d:
            d["bslots"] = d["bslots"][1:]
            d["bmem"] = d["bmem"][1:]
            new_path_b = f.name + "_b.kin"
            np.savez_compressed(new_path_b, **d)
            
            try:
                savegame.load(new_path_b, "cpu")
                print("FAIL: load should raise ValueError for mismatched bslots/bmem")
                return False
            except ValueError:
                pass
    
    print("OK: refusals")
    return True

def main():
    checks = [
        test_pack_unpack_roundtrip,
        test_damaged_data,
        test_gpu_cpu_equivalence,
        test_brains_off_save,
        test_exact_continue_with_brains,
        test_refusals,
    ]
    
    for check in checks:
        if not check():
            exit(1)
    
    print("BRAINS SAVE OK")

if __name__ == "__main__":
    main()