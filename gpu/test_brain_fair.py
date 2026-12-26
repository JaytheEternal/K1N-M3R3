"""Proof for spec v0.6 F1 (size-fair wiring). Written from proofwork/spec-FAIR.txt only.
Run:  cd gpu && KIN_NO_GPU=1 python -B test_brain_fair.py"""
import os, sys, zlib, dataclasses, tempfile
import kin_tmp; kin_tmp.use()
import numpy as np
import brain
import globe_cpu as gc
import savegame

NO_GPU = os.environ.get("KIN_NO_GPU") == "1"
rng = np.random.default_rng(5)


def fail(tag, got, want):
    print("FAIL: %s got %r want %r" % (tag, got, want))
    sys.exit(1)


def expect(tag, got, want):
    if got != want:
        fail(tag, got, want)


def skip(n, name):
    print("SKIP: check%d %s (GPU)" % (n, name))


def ok(n, name):
    print("OK: check%d %s" % (n, name))


def plain_scale(v, f):
    """Spec section B with plain Python ints."""
    a = abs(int(v))
    s = (a * f + 128) >> 8
    return s if v > 0 else (-s if v < 0 else 0)


# ---------------------------------------------------------------- check 1
def check1():
    assert brain.I == 64 and brain.O == 8
    sig = float(np.sqrt((255 ** 2 - 1) / 12.0))
    if abs(brain.SIGMA - sig) > 1e-12 or abs(brain.SIGMA - 73.6115932898254) > 1e-9:
        fail("check1 SIGMA", brain.SIGMA, 73.6115932898254)
    table = {
        90: {4: 256, 8: 256, 16: 256, 32: 256, 40: 253, 48: 231, 64: 200, 72: 189, 96: 164, 128: 142},
        57: {4: 256, 8: 256, 16: 254, 32: 179, 40: 160, 48: 146, 64: 127, 72: 120, 96: 104, 128: 90},
        100: {48: 256, 64: 223, 72: 210, 96: 182, 128: 157},
        1: {4: 9, 16: 4, 64: 2, 128: 2},
    }
    for g, row in table.items():
        for H, want in row.items():
            expect("check1 fair_scale(%d,%d)" % (H, g), brain.fair_scale(H, g), want)
    for H in range(4, 129, 4):
        expect("check1 fair_scale(%d,200)" % H, brain.fair_scale(H, 200), 256)
        expect("check1 fair_scale(%d,0)" % H, brain.fair_scale(H, 0), 256)
    for bad in (-1, 201, 90.0):
        try:
            brain.fair_scale(64, bad)
        except AssertionError:
            continue
        fail("check1 no AssertionError for %r" % (bad,), "returned", "AssertionError")
    ok(1, "fair_scale table")


# ---------------------------------------------------------------- check 2
def crc_cpu(H, **kw):
    b = brain.CpuBrains(H, 300, 11, **kw)
    b.randomize(np.arange(0, 300, 3), 5)
    return zlib.crc32(np.ascontiguousarray(b.get_state()[0]).tobytes()) & 0xFFFFFFFF


WANT_CRC = {16: 0xce8da0a6, 64: 0xe3c171b3, 128: 0x88c46f80}


def check2():
    for H, want in WANT_CRC.items():
        expect("check2 cpu default H%d crc" % H, crc_cpu(H), want)
        expect("check2 cpu gain100=0 H%d crc" % H, crc_cpu(H, gain100=0), want)
    ok(2, "CPU crc default and gain100=0")
    on = crc_cpu(64, gain100=90)
    if on == WANT_CRC[64]:
        fail("check2 gain100=90 H64 crc", hex(on), "different from " + hex(WANT_CRC[64]))
    ok(2, "gain100=90 H64 crc differs")
    if NO_GPU:
        skip(2, "GpuBrains crc")
        return
    for H, want in WANT_CRC.items():
        g = brain.GpuBrains(H, 300, 11, per=0, gain100=0)
        g.randomize(np.arange(0, 300, 3), 5)
        got = zlib.crc32(np.ascontiguousarray(g.get_state()[0]).tobytes()) & 0xFFFFFFFF
        expect("check2 gpu H%d crc" % H, got, want)
    ok(2, "GpuBrains crc")


# ---------------------------------------------------------------- check 3
def check3():
    # worked examples of section B, with my own formula
    for f, v, want in [(200, 127, 99), (200, -127, -99), (200, 1, 1), (200, -2, -2),
                       (142, 127, 70), (142, 3, 2), (142, -3, -2),
                       (127, 1, 0), (127, -1, 0), (90, 2, 1), (256, 127, 127), (256, -127, -127),
                       (200, 0, 0)]:
        expect("check3 example f%d v%d" % (f, v), plain_scale(v, f), want)
    for v in range(-127, 128):
        expect("check3 f256 identity v%d" % v, plain_scale(v, 256), v)
        for f in (1, 90, 142, 200, 255, 256):
            expect("check3 symmetry f%d v%d" % (f, v), plain_scale(-v, f), -plain_scale(v, f))
    slots = np.arange(0, 300, 3)
    for H in (64, 128):
        lay = brain.layout(H)
        wi, wh, wo, bh, bw = lay["OFF_WIN"], lay["OFF_WHH"], lay["OFF_WOUT"], lay["OFF_BH"], lay["BW"]
        f = brain.fair_scale(H, 90)
        A = brain.CpuBrains(H, 300, 11, gain100=0)
        B = brain.CpuBrains(H, 300, 11, gain100=90)
        A.randomize(slots, 5)
        B.randomize(slots, 5)
        WA, HA = A.get_state()
        WB, HB = B.get_state()
        # vectorized, all randomized slots
        a8 = np.ascontiguousarray(WA[slots]).view(np.int8).astype(np.int64)
        b8 = np.ascontiguousarray(WB[slots]).view(np.int8).astype(np.int64)
        mid = slice(wh * 4, bh * 4)
        sc = np.sign(a8[:, mid]) * ((np.abs(a8[:, mid]) * f + 128) >> 8)
        if not np.array_equal(b8[:, mid], sc):
            fail("check3 H%d W_hh/W_out vectorized" % H, int((b8[:, mid] != sc).sum()), 0)
        if not np.array_equal(b8[:, :wh * 4], a8[:, :wh * 4]):
            fail("check3 H%d W_in changed" % H, "differs", "equal")
        if not np.array_equal(WB[slots][:, bh:bw], WA[slots][:, bh:bw]):
            fail("check3 H%d bias words changed" % H, "differs", "equal")
        if np.array_equal(WB[slots], WA[slots]):
            fail("check3 H%d B equals A" % H, "equal", "different")
        if np.any(HB[slots] != 0) or np.any(HA[slots] != 0):
            fail("check3 H%d HS rows nonzero" % H, "nonzero", 0)
        # not-randomized slots untouched (must match between A and B)
        other = np.setdiff1d(np.arange(300), slots)
        if not np.array_equal(WA[other], WB[other]):
            fail("check3 H%d unrandomized slots differ" % H, "differ", "equal")
        # plain-Python byte by byte for 4 slots
        for s in (int(slots[0]), int(slots[7]), int(slots[50]), int(slots[-1])):
            ra = WA[s].view(np.int8).tolist()
            rb = WB[s].view(np.int8).tolist()
            for k in range(len(ra)):
                w = k // 4
                want = plain_scale(ra[k], f) if wh <= w < bh else ra[k]
                if rb[k] != want:
                    fail("check3 H%d slot%d byte%d (word %d)" % (H, s, k, w), rb[k], want)
            for w in range(bh, bw):
                if int(WB[s, w]) != int(WA[s, w]):
                    fail("check3 H%d slot%d bias word %d" % (H, s, w), int(WB[s, w]), int(WA[s, w]))
        # the scaling really did something and stayed in range
        if int(np.abs(b8[:, mid]).max()) > 127 or int(np.abs(b8[:, mid]).sum()) >= int(np.abs(a8[:, mid]).sum()):
            fail("check3 H%d scaling effect" % H, "no shrink", "shrink")
        ok(3, "brute force H%d" % H)


# ---------------------------------------------------------------- check 4 (GPU)
def check4():
    if NO_GPU:
        skip(4, "GPU == CPU")
        return
    per, cap, seed, key = 50, 200, 7, 11   # brief said 40 = 5 blocks > 4 (Claude brief error); 50 = 4 blocks
    slots = np.arange(150)
    for g100 in (90, 57, 200):
        for H in (16, 64, 72, 96, 128):
            c = brain.CpuBrains(H, cap, seed, gain100=g100)
            g = brain.GpuBrains(H, cap, seed, per=per, gain100=g100)
            c.randomize(slots, key)
            g.randomize(slots, key)
            Wc, Wg = c.get_state()[0], g.get_state()[0]
            if not np.array_equal(Wc, Wg):
                fail("check4 g%d H%d W after randomize" % (g100, H), int((Wc != Wg).sum()), 0)
            for r in range(3):
                X = rng.integers(-127, 128, size=(150, brain.I)).astype(np.int32)
                X[:, : 8 + r] = rng.integers(0, 128, size=(150, 8 + r))   # asymmetric, rows differ
                oc = np.asarray(c.think(slots, X))
                og = np.asarray(g.think(slots, X))
                if not np.array_equal(oc, og):
                    fail("check4 g%d H%d round%d outputs" % (g100, H, r), int((oc != og).sum()), 0)
                hc, hg = c.get_state()[1], g.get_state()[1]
                if not np.array_equal(hc, hg):
                    fail("check4 g%d H%d round%d HS" % (g100, H, r), int((hc != hg).sum()), 0)
            if not np.array_equal(c.get_state()[0], g.get_state()[0]):
                fail("check4 g%d H%d W after think" % (g100, H), "differs", "equal")
            ok(4, "GPU==CPU gain %d H%d" % (g100, H))


# ---------------------------------------------------------------- check 5
def mean_radius(H, g100):
    b = brain.CpuBrains(H, 200, 13, gain100=g100)
    b.randomize(np.arange(200), 3)
    lay = brain.layout(H)
    W = b.get_state()[0]
    rs = []
    for s in range(200):
        M = W[s, lay["OFF_WHH"]:lay["OFF_WOUT"]].view(np.int8).reshape(H, H).astype(np.float64)
        rs.append(np.abs(np.linalg.eigvals(M)).max() / 512.0)
    return float(np.mean(rs))


def check5():
    for H in (64, 96, 128):
        m = mean_radius(H, 90)
        print("  measured mean radius gain100=90 H%d: %.4f" % (H, m))
        if not (0.88 <= m <= 1.02):
            fail("check5 H%d mean radius" % H, m, "0.88..1.02")
    m = mean_radius(128, 0)
    print("  measured mean radius gain100=0 H128: %.4f" % m)
    if not m > 1.5:
        fail("check5 H128 gain0 mean radius", m, "> 1.5")
    ok(5, "effect on loop gain")


# ---------------------------------------------------------------- check 6
def check6():
    q = gc.GlobeParams(N=32, F=4, n0=400, capacity=3000, seed=3, sun_total=4000.0,
                       brains=1, brain_H=64, brain_gain=90)
    c = gc.CpuGlobe(q)
    expect("check6 c.p.brain_gain", c.p.brain_gain, 90)
    ref = brain.CpuBrains(64, 3000, 3, gain100=90)
    ref.randomize(np.arange(400), gc.BRAIN_KEY)
    off = brain.CpuBrains(64, 3000, 3, gain100=0)
    off.randomize(np.arange(400), gc.BRAIN_KEY)
    Wc = c.brains.get_state()[0][:400]
    if not np.array_equal(Wc, ref.get_state()[0][:400]):
        fail("check6 CPU world brains vs gain100=90", "differs", "equal")
    if np.array_equal(Wc, off.get_state()[0][:400]):
        fail("check6 CPU world brains vs gain100=0", "equal", "different")
    ok(6, "CPU world brains")
    path = os.path.join(tempfile.mkdtemp(), "fair_test.save")
    savegame.save(c, path)
    w2, _hist = savegame.load(path, kind="cpu")
    expect("check6 loaded brain_gain", w2.p.brain_gain, 90)
    old = {f.name: getattr(q, f.name) for f in dataclasses.fields(q) if f.init}
    del old["brain_gain"]
    expect("check6 old settings brain_gain", gc.GlobeParams(**old).brain_gain, 0)
    ok(6, "save/load round trip and old settings")
    if NO_GPU:
        skip(6, "GpuGlobe brains")
        return
    import globe_gpu
    g = globe_gpu.GpuGlobe(q)
    if not np.array_equal(g.brains.get_state()[0][:400], Wc):
        fail("check6 GpuGlobe brains", "differs", "equal")
    ok(6, "GpuGlobe brains")


if __name__ == "__main__":
    check1()
    check2()
    check3()
    check4()
    check5()
    check6()
    print("BRAIN FAIR CPU PART OK" if NO_GPU else "BRAIN FAIR OK")
