import brain, savegame, globe_cpu as gc, numpy as np, tempfile, os, sys, random

def run():
    with tempfile.TemporaryDirectory() as tmpdir:
        # 1. Pack/Unpack
        brain.ROWS_CHUNK = 1000
        H = 16
        BW = brain.layout(H)["BW"]
        for n in [0, 1, 5]:
            W = np.random.randint(0, 2**32, size=(n, BW), dtype=np.uint32)
            order, data = brain.pack_rows(W)
            W_un = brain.unpack_rows(data, n, BW)
            if not np.array_equal(W_un, W[order]):
                print("FAIL 1.1")
                sys.exit(1)
            if sorted(order) != list(range(n)):
                print("FAIL 1.2")
                sys.exit(1)
        
        n2500 = 2500
        W_base = np.random.randint(0, 2**32, size=(3, BW), dtype=np.uint32)
        W2500 = np.zeros((n2500, BW), dtype=np.uint32)
        for i in range(n2500):
            W2500[i] = W_base[i % 3]
            W2500[i, i % BW] ^= 1
        order2500, data2500 = brain.pack_rows(W2500)
        W2500_un = brain.unpack_rows(data2500, n2500, BW)
        if not np.array_equal(W2500_un, W2500[order2500]):
            print("FAIL 1.3")
            sys.exit(1)
        if len(data2500) >= 0.25 * W2500.nbytes:
            print("FAIL 1.4")
            sys.exit(1)
        print("OK 1")

        # 2. Damaged data
        W1 = np.random.randint(0, 2**32, size=(1, BW), dtype=np.uint32)
        order1, data1 = brain.pack_rows(W1)
        try:
            brain.unpack_rows(data1[:len(data1)//2], 1, BW)
            print("FAIL 2.1")
            sys.exit(1)
        except ValueError:
            pass
        try:
            brain.unpack_rows(data1 + b'\x00', 1, BW)
            print("FAIL 2.2")
            sys.exit(1)
        except ValueError:
            pass
        try:
            d_mid = bytearray(data1)
            d_mid[len(d_mid)//2] ^= 0xFF
            res = brain.unpack_rows(bytes(d_mid), 1, BW)
            if np.array_equal(res, W1[order1]):
                print("FAIL 2.3")
                sys.exit(1)
        except ValueError:
            pass
        print("OK 2")

        # 3. GPU vs CPU
        H, cap, per, chunk, seed = 16, 900, 300, 100, 5
        brain.ROWS_CHUNK = chunk
        cb = brain.CpuBrains(H, cap, seed)
        gb = brain.GpuBrains(H, cap, seed, per=per)
        slots = list(range(0, cap, 3))
        key = 42
        cb.randomize(slots, key)
        gb.randomize(slots, key)
        shuff = list(slots)
        random.shuffle(shuff)
        Wc, Hsc = cb.get_rows(shuff)
        Wg, Hsg = gb.get_rows(shuff)
        if not np.array_equal(Wc, Wg) or not np.array_equal(Hsc, Hsg):
            print("FAIL 3.1")
            sys.exit(1)
        W_st, HS_st = cb.get_state()
        if not np.array_equal(Wc, W_st[shuff]) or not np.array_equal(Hsc, HS_st[shuff]):
            print("FAIL 3.2")
            sys.exit(1)
        if not np.array_equal(Wg, W_st[shuff]) or not np.array_equal(Hsg, HS_st[shuff]):
            print("FAIL 3.3")
            sys.exit(1)
        test_slots = [10, 20, 30]
        test_W = np.random.randint(0, 2**32, size=(len(test_slots), BW), dtype=np.uint32)
        test_HS = np.random.randint(-127, 128, size=(len(test_slots), H), dtype=np.int32)
        cb.load_rows(test_slots, test_W, test_HS)
        gb.load_rows(test_slots, test_W, test_HS)
        Wc_st, Hsc_st = cb.get_state()
        Wg_st, Hsg_st = gb.get_state()
        if not np.array_equal(Wc_st, Wg_st) or not np.array_equal(Hsc_st, Hsg_st):
            print("FAIL 3.4")
            sys.exit(1)
        if not np.array_equal(Wc_st[test_slots], test_W) or not np.array_equal(Hsc_st[test_slots], test_HS):
            print("FAIL 3.5")
            sys.exit(1)
        if not np.array_equal(Wg_st[test_slots], test_W) or not np.array_equal(Hsg_st[test_slots], test_HS):
            print("FAIL 3.6")
            sys.exit(1)
        mask = np.ones(cap, dtype=bool)
        mask[test_slots] = False
        if np.any(Wc_st[mask]) or np.any(Hsc_st[mask]) or np.any(Wg_st[mask]) or np.any(Hsg_st[mask]):
            print("FAIL 3.7")
            sys.exit(1)
        print("OK 3")

        # 4. Brains-off
        p = gc.GlobeParams(N=16, F=4, n0=300, capacity=60000, seed=5, sun_total=6000.0, brains=0, brain_H=16)
        w = savegame.make("cpu", p)
        for _ in range(5): w.step()
        path = os.path.join(tmpdir, "off.kin")
        savegame.save(w, path)
        with np.load(path) as z:
            for k in ["field", "format", "history", "parts", "settings", "t"]:
                if k not in z.files:
                    print("FAIL 4")
                    sys.exit(1)
            if len(z.files) != 6:
                print("FAIL 4")
                sys.exit(1)
        print("OK 4")

        # 5. Save/Load/Continue
        for kind in ["gpu", "cpu"]:
            brain.ROWS_CHUNK = 16384
            p = gc.GlobeParams(N=16, F=4, n0=300, capacity=60000, seed=5, sun_total=6000.0, brains=1, brain_H=16)
            wA = savegame.make(kind, p)
            for _ in range(40): wA.step()
            wB = savegame.make(kind, p)
            for _ in range(10): wB.step()
            path = os.path.join(tmpdir, "cont.kin")
            savegame.save(wB, path)
            with np.load(path) as z:
                if z["format"] != 2:
                    print("FAIL 5.1")
                    sys.exit(1)
                living = np.flatnonzero(wB.get_parts()[gc.ROW_ALIVE] == 1)
                if len(living) >= p.capacity:
                    print("FAIL 5.2")
                    sys.exit(1)
            w_load, _ = savegame.load(path, kind=kind)
            for _ in range(30): w_load.step()
            if w_load.t != wA.t:
                print("FAIL 5.3")
                sys.exit(1)
            if not np.array_equal(w_load.get_parts(), wA.get_parts()):
                print("FAIL 5.4")
                sys.exit(1)
            if not np.array_equal(w_load.get_field(), wA.get_field()):
                print("FAIL 5.5")
                sys.exit(1)
            if not np.array_equal(np.flatnonzero(w_load.get_parts()[gc.ROW_ALIVE] == 1), living):
                print("FAIL 5.6")
                sys.exit(1)
            W_l, HS_l = w_load.brains.get_rows(living)
            W_a, HS_a = wA.brains.get_rows(living)
            if not np.array_equal(W_l, W_a) or not np.array_equal(HS_l, HS_a):
                print("FAIL 5.7")
                sys.exit(1)
        print("OK 5")

        # 6. Refusals
        p = gc.GlobeParams(N=16, F=4, n0=300, capacity=60000, seed=5, sun_total=6000.0, brains=1, brain_H=16)
        w = savegame.make("gpu", p)
        for _ in range(10): w.step()
        path = os.path.join(tmpdir, "ref.kin")
        savegame.save(w, path)
        with np.load(path) as z:
            d = dict(z)
        d.pop("bslots")
        d.pop("bpack")
        d.pop("bmem")
        d["format"] = 1
        new_path_a = os.path.join(tmpdir, "ref_a.kin")
        np.savez_compressed(new_path_a, **d)
        try:
            savegame.load(new_path_a, kind="gpu")
            print("FAIL 6a")
            sys.exit(1)
        except ValueError:
            pass
        bs = d["bslots"]
        bs_set = set(bs)
        new_bs = list(bs)
        for i in range(p.capacity):
            if i not in bs_set:
                new_bs[0] = i
                break
        d["bslots"] = np.array(new_bs, dtype=np.uint32)
        new_path_b = os.path.join(tmpdir, "ref_b.kin")
        np.savez_compressed(new_path_b, **d)
        try:
            savegame.load(new_path_b, kind="gpu")
            print("FAIL 6b")
            sys.exit(1)
        except ValueError:
            pass
        print("OK 6")

    print("BRAINS SAVE OK")

if __name__ == "__main__":
    run()
