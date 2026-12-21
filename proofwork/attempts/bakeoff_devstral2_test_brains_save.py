import tempfile
import numpy as np
import brain
import savegame
import globe_cpu as gc
import os

def test_pack_unpack():
    H = 16
    BW = brain.layout(H)["BW"]
    brain.ROWS_CHUNK = 1000
    
    # Test n = 0
    W = np.zeros((0, BW), dtype=np.uint32)
    order, data = brain.pack_rows(W)
    W2 = brain.unpack_rows(data, 0, BW)
    assert W2.shape == (0, BW) and np.array_equal(W2, W[order])
    assert np.array_equal(sorted(order), list(range(0)))
    print("OK n=0")
    
    # Test n = 1
    W = np.random.randint(0, 2**32, (1, BW), dtype=np.uint32)
    order, data = brain.pack_rows(W)
    W2 = brain.unpack_rows(data, 1, BW)
    assert W2.shape == (1, BW) and np.array_equal(W2, W[order])
    assert np.array_equal(sorted(order), list(range(1)))
    print("OK n=1")
    
    # Test n = 5
    W = np.random.randint(0, 2**32, (5, BW), dtype=np.uint32)
    order, data = brain.pack_rows(W)
    W2 = brain.unpack_rows(data, 5, BW)
    assert W2.shape == (5, BW) and np.array_equal(W2, W[order])
    assert np.array_equal(sorted(order), list(range(5)))
    print("OK n=5")
    
    # Test n = 2500 family rows
    base_rows = np.random.randint(0, 2**32, (3, BW), dtype=np.uint32)
    W = np.zeros((2500, BW), dtype=np.uint32)
    for i in range(2500):
        base_idx = i % 3
        W[i] = base_rows[base_idx].copy()
        # Modify about 1% of bytes (as byte indices, then convert to element indices)
        n_modify = max(1, int(BW * 4 * 0.01))
        byte_indices = np.random.choice(BW * 4, size=n_modify, replace=False)
        # Convert byte indices to element indices (each element is 4 bytes)
        element_indices = byte_indices // 4
        flat = W[i].flatten()
        flat[element_indices] ^= 1
    
    order, data = brain.pack_rows(W)
    W2 = brain.unpack_rows(data, 2500, BW)
    assert W2.shape == (2500, BW) and np.array_equal(W2, W[order])
    assert np.array_equal(sorted(order), list(range(2500)))
    assert len(data) < 0.25 * W.nbytes
    print("OK n=2500 family rows")

def test_damaged_data():
    H = 16
    BW = brain.layout(H)["BW"]
    W = np.random.randint(0, 2**32, (100, BW), dtype=np.uint32)
    order, data = brain.pack_rows(W)
    
    # Test first half only
    try:
        brain.unpack_rows(data[:len(data)//2], 100, BW)
        assert False, "Should raise ValueError"
    except ValueError:
        pass
    print("OK first half only raises ValueError")
    
    # Test with extra byte
    try:
        brain.unpack_rows(data + b'\x00', 100, BW)
        assert False, "Should raise ValueError"
    except ValueError:
        pass
    print("OK extra byte raises ValueError")
    
    # Test middle byte changed
    data2 = bytearray(data)
    if len(data2) >= 100:
        data2[100] ^= 1
    try:
        W2 = brain.unpack_rows(bytes(data2), 100, BW)
        if not np.array_equal(W2, W[order]):
            print("OK middle byte changed gives different result")
        else:
            assert False, "Should raise ValueError or give different result"
    except ValueError:
        print("OK middle byte changed raises ValueError")

def test_gpu_cpu_equivalence():
    H = 16
    BW = brain.layout(H)["BW"]
    capacity = 900
    brain.ROWS_CHUNK = 100
    
    cpu_brains = brain.CpuBrains(H, capacity, seed=42)
    gpu_brains = brain.GpuBrains(H, capacity, seed=42, per=300)
    
    slots = list(range(0, capacity, 3))
    cpu_brains.randomize(slots, key=hash("test") & 0xFFFFFFFF)
    gpu_brains.randomize(slots, key=hash("test") & 0xFFFFFFFF)
    
    # Test get_rows
    shuffled_slots = slots.copy()
    np.random.shuffle(shuffled_slots)
    
    W_cpu, HS_cpu = cpu_brains.get_rows(shuffled_slots)
    W_gpu, HS_gpu = gpu_brains.get_rows(shuffled_slots)

    W_state, HS_state = cpu_brains.get_state()
    for idx, slot in enumerate(shuffled_slots):
        assert np.array_equal(W_cpu[idx], W_state[slot])
        assert np.array_equal(HS_cpu[idx], HS_state[slot])
    
    assert np.array_equal(W_cpu, W_gpu)
    assert np.array_equal(HS_cpu, HS_gpu)
    print("OK get_rows identical")
    
    # Test load_rows
    W_load = np.random.randint(0, 2**32, (len(shuffled_slots), BW), dtype=np.uint32)
    HS_load = np.random.randint(-127, 128, (len(shuffled_slots), H), dtype=np.int32)
    
    cpu_brains.load_rows(shuffled_slots, W_load, HS_load)
    gpu_brains.load_rows(shuffled_slots, W_load, HS_load)
    
    W_cpu_state, HS_cpu_state = cpu_brains.get_state()
    W_gpu_state, HS_gpu_state = gpu_brains.get_state()
    
    assert np.array_equal(W_cpu_state, W_gpu_state)
    assert np.array_equal(HS_cpu_state, HS_gpu_state)
    
    for i, slot in enumerate(shuffled_slots):
        assert np.array_equal(W_cpu_state[slot], W_load[i])
        assert np.array_equal(HS_cpu_state[slot], HS_load[i])
    
    non_shuffled_slots = [s for s in range(capacity) if s not in shuffled_slots]
    for slot in non_shuffled_slots:
        assert np.all(W_cpu_state[slot] == 0)
        assert np.all(HS_cpu_state[slot] == 0)
    
    print("OK load_rows identical")

def test_brains_off_save():
    p = gc.GlobeParams(N=16, F=4, n0=300, capacity=60000, seed=5, sun_total=6000.0, brains=0)
    w = savegame.make("cpu", p)
    for _ in range(5):
        w.step()
    
    with tempfile.NamedTemporaryFile(suffix='.kin', delete=False) as f:
        path = f.name
    
    savegame.save(w, path)

    with np.load(path) as data:
        # Check that we have the expected keys for format 1
        expected_keys = ['field', 'format', 'history', 'parts', 'settings', 't']
        for key in expected_keys:
            assert key in data.files
        assert data['format'] == 1
    print("OK brains-off save format 1")

    os.unlink(path)

def test_exact_continue():
    brain.ROWS_CHUNK = 16384
    p = gc.GlobeParams(N=16, F=4, n0=300, capacity=60000, seed=5, sun_total=6000.0, brains=1, brain_H=16)
    
    # Create world A and run 40 steps
    wA = savegame.make("cpu", p)
    for _ in range(40):
        wA.step()
    
    # Create world B and run 10 steps
    wB = savegame.make("cpu", p)
    for _ in range(10):
        wB.step()
    
    # Check living count
    living_B = np.flatnonzero(wB.get_parts()[gc.ROW_ALIVE] == 1)
    if len(living_B) >= wB.get_parts().shape[1]:
        print("FAIL test world is full")
        exit(1)
    
    with tempfile.NamedTemporaryFile(suffix='.kin', delete=False) as f:
        path = f.name
    
    savegame.save(wB, path)

    with np.load(path) as data:
        assert data['format'] == 2
    print("OK brains save format 2")

    # Load and run 30 steps for each kind
    for kind2 in ['gpu', 'cpu']:
        wC, _ = savegame.load(path, kind2)
        for _ in range(30):
            wC.step()

        # Compare with wA
        assert wC.t == wA.t
        assert np.array_equal(wC.get_parts(), wA.get_parts())
        assert np.array_equal(wC.get_field(), wA.get_field())

        living_A = np.flatnonzero(wA.get_parts()[gc.ROW_ALIVE] == 1)
        living_C = np.flatnonzero(wC.get_parts()[gc.ROW_ALIVE] == 1)
        assert np.array_equal(living_A, living_C)

        W_A, HS_A = wA.brains.get_rows(living_A)
        W_C, HS_C = wC.brains.get_rows(living_C)
        assert np.array_equal(W_A, W_C)
        assert np.array_equal(HS_A, HS_C)

    os.unlink(path)
    print("OK exact continue")

def test_refusals():
    brain.ROWS_CHUNK = 16384
    p = gc.GlobeParams(N=16, F=4, n0=300, capacity=60000, seed=5, sun_total=6000.0, brains=1, brain_H=16)
    w = savegame.make("cpu", p)
    for _ in range(10):
        w.step()
    
    with tempfile.NamedTemporaryFile(suffix='.kin', delete=False) as f:
        path = f.name
    
    savegame.save(w, path)

    # Test (a): remove brains keys and set format 1
    with np.load(path) as data:
        d = {}
        for k in data.files:
            if k not in ['bslots', 'bpack', 'bmem']:
                d[k] = data[k]
    with tempfile.NamedTemporaryFile(suffix='.kin', delete=False) as f:
        bad_path_a = f.name
    np.savez_compressed(bad_path_a, **d)

    try:
        savegame.load(bad_path_a, "cpu")
        assert False, "Should raise ValueError"
    except ValueError:
        pass
    print("OK refusal (a)")

    os.unlink(bad_path_a)

    # Test (b): remove one entry from bslots and bmem
    with np.load(path) as data:
        d = {}
        for k in data.files:
            d[k] = data[k]
        d['bslots'] = d['bslots'][:-1]
        d['bmem'] = d['bmem'][:-1]
    with tempfile.NamedTemporaryFile(suffix='.kin', delete=False) as f:
        bad_path_b = f.name
    np.savez_compressed(bad_path_b, **d)

    try:
        savegame.load(bad_path_b, "cpu")
        assert False, "Should raise ValueError"
    except ValueError:
        pass
    print("OK refusal (b)")

    os.unlink(bad_path_b)
    os.unlink(path)

if __name__ == "__main__":
    test_pack_unpack()
    test_damaged_data()
    test_gpu_cpu_equivalence()
    test_brains_off_save()
    test_exact_continue()
    test_refusals()
    print("BRAINS SAVE OK")
