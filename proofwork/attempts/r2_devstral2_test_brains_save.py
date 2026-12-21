import tempfile
import numpy as np
from brain import pack_rows, unpack_rows, CpuBrains, ROWS_CHUNK
import savegame
import globe_cpu as gc

print("Test 1: pack/unpack round trip")
ROWS_CHUNK = 1000
H = 16
BW = __import__('brain').layout(H)['BW']

# Test with n=0
W0 = np.zeros((0, BW), dtype=np.uint32)
order0, data0 = pack_rows(W0)
# For n=0, order should be empty and data should be empty or minimal
W0_unpacked = unpack_rows(data0, 0, BW)
assert W0_unpacked.shape == (0, BW)
assert sorted(order0) == list(range(0))
print("  n=0 OK")

# Test with n=1
W1 = np.random.randint(0, 2**32, size=(1, BW), dtype=np.uint32)
order1, data1 = pack_rows(W1)
W1_unpacked = unpack_rows(data1, 1, BW)
assert W1_unpacked.shape == (1, BW) and np.array_equal(W1_unpacked, W1[order1])
assert sorted(order1) == [0]
print("  n=1 OK")

# Test with n=5
W5 = np.random.randint(0, 2**32, size=(5, BW), dtype=np.uint32)
order5, data5 = pack_rows(W5)
W5_unpacked = unpack_rows(data5, 5, BW)
assert W5_unpacked.shape == (5, BW) and np.array_equal(W5_unpacked, W5[order5])
assert sorted(order5) == list(range(5))
print("  n=5 OK")

# Test with 2500 family rows
base_rows = np.random.randint(0, 2**32, size=(3, BW), dtype=np.uint32)
W2500 = base_rows.copy()
for i in range(3, 2500):
    idx = i % 3
    W2500 = np.concatenate([W2500, base_rows[idx:idx+1]], axis=0)
# Add small random changes (1% of bytes)
for i in range(3, 2500):
    for j in range(BW):
        if np.random.random() < 0.01:
            W2500[i, j] = np.random.randint(0, 2**32, dtype=np.uint32)
order2500, data2500 = pack_rows(W2500)
W2500_unpacked = unpack_rows(data2500, 2500, BW)
assert W2500_unpacked.shape == (2500, BW) and np.array_equal(W2500_unpacked, W2500[order2500])
assert sorted(order2500) == list(range(2500))
compression_ratio = len(data2500) / (W2500.nbytes)
assert compression_ratio < 0.25, f"Compression ratio {compression_ratio} >= 0.25"
print("  n=2500 family OK")

print("Test 2: Damaged data raises ValueError")
try:
    unpack_rows(data5[:len(data5)//2], 5, BW)
    assert False, "Should raise ValueError for truncated data"
except ValueError:
    pass
print("  truncated data OK")

try:
    unpack_rows(data5 + b'\x00', 5, BW)
    assert False, "Should raise ValueError for extra byte"
except ValueError:
    pass
print("  extra byte OK")

try:
    corrupted_data = bytearray(data5)
    corrupted_data[100] = (corrupted_data[100] + 1) % 256
    unpack_rows(bytes(corrupted_data), 5, BW)
    # Acceptable if it raises ValueError or gives wrong result
    result = unpack_rows(bytes(corrupted_data), 5, BW)
    if np.array_equal(result, W5[order5]):
        assert False, "Corrupted data should not match"
except ValueError:
    pass
print("  corrupted data OK")

print("Test 3: GPU == CPU for get_rows/load_rows")
capacity = 900
per = 300
seed = 42
ROWS_CHUNK = 100

cpu_brains = CpuBrains(H, capacity, seed)
gpu_brains = __import__('brain', fromlist=['GpuBrains']).GpuBrains(H, capacity, seed, per=per)

slots_to_randomize = list(range(0, capacity, 3))
key = 42
cpu_brains.randomize(slots_to_randomize, key)
gpu_brains.randomize(slots_to_randomize, key)

shuffled_slots = np.random.permutation(capacity)[:100].tolist()
W_cpu, HS_cpu = cpu_brains.get_rows(shuffled_slots)
W_gpu, HS_gpu = gpu_brains.get_rows(shuffled_slots)
assert np.array_equal(W_cpu, W_gpu) and np.array_equal(HS_cpu, HS_gpu), "get_rows differ"

W_full, HS_full = cpu_brains.get_state()
for i, slot in enumerate(shuffled_slots):
    assert np.array_equal(W_cpu[i], W_full[slot]) and np.array_equal(HS_cpu[i], HS_full[slot])
print("  get_rows OK")

# Test load_rows
load_slots = [10, 20, 30, 40]
W_load = np.random.randint(0, 2**32, size=(4, BW), dtype=np.uint32)
HS_load = np.random.randint(-127, 128, size=(4, H), dtype=np.int32)

cpu_brains.load_rows(load_slots, W_load, HS_load)
gpu_brains.load_rows(load_slots, W_load, HS_load)

W_cpu_state, HS_cpu_state = cpu_brains.get_state()
W_gpu_state, HS_gpu_state = gpu_brains.get_state()
assert np.array_equal(W_cpu_state, W_gpu_state) and np.array_equal(HS_cpu_state, HS_gpu_state), "load_rows differ"

for slot in load_slots:
    idx = load_slots.index(slot)
    assert np.array_equal(W_cpu_state[slot], W_load[idx]) and np.array_equal(HS_cpu_state[slot], HS_load[idx])
print("  load_rows OK")

# Check other slots are 0
for slot in range(capacity):
    if slot not in load_slots:
        assert np.all(W_cpu_state[slot] == 0) and np.all(HS_cpu_state[slot] == 0), f"Slot {slot} not zero"
print("  zero slots OK")

print("Test 4: Brains-off save")
p_no_brains = gc.GlobeParams(N=16, F=4, n0=300, capacity=60000, seed=5, sun_total=6000.0, brains=0, brain_H=0)
w_no_brains = savegame.make("cpu", p_no_brains)
for _ in range(5):
    w_no_brains.step()

with tempfile.NamedTemporaryFile(suffix='.kin', delete=False) as f:
    path_no_brains = f.name
savegame.save(w_no_brains, path_no_brains)

loaded = np.load(path_no_brains)
keys = set(loaded.keys())
expected_keys = set(['field', 'format', 'history', 'parts', 'settings', 't'])
assert keys == expected_keys, f"Expected keys {expected_keys}, got {keys}"
assert loaded['format'] == 1
print("  format 1 OK")
print("  keys OK")

print("Test 5: Exact continue WITH brains")
ROWS_CHUNK = 16384
p_brains = gc.GlobeParams(N=16, F=4, n0=300, capacity=60000, seed=5, sun_total=6000.0, brains=1, brain_H=16)

worlds = dict()
for kind in ['cpu', 'gpu']:
    worlds[kind] = savegame.make(kind, p_brains)
    for _ in range(40):
        worlds[kind].step()

for kind in ['cpu', 'gpu']:
    # Save after 10 steps
    temp_world = savegame.make(kind, p_brains)
    for _ in range(10):
        temp_world.step()
    
    living = np.flatnonzero(temp_world.get_parts()[gc.ROW_ALIVE] == 1)
    if len(living) >= temp_world.capacity:
        print("FAIL test world is full")
        exit(1)
    
    with tempfile.NamedTemporaryFile(suffix='.kin', delete=False) as f:
        save_path = f.name
    savegame.save(temp_world, save_path)

    loaded = np.load(save_path)
    assert loaded['format'] == 2, f"Expected format 2, got {loaded['format']}"

for kind2 in ['cpu', 'gpu']:
    for kind in ['cpu', 'gpu']:
        with tempfile.NamedTemporaryFile(suffix='.kin', delete=False) as f:
            load_path = f.name
        
        # Load and run
        loaded_world, _ = savegame.load(save_path, kind2)
        for _ in range(30):
            loaded_world.step()
        
        # Compare with world that ran 40 steps
        ref_world = worlds[kind]
        assert loaded_world.t == ref_world.t, f"t mismatch for {kind2} loading {kind}"
        assert np.array_equal(loaded_world.get_parts(), ref_world.get_parts()), f"parts mismatch for {kind2} loading {kind}"
        assert np.allclose(loaded_world.get_field(), ref_world.get_field()), f"field mismatch for {kind2} loading {kind}"
        
        living_ref = np.flatnonzero(ref_world.get_parts()[gc.ROW_ALIVE] == 1)
        living_loaded = np.flatnonzero(loaded_world.get_parts()[gc.ROW_ALIVE] == 1)
        assert np.array_equal(living_ref, living_loaded), f"living slots mismatch for {kind2} loading {kind}"
        
        W_ref, HS_ref = ref_world.brains.get_rows(living_ref)
        W_loaded, HS_loaded = loaded_world.brains.get_rows(living_loaded)
        assert np.array_equal(W_ref, W_loaded) and np.array_equal(HS_ref, HS_loaded), f"brain rows mismatch for {kind2} loading {kind}"
        
print("  continue OK")

print("Test 6: Refusals")
# Create a valid brains save
p_test = gc.GlobeParams(N=16, F=4, n0=300, capacity=60000, seed=5, sun_total=6000.0, brains=1, brain_H=16)
w_test = savegame.make("cpu", p_test)
for _ in range(10):
    w_test.step()

with tempfile.NamedTemporaryFile(suffix='.kin', delete=False) as f:
    test_path = f.name
savegame.save(w_test, test_path)

# (a) Rewrite without bslots/bpack/bmem and with format 1
loaded_dict = dict(np.load(test_path + '.npz'))
del loaded_dict['bslots']
del loaded_dict['bpack']
del loaded_dict['bmem']
loaded_dict['format'] = 1
with tempfile.NamedTemporaryFile(suffix='.kin', delete=False) as f:
    bad_path_a = f.name
np.savez_compressed(bad_path_a, **loaded_dict)

try:
    savegame.load(bad_path_a + '.npz', 'cpu')
    assert False, "Should raise ValueError for missing brain data"
except ValueError:
    pass
print("  refusal (a) OK")

# (b) Rewrite with one invalid bslots entry
loaded_dict = dict(np.load(test_path + '.npz'))
bslots = loaded_dict['bslots'].copy()
if len(bslots) > 0:
    bslots[0] = (bslots[0] + 1) % w_test.capacity
    loaded_dict['bslots'] = bslots
with tempfile.NamedTemporaryFile(suffix='.kin', delete=False) as f:
    bad_path_b = f.name
np.savez_compressed(bad_path_b, **loaded_dict)

try:
    savegame.load(bad_path_b + '.npz', 'cpu')
    assert False, "Should raise ValueError for invalid bslots"
except ValueError:
    pass
print("  refusal (b) OK")

print("BRAINS SAVE OK")
