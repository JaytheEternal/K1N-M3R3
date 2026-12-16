# chem_world.py -- CH1 chemistry forces: gene packing, founder gains, preset columns, slope calibration.
# Plain Python + numpy, CPU only. Nothing prints unless --selftest is given.
import sys
import numpy as np
import field_cpu as fc
import world_cpu as wc


# ---------------------------------------------------------------- section 1: gene words

def words(F):
    """Number of 32-bit gene words per creature: (F + 3) // 4."""
    return (F + 3) // 4


def genome_words(F):
    """Chemistry genome words per creature: gains, then poison signs (reserved), then one glue word (reserved)."""
    return 2 * words(F) + 1


def pack(g):
    """Pack an int array (n, F) of -127..127 into np.uint32 words (n, words(F)), byte c%4 of word c//4."""
    g = np.asarray(g)
    F = g.shape[1]
    out = np.zeros((g.shape[0], words(F)), np.uint32)
    if g.size:
        if int(g.min()) < -127 or int(g.max()) > 127:
            raise ValueError("pack: gene values must be in -127..127")
        for c in range(F):
            w, sh = c // 4, 8 * (c % 4)
            out[:, w] |= (g[:, c].astype(np.uint32) & np.uint32(0xFF)) << np.uint32(sh)
    return out


def unpack(w, F):
    """Exact inverse of pack: np.uint32 words (n, words(F)) -> signed np.int32 gains (n, F)."""
    w = np.asarray(w)
    n = w.shape[0]
    out = np.zeros((n, F), np.int32)
    for c in range(F):
        word, sh = c // 4, 8 * (c % 4)
        b = ((w[:, word] >> np.uint32(sh)) & np.uint32(0xFF)).astype(np.int64)
        out[:, c] = np.where(b >= 128, b - 256, b).astype(np.int32)
    return out


# ---------------------------------------------------------------- section 2: founders

def founder_is_a(p):
    """Boolean array (p.n0,): True where the founder is type A."""
    preset = int(p.chem_preset)
    if preset == 2:
        return np.ones(int(p.n0), dtype=bool)
    if preset == 3:
        return np.zeros(int(p.n0), dtype=bool)
    return (np.arange(int(p.n0)) % 2) == 0


def founder_gains(p):
    """Founder gene gains, np.int32 (p.n0, p.F), from the chem preset held in p."""
    F = int(p.F)
    n0 = int(p.n0)
    g = np.zeros((n0, F), np.int64)
    if int(p.chem_preset) == 0:
        s = np.arange(n0)
        kinit = fc.step_key(int(p.seed), 2 ** 32 - 1)
        for c in range(2, F):
            g[:, c] = (wc.hash3(s, kinit, 1300 + c) % 255).astype(np.int64) - 127
    elif int(p.chem_preset) in (1, 2, 3):
        gain = np.int64(int(p.chem_preset_gain))
        g[:, 2] = np.where(founder_is_a(p), gain, -gain)
    return g.astype(np.int32)


def founder_genome(p):
    """Founder genome words, np.uint32 (p.n0, genome_words(p.F)); the reserved poison block is filled
    only when poison_f16 > 0 and chem_preset is 1, 2 or 3, otherwise it stays 0 (exactly as today);
    with tox_on, the poison block holds random founder tolerance in byte 3 instead."""
    out = np.zeros((int(p.n0), genome_words(int(p.F))), np.uint32)
    out[:, :words(int(p.F))] = pack(founder_gains(p))
    F, n0 = int(p.F), int(p.n0)
    if getattr(p, "poison_f16", 0) > 0 and int(p.chem_preset) in (1, 2, 3):
        s = np.zeros((n0, F), np.int64)
        is_a = founder_is_a(p)
        s[is_a, 3] = 127   # type A is sensitive to channel 3
        s[~is_a, 2] = 127  # type B is sensitive to channel 2
        out[:, words(F):2 * words(F)] = pack(s)
    if getattr(p, "tox_on", 0):   # spec SA M7: random founder tolerance 0..127 (byte 3 of the first poison word)
        kinit = fc.step_key(int(p.seed), 2 ** 32 - 1)
        s = np.zeros((n0, F), np.int64)
        s[:, 3] = (wc.hash3(np.arange(n0), kinit, 1400) % 128).astype(np.int64)
        out[:, words(F):2 * words(F)] = pack(s)
    return out


def apply_preset(parts, p):
    """Write the preset founder absorb/write columns of parts in place; no-op unless chem_preset in 1, 2, 3."""
    if int(p.chem_preset) not in (1, 2, 3):
        return
    F = int(p.F)
    n0 = int(p.n0)
    if n0 <= 0:
        return
    ROW_W = 7 + F
    cols = np.arange(n0)
    is_a = founder_is_a(p)
    # absorb rows 7..7+F-1: all 0, then ch0 = 65536 - 2*2048, ch2 (row 9) and ch3 (row 10) = 2048
    parts[7:7 + F, :n0] = np.uint32(0)
    parts[7, :n0] = np.uint32(65536 - 2 * 2048)
    parts[7 + 2, :n0] = np.uint32(2048)
    parts[7 + 3, :n0] = np.uint32(2048)
    # write rows 7+F..7+2F-1: all 0, then A founders ch2, B founders ch3
    parts[ROW_W:ROW_W + F, :n0] = np.uint32(0)
    parts[ROW_W + 2, cols[is_a]] = np.uint32(65536)
    parts[ROW_W + 3, cols[~is_a]] = np.uint32(65536)


# ---------------------------------------------------------------- section 3: slope sense

def rel_sense(d, here, scale, flr):
    """Sense of a slope: sign(d*scale) * (|d*scale| // (here + flr)) cut toward zero, clipped to -127..127."""
    n = np.asarray(d, np.int64) * np.int64(int(scale))
    den = np.maximum(np.asarray(here, np.int64) + np.int64(int(flr)), 1)
    q = np.clip(np.sign(n) * (np.abs(n) // den), -127, 127)
    if q.ndim == 0:
        return int(q)
    return q


# ---------------------------------------------------------------- section 4: calibration

def calib_stats(field, nbr, squares, tg16, G):
    """Calibration constants for the chemistry slope sense: CF, CS, sat, P, mru, k_low, k_mid, k_high, n."""
    f = np.asarray(field, np.int64)
    nbr = np.asarray(nbr, np.int64)
    HERE, D, H = [], [], []
    for sq in squares:
        sq = int(sq)
        for c in (2, 3):
            here = int(f[c, sq])
            HERE.append(here)
            du = int(f[c, int(nbr[sq, 0])]) - int(f[c, int(nbr[sq, 1])])
            dv = int(f[c, int(nbr[sq, 2])]) - int(f[c, int(nbr[sq, 3])])
            D.append(du)
            H.append(here)
            D.append(dv)
            H.append(here)
    n = len(D)
    CF = max(1, int(np.percentile(np.asarray(HERE, np.int64), 5)))
    dA = np.asarray(D, np.int64)
    hA = np.asarray(H, np.int64)
    nz = dA != 0
    if not bool(np.any(nz)):
        raise ValueError("calib_stats: every pooled slope sample is 0")
    ratio = 32.0 * (hA[nz] + CF) / np.abs(dA[nz]).astype(np.float64)
    CS = max(1, min(65535, int(np.round(float(np.median(ratio))))))
    ru = rel_sense(dA, hA, CS, CF)
    sat = float(np.count_nonzero(np.abs(ru) == 127)) / float(n)
    mru = int(np.median(np.abs(ru)))
    if mru == 0:
        raise ValueError("calib_stats: median |rel_sense| is 0")
    Ps = []
    for sq in squares:
        sq = int(sq)
        d0 = int(f[0, int(nbr[sq, 0])]) - int(f[0, int(nbr[sq, 1])])
        Ps.append(abs((d0 * int(int(tg16))) >> 21))
    P = float(np.median(np.asarray(Ps, np.int64)))
    k_mid = (int(P) * 65536) // (int(G) * mru)
    return dict(CF=CF, CS=CS, sat=sat, P=P, mru=mru, k_low=k_mid // 4, k_mid=k_mid, k_high=4 * k_mid, n=n)


# ---------------------------------------------------------------- section 5: self test

def _selftest():
    """Run every CH1 self test check, print one line per check; True only if all passed."""
    import types
    import globe_cpu as gc

    def rep(name, ok, detail=""):
        print("CHECK %s %s" % (name, "PASS" if ok else "FAIL " + detail))
        return bool(ok)

    res = []

    # a. pack/unpack round trip at every byte position of a two-word gene
    rng = np.random.default_rng(7)
    F = 8
    bad, detail = 0, ""
    for c in range(F):
        for v in range(-127, 128):
            row = rng.integers(-127, 128, F).astype(np.int32)
            row[c] = v
            got = unpack(pack(row.reshape(1, F))[0].reshape(1, words(F)), F)[0]
            if not np.array_equal(got, row):
                bad += 1
                if not detail:
                    detail = "channel %d value %d" % (c, v)
    res.append(rep("pack_unpack", bad == 0 and words(F) == 2, detail))

    # b. pack refuses 128 and -128
    ok, detail = True, ""
    for badv in (128, -128):
        try:
            pack(np.array([[badv]], np.int64))
            ok, detail = False, "pack accepted %d" % badv
        except ValueError:
            pass
    if ok:
        try:
            pack(np.array([[-127, 0, 127]], np.int64))
        except ValueError:
            ok, detail = False, "pack rejected -127 and 127"
    res.append(rep("pack_range", ok, detail))

    # c. founder_gains with chem_preset 0
    p0 = types.SimpleNamespace(n0=50, F=4, seed=3, chem_preset=0, chem_preset_gain=64)
    g1 = founder_gains(p0)
    ok = (g1.shape == (50, 4) and g1.dtype == np.int32 and not np.any(g1[:, 0]) and not np.any(g1[:, 1])
          and bool(np.all((g1[:, 2] >= -127) & (g1[:, 2] <= 127)))
          and bool(np.all((g1[:, 3] >= -127) & (g1[:, 3] <= 127)))
          and np.array_equal(g1, founder_gains(p0)))
    detail = "" if ok else "shape %s dtype %s" % (g1.shape, g1.dtype)
    if ok:
        p4 = types.SimpleNamespace(n0=50, F=4, seed=4, chem_preset=0, chem_preset_gain=64)
        if np.array_equal(g1, founder_gains(p4)):
            ok, detail = False, "seed 4 gave the same gains as seed 3"
    res.append(rep("founder_random", ok, detail))

    # d. founder_gains with chem_preset 1 and gain 64
    p1 = types.SimpleNamespace(n0=50, F=4, seed=3, chem_preset=1, chem_preset_gain=64)
    g = founder_gains(p1)
    want = np.zeros((50, 4), np.int64)
    want[:, 2] = np.where(np.arange(50) % 2 == 0, 64, -64)
    res.append(rep("founder_preset1", np.array_equal(g, want.astype(np.int32)),
                   "first ch2 %s" % g[:6, 2].tolist()))

    # e. apply_preset on the initial parts
    gp = gc.GlobeParams(N=16, F=4, n0=50, capacity=200, seed=3)
    before = gc.make_initial_parts(gp)
    parts = before.copy()
    apply_preset(parts, p1)
    a0, w0, w1 = parts[7:11, 0].tolist(), parts[11:15, 0].tolist(), parts[11:15, 1].tolist()
    ok = (a0 == [61440, 0, 2048, 2048] and w0 == [0, 0, 65536, 0]
          and w1 == [0, 0, 0, 65536] and np.array_equal(parts[:, 50], before[:, 50]))
    detail = "" if ok else "f0 %s / %s / %s" % (a0, w0, w1)
    res.append(rep("apply_preset", ok, detail))
    parts0 = before.copy()
    apply_preset(parts0, p0)
    res.append(rep("apply_preset_off", np.array_equal(parts0, before), "chem_preset 0 changed the parts"))

    # f. rel_sense cuts toward zero and clips at +-127
    got = (rel_sense(100, 0, 64, 1024), rel_sense(-100, 0, 64, 1024))
    big = (rel_sense(10 ** 9, 0, 64, 1024), rel_sense(-10 ** 9, 0, 64, 1024))
    ok = got == (6, -6) and big == (127, -127)
    res.append(rep("rel_sense", ok, "got %s and %s" % (got, big)))

    # g. calib_stats on a tiny hand world
    field = np.zeros((4, 5), np.uint32)
    field[0] = np.array([0, 1000, 0, 0, 0], np.uint32)
    field[2] = np.array([100, 300, 100, 200, 200], np.uint32)
    field[3] = np.array([50, 150, 50, 60, 100], np.uint32)
    nbr = np.array([[1, 2, 3, 4], [0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0]], np.uint32)
    want = dict(CF=52, CS=33, sat=0.0, P=15, mru=22, k_low=174, k_mid=698, k_high=2792, n=4)
    st = calib_stats(field, nbr, [0], 32768, 64)
    badk = [k for k in want if st[k] != want[k]]
    res.append(rep("calib_stats", not badk, "keys %s got %s" % (badk, [st[k] for k in badk])))
    flat = np.zeros((4, 5), np.uint32)
    try:
        calib_stats(flat, nbr, [0], 32768, 64)
        res.append(rep("calib_zero_slopes", False, "no ValueError for flat slopes"))
    except ValueError:
        res.append(rep("calib_zero_slopes", True))

    # h. genome_words: gains words, then poison signs, then one glue word
    gw4, gw8, gw5 = genome_words(4), genome_words(8), genome_words(5)
    res.append(rep("genome_words", gw4 == 3 and gw8 == 5 and gw5 == 5,
                   "got %s %s %s" % (gw4, gw8, gw5)))

    # i. founder_genome with chem_preset 0 (p0 from check c)
    fw0 = founder_genome(p0)
    pk0 = pack(founder_gains(p0))
    ok = (fw0.shape == (50, 3) and fw0.dtype == np.uint32
          and not bool(np.any(fw0[:, 1:])) and np.array_equal(fw0[:, 0], pk0[:, 0]))
    detail = "" if ok else "shape %s dtype %s" % (fw0.shape, fw0.dtype)
    res.append(rep("founder_genome_p0", ok, detail))

    # j. chem_preset 2: every founder A, gain[2] = +64, every write [0, 0, 65536, 0]
    p2 = types.SimpleNamespace(n0=50, F=4, seed=3, chem_preset=2, chem_preset_gain=64)
    g2 = founder_gains(p2)
    parts2 = before.copy()
    apply_preset(parts2, p2)
    ok = (bool(np.all(g2[:, 2] == 64)) and not bool(np.any(g2[:, [0, 1, 3]]))
          and all(parts2[11:15, s].tolist() == [0, 0, 65536, 0] for s in range(50)))
    res.append(rep("preset2", ok, "g2[:3] %s" % g2[:3].tolist()))

    # k. chem_preset 3: every founder B, gain[2] = -64, every write [0, 0, 0, 65536]
    p3 = types.SimpleNamespace(n0=50, F=4, seed=3, chem_preset=3, chem_preset_gain=64)
    g3 = founder_gains(p3)
    parts3 = before.copy()
    apply_preset(parts3, p3)
    ok = (bool(np.all(g3[:, 2] == -64)) and not bool(np.any(g3[:, [0, 1, 3]]))
          and all(parts3[11:15, s].tolist() == [0, 0, 0, 65536] for s in range(50)))
    for pp in (p1, p2, p3):
        pc = gc.make_initial_parts(gp).copy()
        apply_preset(pc, pp)
        if pc[7:11, 0].tolist() != [61440, 0, 2048, 2048]:
            ok = False
    res.append(rep("preset3", ok, "g3[:3] %s" % g3[:3].tolist()))

    # l. founder_is_a: preset 1 alternates, preset 2 all True, preset 3 all False
    a1, a2, a3 = founder_is_a(p1), founder_is_a(p2), founder_is_a(p3)
    ok = (a1[:4].tolist() == [True, False, True, False]
          and bool(np.all(a1 == (np.arange(50) % 2 == 0)))
          and bool(np.all(a2)) and bool(np.all(~a3)))
    res.append(rep("founder_is_a", ok,
                   "p1 %s p2 %s p3 %s" % (a1[:4].tolist(), bool(np.all(a2)), bool(np.all(a3)))))

    # m. founder_genome poison block: only with poison_f16 > 0 and a preset; A sensitive to ch3, B to ch2
    pz = types.SimpleNamespace(n0=50, F=4, seed=3, chem_preset=1, chem_preset_gain=64, poison_f16=4096)
    col = unpack(founder_genome(pz)[:, 1:2], 4)
    ok = (all(col[s].tolist() == [0, 0, 0, 127] for s in range(0, 50, 2))
          and all(col[s].tolist() == [0, 0, 127, 0] for s in range(1, 50, 2)))
    detail = "" if ok else "first four %s" % col[:4].tolist()
    res.append(rep("founder_poison", ok, detail))
    pz.poison_f16 = 0
    ok0 = not bool(np.any(founder_genome(pz)[:, 1:2]))
    res.append(rep("founder_poison_off", ok0, "poison_f16 0 left a nonzero poison column"))

    # n. founder_genome with tox_on: poison block holds random founder tolerance in byte 3
    pt = types.SimpleNamespace(n0=50, F=4, seed=3, chem_preset=0, chem_preset_gain=64,
                               poison_f16=0, tox_on=1)
    colt = unpack(founder_genome(pt)[:, 1:2], 4)
    okt = (bool(np.all(colt[:, 0:3] == 0)) and bool(np.all(colt[:, 3] >= 0) and np.all(colt[:, 3] <= 127))
           and len(np.unique(colt[:, 3])) > 10)
    pt.tox_on = 0
    okt = okt and not bool(np.any(founder_genome(pt)[:, 1:2]))
    res.append(rep("founder_tolerance", okt, "first four %s, distinct %d" % (colt[:4].tolist(),
                   len(np.unique(colt[:, 3])))))

    if all(res):
        print("CH SELFTEST OK")
    return all(res)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--selftest":
        sys.exit(0 if _selftest() else 1)
