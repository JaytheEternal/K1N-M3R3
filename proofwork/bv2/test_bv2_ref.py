import sys
import numpy as np
import brain
import brain_v2_ref as v2

M = 0xFFFFFFFF
REFLEX = set((1, 2) + tuple(range(4, 20)))   # spec BV2 v2 V2 (job BV2-REF2): informative rows 1-2, 4-19

def ok(name, cond, msg):
    if not cond:
        raise AssertionError("%s: FAIL %s" % (name, msg))
    print("%s: PASS" % name)

def run(fn):
    try:
        fn()
        return True
    except Exception as e:
        print("FAIL: %s" % e)
        return False

def P1():
    for H in (16, 32, 64):
        for rnd in (0, 1):
            cpu = brain.CpuBrains(H, 257, 23, gain100=0, rnd=rnd)
            cpu.randomize(np.arange(257), 9)
            v = v2.from_today(cpu.W, H, rnd)
            tag = "H%d rnd%d" % (H, rnd)
            ok("P1 I", v.I == 64, tag)
            ok("P1 wr0", bool(np.all(v.wr == 0)), tag)
            ok("P1 wout8", bool(np.all(v.wout[:, :, 8:] == 0)), tag)
            ok("P1 bo8", bool(np.all(v.bo[:, 8:] == 0)), tag)
            rng = np.random.default_rng(31)
            for step in range(7):
                X = rng.integers(-127, 128, (257, 64))
                o1 = cpu.think(np.arange(257), X)
                o2 = v.think(np.arange(257), X)
                eq = np.array_equal(o1[:, :8], o2[:, 0:8])
                ok("P1 out H%d rnd%d s%d" % (H, rnd, step), eq,
                   "diff at %s" % (np.nonzero(o1[:, :8] != o2[:, 0:8]),))
            hseq = np.array_equal(cpu.HS, v.HS)
            ok("P1 HS H%d rnd%d" % (H, rnd), hseq, "HS mismatch")

def P2():
    for rnd in (0, 1):
        b = v2.V2Brains(150, I=32, H=16, rnd=rnd, leak=3, rmul=2)
        b.randomize(np.arange(150), 4)
        w = b.widen(64)
        ok("P2 wI rnd%d" % rnd, w.I == 64, "widen I")
        ok("P2 wwin rnd%d" % rnd, bool(np.all(w.win[:, 32:] == 0)), "win 32:")
        ok("P2 wwr rnd%d" % rnd, bool(np.all(w.wr[:, 32:] == 0)), "wr 32:")
        ok("P2 wwinlo rnd%d" % rnd, np.array_equal(w.win[:, :32], b.win), "win lo")
        rng = np.random.default_rng(7 + rnd)
        X64 = rng.integers(-127, 128, (150, 64))
        nz = bool(np.any(X64[:, 32:] != 0))
        ok("P2 X64 nonzero rnd%d" % rnd, nz, "rows 32-63 all zero")
        for step in range(6):
            X64 = rng.integers(-127, 128, (150, 64))
            o1 = w.think(np.arange(150), X64)
            o2 = b.think(np.arange(150), X64[:, :32])
            eq = np.array_equal(o1, o2)
            ok("P2 think rnd%d s%d" % (rnd, step), eq, "outputs differ")
        hseq = np.array_equal(w.HS, b.HS)
        ok("P2 HS rnd%d" % rnd, hseq, "HS mismatch")

def P3():
    for K in (0, 1, 2):
        b = v2.V2Brains(1, I=32, H=16, rnd=1, rmul=K)
        b.win[0, 1, 0] = 64
        b.wout[0, 0, 0] = 100
        b.wr[0, 1, 0] = 64
        X = np.zeros((1, 32), dtype=np.int32)
        X[0, 1] = 32
        out = b.think(np.arange(1), X)
        o = out[0, 0]
        ok("P3 out0 K%d" % K, int(o) == K * 4 + 1, "got %d want %d" % (o, K * 4 + 1))
        rest = bool(np.all(out[0, 1:] == 0))
        ok("P3 rest K%d" % K, rest, "outputs 1-15 nonzero")
        ok("P3 HS K%d" % K, int(b.HS[0, 0]) == 4, "HS=%d" % b.HS[0, 0])
    b = v2.V2Brains(1, I=32, H=16, rnd=0, rmul=1)
    b.win[0, 1, 0] = 64
    b.wout[0, 0, 0] = 100
    b.wr[0, 1, 0] = 64
    X = np.zeros((1, 32), dtype=np.int32)
    X[0, 1] = 32
    out = b.think(np.arange(1), X)
    ok("P3 rnd0 K1", int(out[0, 0]) == 4, "got %d" % out[0, 0])

def P4():
    b = v2.V2Brains(2, I=32, H=16, rnd=1)
    b.win[0] = 127
    b.wout[0] = 127
    X = np.full((2, 32), 127, dtype=np.int32)
    b.think(np.arange(2), X)
    hid = b.last_sat["hidden"]
    o7 = b.last_sat["out07"]
    ok("P4 hidden", abs(float(hid) - 0.5) < 1e-9, "hidden=%r" % hid)
    ok("P4 out07", abs(float(o7) - 0.5) < 1e-9, "out07=%r" % o7)
    b = v2.V2Brains(1, I=32, H=16, rnd=1)
    b.bh[0, 0:4] = 127 * 512
    X = np.zeros((1, 32), dtype=np.int32)
    b.think(np.arange(1), X)
    hid = b.last_sat["hidden"]
    o7 = b.last_sat["out07"]
    ok("P4b hidden", abs(float(hid) - 0.25) < 1e-9, "hidden=%r" % hid)
    ok("P4b out07", abs(float(o7) - 0.0) < 1e-9, "out07=%r" % o7)

def P5():
    n, I, H = 4096, 32, 16
    exp = {
        (1, 1): (0, 1, 0.5019), (1, 2): (-1, 2, 0.5057), (1, 3): (-3, 4, 0.5133),
        (0, 1): (-1, 0, -0.4942), (0, 2): (-3, 0, -1.4709), (0, 3): (-7, 0, -3.3783),
    }
    for rnd in (1, 0):
        for leak in (1, 2, 3):
            b = v2.V2Brains(n, I=I, H=H, rnd=rnd, leak=leak)
            k = np.arange(n * H, dtype=np.int64)
            b.HS.reshape(-1)[:] = (k % 255) - 127
            A = ((k // 255) % 255) - 127
            b.bh.reshape(-1)[:] = (A * 512).astype(np.int32)
            X = np.zeros((n, I), dtype=np.int32)
            slots = np.arange(n)
            for _ in range(64):
                b.think(slots, X)
            e = (b.HS.reshape(-1).astype(np.int64) - A).astype(np.float64)
            got = (int(e.min()), int(e.max()), round(float(e.mean()), 4))
            want = exp[(rnd, leak)]
            ok("P5 rnd%d leak%d" % (rnd, leak), got == want,
               "got %s want %s" % (got, want))
    b = v2.V2Brains(n, I=I, H=H, rnd=1, leak=0)
    k = np.arange(n * H, dtype=np.int64)
    b.HS.reshape(-1)[:] = (k % 255) - 127
    A = ((k // 255) % 255) - 127
    b.bh.reshape(-1)[:] = (A * 512).astype(np.int32)
    X = np.zeros((n, I), dtype=np.int32)
    b.think(np.arange(n), X)
    e = b.HS.reshape(-1).astype(np.int64) - A
    ok("P5 leak0", bool(np.all(e == 0)), "leak0 nonzero")

def P6():
    ok("P6 SALTS", v2.SALTS == dict(found=0xF0D50000, mut=0x6D750000,
       jump=0x4A4D0000, leak=0x1EA40000), "SALTS table")
    ok("P6 salt1", v2.salt("found", "win") == 0xF0D50000, "found win")
    ok("P6 salt2", v2.salt("mut", "wr") == 0x6D750003, "mut wr")
    ok("P6 salt3", v2.salt("jump", "bo") == 0x4A4D0005, "jump bo")
    ok("P6 salt4", v2.salt("leak", "bh") == 0x1EA40004, "leak bh")
    vals = set()
    for kind in ("found", "mut", "jump", "leak"):
        for blk in v2.BLOCKS:
            vals.add(v2.salt(kind, blk))
    ok("P6 distinct", len(vals) == 24, "got %d" % len(vals))
    b = v2.V2Brains(4, I=32, H=16, seed=1)
    b.randomize(np.arange(4), 5)
    snap = b.win[3].copy()
    idx = np.arange(512, dtype=np.uint64)
    h = brain.hash3((1 ^ 5 ^ 0xF0D50000) & M, np.uint64(3), idx)
    expw = ((h % 255).astype(np.int64) - 127).reshape(32, 16).astype(np.int8)
    ok("P6 win3", np.array_equal(b.win[3], expw), "win3")
    hb = brain.hash3((1 ^ 5 ^ 0xF0D50004) & M, np.uint64(3), np.arange(16, dtype=np.uint64))
    expb = ((hb % 129).astype(np.int64) - 64).astype(np.int32)
    ok("P6 bh3", np.array_equal(b.bh[3], expb), "bh3")
    hr = brain.hash3((1 ^ 5 ^ 0xF0D50003) & M, np.uint64(3), np.arange(256, dtype=np.uint64))
    wrx = ((hr % 129).astype(np.int64) - 64).reshape(32, 8).astype(np.int8)
    for r in range(32):
        if r not in REFLEX:
            wrx[r] = 0
    ok("P6 wr3", np.array_equal(b.wr[3], wrx.astype(np.int8)), "wr3")
    b.randomize(np.arange(4), 5)
    ok("P6 again", np.array_equal(b.win[3], snap), "same call differs")
    b.randomize(np.arange(4), 6)
    ok("P6 key6", not np.array_equal(b.win[3], snap), "key6 same")
    P6b()

def P6b():
    b2 = v2.V2Brains(2, I=32, H=16)
    b2.randomize([0], 5)
    w0 = b2.win[0].copy()
    b2.copy_mutate([1], [0], 9, rate16=6554, size=3)
    idx = np.arange(512, dtype=np.uint64)
    h = brain.hash3((9 ^ 0x6D750000) & M, np.uint64(1), idx)
    hit = ((h & np.uint64(0xFFFF)) < np.uint64(6554)).reshape(32, 16)
    d = (((h >> np.uint64(16)) % np.uint64(7)).astype(np.int64) - 3).reshape(32, 16)
    exp = np.clip(w0.astype(np.int32) + d.astype(np.int32), -127, 127).astype(np.int8)
    exp = np.where(hit, exp, w0)
    ok("P6b win", np.array_equal(b2.win[1], exp), "win formula")
    hb = brain.hash3((9 ^ 0x6D750004) & M, np.uint64(1), np.arange(16, dtype=np.uint64))
    hitb = (hb & np.uint64(0xFFFF)) < np.uint64(6554)
    db = ((hb >> np.uint64(16)) % np.uint64(7)).astype(np.int64) - 3
    expb = np.clip(b2.bh[0].astype(np.int64) + db, -32767, 32767).astype(np.int32)
    expb[~hitb] = b2.bh[0][~hitb]
    ok("P6b bh", np.array_equal(b2.bh[1], expb), "bh formula")
    ok("P6b HS", bool(np.all(b2.HS[1] == 0)), "HS[1] nonzero")
    b3 = v2.V2Brains(2, I=32, H=16)
    b3.randomize([0], 5)
    w0 = b3.win[0].copy()
    b3.copy_mutate([1], [0], 9, rate16=0, jump16=6554, jump=32)
    g = brain.hash3((9 ^ 0x4A4D0000) & M, np.uint64(1), idx)
    hj = ((g & np.uint64(0xFFFF)) < np.uint64(6554)).reshape(32, 16)
    dj = (((g >> np.uint64(16)) % np.uint64(65)).astype(np.int64) - 32).reshape(32, 16)
    expj = np.clip(w0.astype(np.int32) + dj.astype(np.int32), -127, 127).astype(np.int8)
    expj = np.where(hj, expj, w0)
    ok("P6b jump", np.array_equal(b3.win[1], expj), "jump formula")

def P7():
    n = 500
    b = v2.V2Brains(n, I=32, H=16)
    b.randomize(np.arange(n), 7)
    wr_ref = b.wr.copy()
    for k in range(20):
        b.copy_mutate(np.arange(n), np.arange(n), 100 + k, rate16=6554,
                      size=4, jump16=6554, jump=32)
    zer = []
    for r in range(32):
        if r not in REFLEX:
            if not bool(np.all(b.wr[:, r] == 0)):
                zer.append(r)
    ok("P7 zero rows", len(zer) == 0, "rows %s" % zer)
    ch = np.any(b.wr != wr_ref, axis=2)
    reflex_changed = 0
    for r in sorted(REFLEX):
        reflex_changed += int(np.any(ch[:, r]))
    ok("P7 changed", reflex_changed > 0, "no reflex-row weight changed")

def P8():
    want = {(32, 16): 1312, (32, 32): 2864, (32, 64): 7504,
            (64, 16): 2080, (64, 32): 4144, (64, 64): 9808}
    for (I, H), n in want.items():
        got = v2.numbers(I, H)
        ok("P8 %d,%d" % (I, H), int(got) == n, "got %d want %d" % (got, n))
    b = v2.V2Brains(3, I=64, H=16)
    ok("P8 win", b.win.shape == (3, 64, 16), str(b.win.shape))
    ok("P8 whh", b.whh.shape == (3, 16, 16), str(b.whh.shape))
    ok("P8 wout", b.wout.shape == (3, 16, 16), str(b.wout.shape))
    ok("P8 wr", b.wr.shape == (3, 64, 8), str(b.wr.shape))
    ok("P8 bh", b.bh.shape == (3, 16), str(b.bh.shape))
    ok("P8 bo", b.bo.shape == (3, 16), str(b.bo.shape))
    ok("P8 HS", b.HS.shape == (3, 16), str(b.HS.shape))

def P9():
    c1 = v2.V2Brains(100, I=32, H=16)
    c1.randomize(np.arange(100), 11)
    c2 = c1.subset(np.arange(100))
    rng = np.random.default_rng(5)
    c2.wout[:, :, 8:] = rng.integers(-127, 128, (100, 16, 8))
    c2.bo[:, 8:] = rng.integers(-127, 128, (100, 8))
    rng = np.random.default_rng(13)
    for step in range(3):
        X = rng.integers(-127, 128, (100, 32))
        o1 = c1.think(np.arange(100), X)
        o2 = c2.think(np.arange(100), X)
        eqo = np.array_equal(o1[:, :8], o2[:, 0:8])
        ok("P9 out s%d" % step, eqo, "outputs 0-7 differ")
        eqh = np.array_equal(c1.HS, c2.HS)
        ok("P9 HS s%d" % step, eqh, "HS differ")

def P10():
    n = 2000
    def snap_of(b):
        s = v2.V2Brains(n, I=32, H=32)
        for nm in ("win", "whh", "wout", "wr", "bh", "bo", "HS"):
            getattr(s, nm)[:] = getattr(b, nm)
        return s
    def share(b, snap):
        tot = 0
        ch = 0
        for name in ("win", "whh", "wout", "wr"):
            a = getattr(b, name)
            s = getattr(snap, name)
            tot += a.size
            ch += int(np.count_nonzero(a != s))
        return ch / tot
    b = v2.V2Brains(n, I=32, H=32)
    b.randomize(np.arange(n), 21)
    snap = snap_of(b)
    b.copy_mutate(np.arange(n), np.arange(n), 31, rate16=655, size=4)
    s1 = share(b, snap)
    ok("P10 mut", 0.006 <= s1 <= 0.012, "share=%.5f" % s1)
    b = v2.V2Brains(n, I=32, H=32)
    b.randomize(np.arange(n), 21)
    snap = snap_of(b)
    b.copy_mutate(np.arange(n), np.arange(n), 31, rate16=655, size=4,
                  jump16=655, jump=32)
    s2 = share(b, snap)
    ok("P10 jump", 0.014 <= s2 <= 0.024, "share=%.5f" % s2)

def main():
    fns = [("P1", P1), ("P2", P2), ("P3", P3), ("P4", P4), ("P5", P5),
           ("P6", P6), ("P7", P7), ("P8", P8), ("P9", P9), ("P10", P10)]
    all_ok = True
    for name, fn in fns:
        r = run(fn)
        all_ok = all_ok and r
    if all_ok:
        print("BV2 PROOF OK")
    else:
        sys.exit(1)

if __name__ == "__main__":
    main()
