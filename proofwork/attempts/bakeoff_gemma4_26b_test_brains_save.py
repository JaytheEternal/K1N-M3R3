import brain, savegame, globe_cpu as gc
import numpy as np
import tempfile, os, random

def fail(msg):
    print(f"FAIL: {msg}")
    exit(1)

def test():
    # 1. Pack/Unpack
    brain.ROWS_CHUNK = 1000
    H = 16
    BW = brain.layout(H)["BW"]
    
    # n=0
    W0 = np.zeros((0, BW), dtype=np.uint32)
    order0, data0 = brain.pack_rows(W0)
    W_up0 = brain.unpack_rows(data0, 0, BW)
    if W_up0.shape != (0, BW): fail("n=0 shape mismatch")
    
    # n=1
    W1 = np.random.randint(0, 2**32, size=(1, BW), dtype=np.uint32)
    order1, data1 = brain.pack_rows(W1)
    W_up1 = brain.unpack_rows(data1, 1, BW)
    if not np.array_equal(W_up1, W1[order1]): fail("n=1 mismatch")
    if list(sorted(order1)) != [0]: fail("n=1 order mismatch")

    # n=5
    W5 = np.random.randint(0, 2**32, size=(5, BW), dtype=np.uint32)
    order5, data5 = brain.pack_rows(W5)
    W_up5 = brain.unpack_rows(data5, 5, BW)
    if not np.array_equal(W_up5, W5[order5]): fail("n=5 mismatch")
    if list(sorted(order5)) != list(range(5)): fail("n=5 order mismatch")

    # n=2500 (family)
    W_fam = np.zeros((2500, BW), dtype=np.uint32)
    W_base = np.random.randint(0, 2**32, size=(3, BW), dtype=np.uint32)
    num_to_change = max(1, int(BW * 0.01))
    for i in range(2500):
        W_fam[i] = W_base[i % 3].copy()
        idx = np.random.choice(BW, num_to_change, replace=False)
        W_fam[i][idx] ^= 0xFFFFFFFF
    order_f, data_f = brain.pack_rows(W_fam)
    W_up_f = brain.unpack_rows(data_f, 2500, BW)
    if not np.array_equal(W_up_f, W_fam[order_f]): fail("family mismatch")
    if list(sorted(order_f)) != list(range(2500)): fail("family order mismatch")
    if len(data_f) >= 0.25 * W_fam.nbytes: fail("family data too large")
    print("OK 1")

    # 2. Damaged
    W2 = np.random.randint(0, 2**32, size=(10, BW), dtype=np.uint32)
    order2, data2 = brain.pack_rows(W2)
    try:
        brain.unpack_rows(data2[:len(data2)//2], 10, BW)
        fail("Damaged data (half) should fail")
    except ValueError:
        pass
    try:
        brain.unpack_rows(data2 + b'\x00', 10, BW)
        fail("Damaged data (extra byte) should fail")
    except ValueError:
        pass
    data2_alt = bytearray(data2)
    data2_alt[len(data2_alt)//2] ^= 0xFF
    try:
        W_up2 = brain.unpack_rows(bytes(data2_alt), 10, BW)
        if np.array_equal(W_up2, W2[order2]):
            fail("Damaged data (middle byte) should mismatch or fail")
    except ValueError:
        pass
    print("OK 2")

    # 3. GPU == CPU
    H = 16; cap = 900; seed = 5; BW = brain.layout(H)["BW"]
    brain.ROWS_CHUNK = 100
    cb = brain.CpuBrains(H, cap, seed)
    gb = brain.GpuBrains(H, cap, seed, per=300)
    key = 42
    slots = list(range(0, cap, 3))
    cb.randomize(slots, key)
    gb.randomize(slots, key)
    shuffled_slots = list(slots)
    random.shuffle(shuffled_slots)
    W_c, HS_c = cb.get_rows(shuffled_slots)
    W_g, HS_g = gb.get_rows(shuffled_slots)
    if not np.array_equal(W_c, W_g): fail("GPU/CPU W mismatch")
    if not np.array_equal(HS_c, HS_g): fail("GPU/CPU HS mismatch")
    W_cs, HS_cs = cb.get_state()
    W_gs, HS_gs = gb.get_state()
    for i, slot in enumerate(shuffled_slots):
        if not np.array_equal(W_c[i], W_cs[slot]): fail("get_rows vs get_state W mismatch")
        if not np.array_equal(HS_c[i], HS_cs[slot]): fail("get_rows vs get_state HS mismatch")
    W_load = np.random.randint(0, 2**32, size=(len(slots), BW), dtype=np.uint32)
    HS_load = np.random.randint(-127, 128, size=(len(slots), H), dtype=np.int32)
    cb.load_rows(slots, W_load, HS_load)
    gb.load_rows(slots, W_load, HS_load)
    W_cs2, HS_cs2 = cb.get_state()
    W_gs2, HS_gs2 = gb.get_state()
    if not np.array_equal(W_cs2, W_gs2): fail("load_rows W mismatch")
    if not np.array_equal(HS_cs2, HS_gs2): fail("load_rows HS mismatch")
    for i, slot in enumerate(slots):
        if not np.array_equal(W_cs2[slot], W_load[i]): fail("load_rows content W mismatch")
        if not np.array_equal(HS_cs2[slot], HS_load[i]): fail("load_rows content HS mismatch")
    mask = np.ones(cap, dtype=bool)
    mask[slots] = False
    if not np.all(W_cs2[mask] == 0): fail("load_rows non-loaded W not zero")
    if not np.all(HS_cs2[mask] == 0): fail("load_rows non-loaded HS not zero")
    print("OK 3")

    # 4. Brains-off save
    p = gc.GlobeParams(N=16, F=4, n0=300, capacity=60000, seed=5, sun_total=6000.0, brains=0, brain_H=16)
    w = savegame.make("gpu", p)
    for _ in range(5): w.step()
    with tempfile.NamedTemporaryFile(suffix=".kin", delete=False) as tf:
        path4 = tf.name
    savegame.save(w, path4)
    with np.load(path4, allow_pickle=True) as z4:
        if z4['format'] != 1: fail("brains-off format should be 1")
        for k in ["field", "format", "history", "parts", "settings", "t"]:
            if k not in z4.files: fail(f"missing key {k}")
        for k in ["bslots", "bpack", "bmem"]:
            if k in z4.files: fail(f"extra key {k}")
    os.remove(path4)
    print("OK 4")

    # 5. Exact continue WITH brains
    brain.ROWS_CHUNK = 16384
    for kind in ["gpu", "cpu"]:
        p = gc.GlobeParams(N=16, F=4, n0=300, capacity=60000, seed=5, sun_total=6000.0, brains=1, brain_H=16)
        wA = savegame.make(kind, p)
        for _ in range(40): wA.step()
        wB = savegame.make(kind, p)
        for _ in range(10): wB.step()
        living_B = np.flatnonzero(wB.get_parts()[gc.ROW_ALIVE] == 1)
        if len(living_B) >= p.capacity: fail("test world is full")
        with tempfile.NamedTemporaryFile(suffix=".kin", delete=False) as tf:
            path5 = tf.name
        savegame.save(wB, path5)
        with np.load(path5, allow_pickle=True) as z5:
            if z5['format'] != 2: fail("brains save format should be 2")
        wB_loaded, _ = savegame.load(path5, kind)
        for _ in range(30): wB_loaded.step()
        if wA.t != wB_loaded.t: fail("t mismatch")
        if not np.array_equal(wA.get_parts(), wB_loaded.get_parts()): fail("parts mismatch")
        if not np.array_equal(wA.get_field(), wB_loaded.get_field()): fail("field mismatch")
        living_A = np.flatnonzero(wA.get_parts()[gc.ROW_ALIVE] == 1)
        living_L = np.flatnonzero(wB_loaded.get_parts()[gc.ROW_ALIVE] == 1)
        if not np.array_equal(living_A, living_L): fail("living mismatch")
        W_A, HS_A = wA.brains.get_rows(living_A)
        W_L, HS_L = wB_loaded.brains.get_rows(living_A)
        if not np.array_equal(W_A, W_L): fail("brains W mismatch")
        if not np.array_equal(HS_A, HS_L): fail("brains HS mismatch")
        os.remove(path5)
    print("OK 5")

    # 6. Refusals
    p = gc.GlobeParams(N=16, F=4, n0=300, capacity=60000, seed=5, sun_total=6000.0, brains=1, brain_H=16)
    w_orig = savegame.make("gpu", p)
    for _ in range(10): w_orig.step()
    with tempfile.NamedTemporaryFile(suffix=".kin", delete=False) as tf:
        path_orig = tf.name
    savegame.save(w_orig, path_orig)
    with np.load(path_orig, allow_pickle=True) as z:
        # (a)
        d_a = dict(field=z['field'], format=1, history=z['history'], parts=z['parts'], settings=z['settings'], t=z['t'])
        with tempfile.NamedTemporaryFile(suffix=".kin", delete=False) as tf_a:
            path_a = tf_a.name
        np.savez_compressed(path_a, **d_a)
        try:
            savegame.load(path_a, "gpu")
            fail("Refusal (a) failed")
        except ValueError:
            pass
        os.remove(path_a)
        # (b)
        d_b = dict(bslots=z['bslots'][:-1], bpack=z['bpack'], bmem=z['bmem'][:-1],
                   format=z['format'], field=z['field'], history=z['history'],
                   parts=z['parts'], settings=z['settings'], t=z['t'])
        with tempfile.NamedTemporaryFile(suffix=".kin", delete=False) as tf_b:
            path_b = tf_b.name
        np.savez_compressed(path_b, **d_b)
        try:
            savegame.load(path_b, "gpu")
            fail("Refusal (b) failed")
        except ValueError:
            pass
        os.remove(path_b)
    os.remove(path_orig)
    print("OK 6")

test()
print("BRAINS SAVE OK")
