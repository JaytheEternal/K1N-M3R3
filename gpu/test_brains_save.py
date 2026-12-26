import sys
import os
import tempfile
import kin_tmp; kin_tmp.use()
import numpy as np
import brain
import savegame
import globe_cpu as gc

CAP = 60000
TMP = tempfile.mkdtemp()
BASE_KEYS = set(["field", "format", "history", "parts", "settings", "t"])
KW = dict(N=16, F=4, n0=300, capacity=CAP, seed=5, sun_total=6000.0, brain_H=16)


def fail(msg):
    print("FAIL: " + str(msg))
    sys.exit(1)


def ok(msg):
    print("OK: " + str(msg))


def pth(name):
    return os.path.join(TMP, name)


def same(a, b):
    a = np.asarray(a)
    b = np.asarray(b)
    return a.shape == b.shape and bool(np.all(a == b))


def oid(o):
    return np.asarray(o, dtype=np.int64)


def expect_ve(fn, what):
    try:
        fn()
    except ValueError:
        return
    except Exception as e:
        fail(what + " raised " + repr(e) + " (expected ValueError)")
    fail(what + " did not raise ValueError")


def main():
    # ---- Check 1: pack/unpack round trip (ROWS_CHUNK=1000) ----
    brain.ROWS_CHUNK = 1000
    BW = int(brain.layout(16)["BW"])
    rng = np.random.RandomState(0)
    for n in (0, 1, 5):
        W = rng.randint(0, 2 ** 32, size=(n, BW), dtype=np.uint32)
        order, data = brain.pack_rows(W)
        if sorted(list(order)) != list(range(n)):
            fail("check1 n=%d order not a permutation" % n)
        W2 = brain.unpack_rows(data, n, BW)
        if not same(W2, W[oid(order)]):
            fail("check1 n=%d round-trip mismatch" % n)
    n = 2500
    base = rng.randint(0, 2 ** 32, size=(3, BW), dtype=np.uint32)
    pick = rng.randint(0, 3, size=n)
    Wf = base[pick].copy()
    row_bytes = BW * 4
    n_change = max(1, row_bytes // 100)
    for i in range(n):
        flat = Wf[i].view(np.uint8)
        pos = rng.randint(0, row_bytes, size=n_change)
        delta = rng.randint(1, 5, size=n_change).astype(np.uint8)
        flat[pos] += delta
    order, data = brain.pack_rows(Wf)
    if sorted(list(order)) != list(range(n)):
        fail("check1 family order not a permutation")
    if len(data) >= int(0.25 * Wf.nbytes):
        fail("check1 family data not compressed (len=%d)" % len(data))
    W2 = brain.unpack_rows(data, n, BW)
    if not same(W2, Wf[oid(order)]):
        fail("check1 family round-trip mismatch")
    ok("check1 pack/unpack round-trip + compression")

    # ---- Check 2: damaged data ----
    dlen = len(data)
    expect_ve(lambda: brain.unpack_rows(data[:dlen // 2], n, BW), "check2 cut-short")
    expect_ve(lambda: brain.unpack_rows(data + b"\x00", n, BW), "check2 too-long")
    mut = bytearray(data)
    mut[dlen // 2] ^= 1
    try:
        W3 = brain.unpack_rows(bytes(mut), n, BW)
        if same(W3, Wf[oid(order)]):
            fail("check2 middle-byte corruption not detected")
    except ValueError:
        pass
    ok("check2 damaged data detection")

    # ---- Check 3: GPU == CPU, get_rows / load_rows ----
    brain.ROWS_CHUNK = 100
    cap = 900
    seed = 7
    cpu = brain.CpuBrains(16, cap, seed)
    gpu = brain.GpuBrains(16, cap, seed, per=300)
    allslots = np.arange(cap)
    key = 1234567
    cpu.randomize(allslots, key)
    gpu.randomize(allslots, key)
    Wcs, HSs = cpu.get_state()
    if (Wcs == 0).all():
        fail("check3 randomize produced all-zero W")
    rng = np.random.RandomState(3)
    shuf = np.arange(0, cap, 3)
    rng.shuffle(shuf)
    Wc, HSc = cpu.get_rows(shuf)
    Wg, HSp = gpu.get_rows(shuf)
    if not same(Wc, Wg):
        fail("check3 get_rows W differs GPU vs CPU")
    if not same(HSc, HSp):
        fail("check3 get_rows HS differs GPU vs CPU")
    Wcs2, HSs2 = cpu.get_state()
    if not same(Wc, Wcs2[shuf]):
        fail("check3 get_rows W != get_state rows")
    if not same(HSc, HSs2[shuf]):
        fail("check3 get_rows HS != get_state rows")
    rng2 = np.random.RandomState(4)
    ls = np.arange(0, cap, 5)
    WL = rng2.randint(0, 2 ** 32, size=(len(ls), BW), dtype=np.uint32)
    HSL = rng2.randint(-127, 128, size=(len(ls), 16)).astype(np.int32)
    cpu.load_rows(ls, WL, HSL)
    gpu.load_rows(ls, WL, HSL)
    Wc2, HS2c = cpu.get_state()
    Wg2, HS2g = gpu.get_state()
    if not same(Wc2, Wg2):
        fail("check3 load_rows W state differs GPU vs CPU")
    if not same(HS2c, HS2g):
        fail("check3 load_rows HS state differs GPU vs CPU")
    if not same(Wc2[ls], WL):
        fail("check3 listed W slots not loaded")
    if not same(HS2c[ls], HSL):
        fail("check3 listed HS slots not loaded")
    mask = np.ones(cap, dtype=bool)
    mask[ls] = False
    if (Wc2[mask] != 0).any():
        fail("check3 non-listed W slots not zeroed")
    if (HS2c[mask] != 0).any():
        fail("check3 non-listed HS slots not zeroed")
    ok("check3 GPU == CPU get_rows/load_rows")

    # ---- Check 4: brains-off save -> format 1 ----
    brain.ROWS_CHUNK = 16384
    w4 = savegame.make("gpu", gc.GlobeParams(brains=0, **KW))
    for _ in range(5):
        w4.step()
    path4 = pth("no_brain.kin")
    savegame.save(w4, path4)
    z4 = np.load(path4)
    if int(z4["format"]) != 1:
        fail("check4 brains-off format != 1")
    if set(z4.files) != BASE_KEYS | set(["fam"]):   # spec LS1 F2: GPU saves add the family IDs
        fail("check4 brains-off keys wrong: " + str(sorted(z4.files)))
    z4.close()
    ok("check4 brains-off save (format 1, exact keys)")

    # ---- Check 5: exact continue WITH brains (ROWS_CHUNK back to 16384) ----
    brain.ROWS_CHUNK = 16384
    for kind in ("gpu", "cpu"):
        A = savegame.make(kind, gc.GlobeParams(brains=1, **KW))
        for _ in range(40):
            A.step()
        B = savegame.make(kind, gc.GlobeParams(brains=1, **KW))
        for _ in range(10):
            B.step()
        path5 = pth("world_" + kind + ".kin")
        savegame.save(B, path5)
        z5 = np.load(path5)
        if int(z5["format"]) != 2:
            fail("check5 %s save format != 2" % kind)
        if set(z5.files) != BASE_KEYS | set(["bslots", "bpack", "bmem"]) | (set(["fam"]) if kind == "gpu" else set()):
            fail("check5 %s save keys wrong: " % kind + str(sorted(z5.files)))
        z5.close()
        livB = np.flatnonzero(B.get_parts()[gc.ROW_ALIVE] == 1)
        if len(livB) >= CAP:
            fail("test world is full")
        for kind2 in ("gpu", "cpu"):
            L, _hist = savegame.load(path5, kind2)
            for _ in range(30):
                L.step()
            if L.t != A.t:
                fail("check5 t mismatch %s->%s" % (kind, kind2))
            if not same(L.get_parts(), A.get_parts()):
                fail("check5 parts mismatch %s->%s" % (kind, kind2))
            if not same(L.get_field(), A.get_field()):
                fail("check5 field mismatch %s->%s" % (kind, kind2))
            livA = np.flatnonzero(A.get_parts()[gc.ROW_ALIVE] == 1)
            livL = np.flatnonzero(L.get_parts()[gc.ROW_ALIVE] == 1)
            if not same(livA, livL):
                fail("check5 living slots mismatch %s->%s" % (kind, kind2))
            Wa, Ha = A.brains.get_rows(livA)
            Wl, Hl = L.brains.get_rows(livL)
            if not same(Wa, Wl):
                fail("check5 brains W mismatch %s->%s" % (kind, kind2))
            if not same(Ha, Hl):
                fail("check5 brains HS mismatch %s->%s" % (kind, kind2))
    ok("check5 exact continue WITH brains")

    # ---- Check 6: refusals ----
    brain.ROWS_CHUNK = 16384
    W6 = savegame.make("gpu", gc.GlobeParams(brains=1, **KW))
    for _ in range(10):
        W6.step()
    path6 = pth("refuse.kin")
    savegame.save(W6, path6)
    living = np.flatnonzero(W6.get_parts()[gc.ROW_ALIVE] == 1)
    lset = set(living.tolist())
    z6 = np.load(path6)
    base_d = dict()
    for k in z6.files:
        base_d[k] = np.array(z6[k])
    # (a) drop brain keys, claim format 1
    da = dict(base_d)
    for k in ("bslots", "bpack", "bmem"):
        del da[k]
    da["format"] = np.array(1)
    pa = pth("refuse_a.kin")
    with open(pa, "wb") as fh:
        np.savez_compressed(fh, **da)
    expect_ve(lambda: savegame.load(pa, "gpu"), "check6a")
    # (b) one bslots entry -> a non-living slot
    for s in range(CAP):
        if s not in lset:
            bad = s
            break
    db = dict(base_d)
    bs = np.array(z6["bslots"])
    bs[0] = bad
    db["bslots"] = bs
    pb = pth("refuse_b.kin")
    with open(pb, "wb") as fh:
        np.savez_compressed(fh, **db)
    expect_ve(lambda: savegame.load(pb, "gpu"), "check6b")
    z6.close()
    ok("check6 refusals")

    print("BRAINS SAVE OK")


try:
    main()
except SystemExit:
    raise
except Exception as e:
    import traceback
    traceback.print_exc()
    print("FAIL: unexpected error: " + repr(e))
    sys.exit(1)
