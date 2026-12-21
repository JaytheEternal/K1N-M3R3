import os
import tempfile
import numpy as np
from brain import layout, ROWS_CHUNK, pack_rows, unpack_rows, CpuBrains, GpuBrains
from savegame import save as savegame_save, load as savegame_load, make as savegame_make
from globe_cpu import GlobeParams as gc

def test_pack_unpack_roundtrip():
    ROWS_CHUNK = 1000
    H = 16
    BW = layout(H)["BW"]

    # Test cases: n=0, n=1, n=5, n=2500
    test_cases = [0, 1, 5]
    test_cases.append(2500)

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

        order, data = pack_rows(family_rows)
        unpacked_rows = unpack_rows(data, n, BW)

        if not np.array_equal(unpacked_rows, family_rows[order]):
            print(f"FAIL: pack/unpack roundtrip failed for n={n}")
            return False

        if not np.array_equal(sorted(order), list(range(n))):
            print(f"FAIL: order not a permutation of range(n) for n={n}")
            return False

        # Check compression for n=2500
        if n == 2500:
            expected_size = n * BW * 4  # bytes for uncompressed
            if len(data) >= expected_size * 0.25:
                print(f"FAIL: data not compressed enough for n={n}")
                return False

    print("OK: pack/unpack roundtrip")
    return True

def test_damaged_data():
    ROWS_CHUNK = 1000
    H = 16
    BW = layout(H)["BW"]
    n = 5
    rows = np.random.randint(0, 2**32, (n, BW), dtype=np.uint32)
    order, data = brain.pack_rows(rows)

    # Test cases for damaged data
    test_cases = [
        ("first half", data[:len(data)//2]),
        ("extra byte", data + np.uint8(0).tobytes()),
        ("middle byte", data[:len(data)//2] + np.uint8(1).tobytes() + data[len(data)//2:]),
    ]

    for desc, bad_data in test_cases:
        try:
            brain.unpack_rows(bad_data, n, BW)
            print(f"FAIL: {desc} data should raise ValueError")
            return False
        except ValueError:
            pass

    print("OK: damaged data raises ValueError")
    return True

def test_gpu_cpu_consistency():
    H = 16
    capacity = 900
    seed = 42
    per = 300
    brain.ROWS_CHUNK = 100

    cpu_brains = brain.CpuBrains(H, capacity, seed)
    gpu_brains = brain.GpuBrains(H, capacity, seed, per=per)

    # Randomize the same slots on both
    slots_to_randomize = range(0, capacity, 3)
    key = np.random.randint(0, 2**32, size=1)
    cpu_brains.randomize(slots_to_randomize, key)
    gpu_brains.randomize(slots_to_randomize, key)

    # Get rows from shuffled slot list
    shuffled_slots = np.random.permutation(capacity)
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
        print("FAIL: GPU and CPU states differ after load_rows")
        return False

    # Check that only the loaded slots have non-zero rows
    for i in range(capacity):
        if i not in shuffled_slots:
            if not np.all(cpu_state[0][i] == 0) or not np.all(cpu_state[1][i] == 0):
                print("FAIL: non-loaded slots not zeroed")
                return False

    print("OK: GPU == CPU for get_rows / load_rows")
    return True

def test_brains_off_save():
    p = gc.GlobeParams(N=16, F=4, n0=300, capacity=60000, seed=5, sun_total=6000.0, brains=0)
    w = savegame.make("cpu", p)

    for _ in range(5):
        w.step()

    with tempfile.NamedTemporaryFile(suffix='.kin', delete=False) as f:
        savegame.save(w, f.name)
        world, _ = savegame.load(f.name, "cpu")

    expected_keys = ["field", "format", "history", "parts", "settings", "t"]
    loaded_keys = list(np.load(f.name).files)

    if loaded_keys != expected_keys:
        print(f"FAIL: brains-off save keys mismatch. Expected: {expected_keys}, Got: {loaded_keys}")
        return False

    print("OK: brains-off save")
    return True

def test_exact_continue_with_brains():
    p = gc.GlobeParams(N=16, F=4, n0=300, capacity=60000, seed=5, sun_total=6000.0, brains=1, brain_H=16)

    # Run world A for 40 steps
    world_A = savegame.make("cpu", p)
    for _ in range(40):
        world_A.step()

    # Run world B for 10 steps, then save
    world_B = savegame.make("cpu", p)
    for _ in range(10):
        world_B.step()

    if np.sum(world_B.get_parts()[gc.ROW_ALIVE]) >= world_B.p.capacity:
        print("FAIL: test world is full")
        return False

    with tempfile.NamedTemporaryFile(suffix='.kin', delete=False) as f:
        savegame.save(world_B, f.name)
        loaded_world, _ = savegame.load(f.name, "cpu")

    # Compare with world A
    if world_A.t != loaded_world.t:
        print(f"FAIL: t mismatch. A: {world_A.t}, Loaded: {loaded_world.t}")
        return False

    if not np.array_equal(world_A.get_parts(), loaded_world.get_parts()):
        print("FAIL: get_parts mismatch")
        return False

    if not np.array_equal(world_A.get_field(), loaded_world.get_field()):
        print("FAIL: get_field mismatch")
        return False

    living_A = np.flatnonzero(world_A.get_parts()[gc.ROW_ALIVE] == 1)
    living_B = np.flatnonzero(loaded_world.get_parts()[gc.ROW_ALIVE] == 1)

    if not np.array_equal(living_A, living_B):
        print("FAIL: living slot list mismatch")
        return False

    W_A, HS_A = world_A.brains.get_state()
    W_B, HS_B = loaded_world.brains.get_state()

    if not np.array_equal(W_A[living_A], W_B[living_A]) or not np.array_equal(HS_A[living_A], HS_B[living_A]):
        print("FAIL: brain rows or memory mismatch")
        return False

    print("OK: exact continue with brains")
    return True

def test_refusals():
    p = gc.GlobeParams(N=16, F=4, n0=300, capacity=60000, seed=5, sun_total=6000.0, brains=1, brain_H=16)
    world = savegame.make("cpu", p)
    for _ in range(10):
        world.step()

    with tempfile.NamedTemporaryFile(suffix='.kin', delete=False) as f:
        savegame.save(world, f.name)
        z = np.load(f.name)
        d = {key: z[key] for key in z.files}

        # Test (a): Remove bslots/bpack/bmem and set format to 1
        d.pop("bslots", None)
        d.pop("bpack", None)
        d.pop("bmem", None)
        d["format"] = 1

        new_path = f.name.replace('.kin', '_modified_a.kin')
        with open(new_path, 'wb') as fh:
            np.savez_compressed(fh, **d)

        try:
            savegame.load(new_path, "cpu")
            print("FAIL: load should raise ValueError for format 1 without brain keys")
            os.remove(new_path)
            return False
        except ValueError:
            pass
        os.remove(new_path)

        # Test (b): Replace one bslots entry with a non-living slot
        living_slots = np.flatnonzero(world.get_parts()[gc.ROW_ALIVE] == 1)
        if len(living_slots) == 0:
            print("FAIL: no living slots found")
            return False

        non_living_slot = (living_slots[0] + 1) % world.p.capacity
        d["bslots"] = np.append(d["bslots"], non_living_slot)

        new_path = f.name.replace('.kin', '_modified_b.kin')
        with open(new_path, 'wb') as fh:
            np.savez_compressed(fh, **d)

        try:
            savegame.load(new_path, "cpu")
            print("FAIL: load should raise ValueError for invalid bslots")
            os.remove(new_path)
            return False
        except ValueError:
            pass
        os.remove(new_path)

    print("OK: refusals")
    return True

def main():
    checks = [
        test_pack_unpack_roundtrip,
        test_damaged_data,
        test_gpu_cpu_consistency,
        test_brains_off_save,
        test_exact_continue_with_brains,
        test_refusals,
    ]

    for check in checks:
        if not check():
            return

    print("BRAINS SAVE OK")

if __name__ == "__main__":
    main()