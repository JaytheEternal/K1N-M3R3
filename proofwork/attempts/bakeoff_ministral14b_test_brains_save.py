import tempfile
import numpy as np
import brain
import savegame
import globe_cpu as gc

def check1_pack_unpack():
    brain.ROWS_CHUNK = 1000
    BW = brain.layout(16)["BW"]
    
    # Test cases: n = 0, 1, 5
    test_cases = [0, 1, 5]
    for n in test_cases:
        W = np.random.randint(0, 2**32, (n, BW), dtype=np.uint32)
        order, data = brain.pack_rows(W)
        unpacked_W = brain.unpack_rows(data, n, BW)
        assert isinstance(unpacked_W, np.ndarray), f"unpack_rows returned {unpacked_W}, expected a NumPy array"
        assert np.array_equal(unpacked_W, W[order])
        assert np.array_equal(np.sort(order), np.arange(n))
    
    # Test family case: 2500 rows
    base_rows = np.random.randint(0, 2**32, (3, BW), dtype=np.uint32)
    W = np.zeros((2500, BW), dtype=np.uint32)
    for i in range(2500):
        W[i] = base_rows[i % 3].copy()
        byte_idx = np.random.randint(0, BW * 4, size=int(0.01 * BW * 4))
        for idx in byte_idx:
            byte_pos = idx % 4
            word_pos = idx // 4
            W[i, word_pos] = (W[i, word_pos] & ~(0xFF << (8 * byte_pos))) | \
                (np.random.randint(0, 256) << (8 * byte_pos))
    
    order, data = brain.pack_rows(W)
    unpacked_W = brain.unpack_rows(data, 2500, BW)
    assert np.array_equal(unpacked_W, W[order])
    assert np.array_equal(np.sort(order), np.arange(2500))
    assert len(data) < 0.25 * W.nbytes
    print("Check 1: pack/unpack round trip OK")

def check2_damaged_data():
    brain.ROWS_CHUNK = 1000
    BW = brain.layout(16)["BW"]
    n = 10
    W = np.random.randint(0, 2**32, (n, BW), dtype=np.uint32)
    order, data = brain.pack_rows(W)
    
    test_cases = [
        data[:len(data)//2],
        np.concatenate((np.frombuffer(data, dtype=np.uint8), np.array([0], dtype=np.uint8))),
        np.concatenate((np.frombuffer(data, dtype=np.uint8)[:len(data)//2], np.random.randint(0, 256, size=len(data)//2, dtype=np.uint8)[len(data)//2:]))
    ]
    
    for damaged_data in test_cases:
        try:
            brain.unpack_rows(damaged_data, n, BW)
            assert False, "Damaged data did not raise ValueError"
        except ValueError:
            pass
    print("Check 2: Damaged data raises ValueError OK")

def check3_gpu_cpu_consistency():
    H = 16
    capacity = 900
    seed = 42
    per = 300
    brain.ROWS_CHUNK = 100
    
    cpu_brains = brain.CpuBrains(H, capacity, seed)
    gpu_brains = brain.GpuBrains(H, capacity, seed, per=per)
    
    slots_to_randomize = list(range(0, capacity, 3))
    key = np.random.randint(0, 2**32, size=1, dtype=np.uint32)
    cpu_brains.randomize(slots_to_randomize, key)
    gpu_brains.randomize(slots_to_randomize, key)
    
    shuffled_slots = np.random.permutation(slots_to_randomize)
    cpu_W, cpu_HS = cpu_brains.get_rows(shuffled_slots)
    gpu_W, gpu_HS = gpu_brains.get_rows(shuffled_slots)
    
    assert np.array_equal(cpu_W, gpu_W)
    assert np.array_equal(cpu_HS, gpu_HS)
    
    W_new = np.random.randint(0, 2**32, (len(shuffled_slots), brain.layout(H)["BW"]), dtype=np.uint32)
    HS_new = np.random.randint(-127, 128, (len(shuffled_slots), H), dtype=np.int32)
    
    cpu_brains.load_rows(shuffled_slots, W_new, HS_new)
    gpu_brains.load_rows(shuffled_slots, W_new, HS_new)
    
    cpu_W_state, cpu_HS_state = cpu_brains.get_state()
    gpu_W_state, gpu_HS_state = gpu_brains.get_state()
    
    assert np.array_equal(cpu_W_state, gpu_W_state)
    assert np.array_equal(cpu_HS_state, gpu_HS_state)
    
    for i, slot in enumerate(shuffled_slots):
        assert np.array_equal(cpu_W_state[slot], W_new[i])
        assert np.array_equal(gpu_W_state[slot], W_new[i])
        assert np.array_equal(cpu_HS_state[slot], HS_new[i])
        assert np.array_equal(gpu_HS_state[slot], HS_new[i])
    
    print("Check 3: GPU == CPU for get_rows / load_rows OK")

def check4_brains_off_save():
    p = gc.GlobeParams(N=16, F=4, n0=300, capacity=60000, seed=5, sun_total=6000.0, brains=0, brain_H=16)
    w = savegame.make("cpu", p)
    for _ in range(5):
        w.step()
    
    with tempfile.NamedTemporaryFile(suffix='.kin', delete=False) as tmp:
        savegame.save(w, tmp.name)
        z = np.load(tmp.name)
        keys = list(z.keys())
        expected_keys = ["field", "format", "history", "parts", "settings", "t"]
        assert keys == expected_keys
        assert z["format"] == 1
    print("Check 4: Brains-off save OK")

def check5_exact_continue():
    brain.ROWS_CHUNK = 16384
    p = gc.GlobeParams(N=16, F=4, n0=300, capacity=60000, seed=5, sun_total=6000.0, brains=1, brain_H=16)
    
    for kind in ["gpu", "cpu"]:
        wA = savegame.make(kind, p)
        for _ in range(40):
            wA.step()
        
        wB = savegame.make(kind, p)
        for _ in range(10):
            wB.step()
        
        living_count = np.sum(wB.get_parts()[gc.ROW_ALIVE] == 1)
        assert living_count < p.capacity
        
        with tempfile.NamedTemporaryFile(suffix='.kin', delete=False) as tmp:
            savegame.save(wB, tmp.name)
            z = np.load(tmp.name)
            keys = list(z.keys())
            expected_keys = ["field", "format", "history", "parts", "settings", "t", "bslots", "bpack", "bmem"]
            assert keys == expected_keys
            assert z["format"] == 2
        
        wB_loaded, _ = savegame.load(tmp.name, kind)
        for _ in range(30):
            wB_loaded.step()
        
        assert wA.t == wB_loaded.t
        assert np.array_equal(wA.get_parts(), wB_loaded.get_parts())
        assert np.array_equal(wA.get_field(), wB_loaded.get_field())
        
        living_slots_A = np.flatnonzero(wA.get_parts()[gc.ROW_ALIVE] == 1)
        living_slots_B = np.flatnonzero(wB_loaded.get_parts()[gc.ROW_ALIVE] == 1)
        assert np.array_equal(living_slots_A, living_slots_B)
        
        W_A, HS_A = wA.brains.get_rows(living_slots_A)
        W_B, HS_B = wB_loaded.brains.get_rows(living_slots_B)
        assert np.array_equal(W_A, W_B)
        assert np.array_equal(HS_A, HS_B)
    print("Check 5: Exact continue WITH brains OK")

def check6_refusals():
    brain.ROWS_CHUNK = 16384
    p = gc.GlobeParams(N=16, F=4, n0=300, capacity=60000, seed=5, sun_total=6000.0, brains=1, brain_H=16)
    
    w = savegame.make("cpu", p)
    for _ in range(10):
        w.step()
    
    with tempfile.NamedTemporaryFile(suffix='.kin', delete=False) as tmp:
        savegame.save(w, tmp.name)
        z = np.load(tmp.name)
        d = dict(z)
        
        # Test case (a): Rewrite without bslots/bpack/bmem and format 1
        d.pop("bslots")
        d.pop("bpack")
        d.pop("bmem")
        d["format"] = 1
        
        with tempfile.NamedTemporaryFile(suffix='.kin', delete=False) as tmp_a:
            np.savez_compressed(tmp_a.name, **d)
            try:
                savegame.load(tmp_a.name, "cpu")
                assert False, "Load did not raise ValueError for missing brain keys"
            except ValueError:
                pass
        
        # Test case (b): Rewrite with one entry removed from bslots and bmem
        d = dict(z)
        if len(d["bslots"]) > 0:
            d["bslots"] = d["bslots"][1:]
            d["bmem"] = d["bmem"][1:]
            
            with tempfile.NamedTemporaryFile(suffix='.kin', delete=False) as tmp_b:
                np.savez_compressed(tmp_b.name, **d)
                try:
                    savegame.load(tmp_b.name, "cpu")
                    assert False, "Load did not raise ValueError for mismatched brain data"
                except ValueError:
                    pass
    print("Check 6: Refusals OK")

if __name__ == "__main__":
    check1_pack_unpack()
    check2_damaged_data()
    check3_gpu_cpu_consistency()
    check4_brains_off_save()
    check5_exact_continue()
    check6_refusals()
    print("BRAINS SAVE OK")
