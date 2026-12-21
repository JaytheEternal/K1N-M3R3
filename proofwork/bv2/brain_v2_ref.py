# brain_v2_ref.py -- brain v2 INTEGER ANSWER KEY (spec BV2, job BV2-REF, Track B CPU prototype).
# numpy only, CPU only. brain.py is TODAY's brain: import it, never edit it.
# v2: I in (32, 64), H in (16, 32, 64); O = 16 outputs (0..7 are today's 8, 8..15 are the new ones);
# R = 8 reflex slots; only the REFLEX_ROWS rows of W_r may be non-zero.
#   python -B brain_v2_ref.py --selftest      (prints BV2 REF SELFTEST OK)

import argparse

import numpy as np

import brain

M = 0xFFFFFFFF
SHIFT = 9
O = 16
R = 8
REFLEX_ROWS = (1, 2) + tuple(range(4, 20))   # spec BV2 v2 V2: informative rows 1-2, 4-19; rows 0, 3, 20+ stay 0
BLOCKS = ('win', 'whh', 'wout', 'wr', 'bh', 'bo')
SALTS = dict(found=0xF0D50000, mut=0x6D750000, jump=0x4A4D0000, leak=0x1EA40000)  # leak: reserved, unused now
LIVE_ROWS = 20        # spec BV2 v2 V4: input rows 0..19 carry an input; W_in rows 20+ (reserved) see input 0
TESTED = 2816         # the tested I32 H32 int8 count: per birth = (rate16 * TESTED + 32768) >> 16 (655 -> 28)
BSALTS = dict(pick=0x42500000, step=0x42530000, jpick=0x424A0000, jstep=0x424B0000)   # W8: per-birth draws


def birth_count(rate16):
    """spec BV2 v2 V4: FIXED draws per birth (not Binomial), pinned to the tested I32 H32 rule: 655 -> 28."""
    return (int(rate16) * TESTED + 32768) >> 16


def pool_size(I, H):
    """spec V4 POOL: W_in (I*H) + W_hh (H*H) + W_out (H*O) + W_r on REFLEX_ROWS only. I32 H32 -> 2704."""
    return I * H + H * H + H * O + len([r for r in REFLEX_ROWS if r < I]) * R


def salt(kind, block):
    return SALTS[kind] + BLOCKS.index(block)        # e.g. salt('jump', 'bo') == 0x4A4D0005


def numbers(I, H):
    return I * H + H * H + H * O + I * R + H + O    # I 32 H 32 -> 2864; I 64 H 32 -> 4144


class V2Brains:
    def __init__(self, n, I=32, H=32, seed=1, rnd=1, leak=0, rmul=0, gain100=0, r0=64, mut='weight'):
        assert I in (32, 64), "v2 I must be 32 or 64"
        assert mut in ('weight', 'birth'), "v2 mut must be weight or birth"
        assert H in (16, 32, 64), "v2 H must be 16, 32 or 64"
        assert rnd in (0, 1), "v2 rnd must be 0 (floor) or 1 (round to nearest)"
        assert 0 <= leak <= 7, "v2 leak must be 0..7"
        assert rmul >= 0, "v2 rmul must be >= 0"
        assert 1 <= r0 <= 127, "v2 r0 must be 1..127"
        self.n, self.I, self.H = int(n), int(I), int(H)
        self.seed, self.rnd = int(seed) & M, int(rnd)
        self.leak, self.rmul = int(leak), int(rmul)
        self.gain100, self.r0 = int(gain100), int(r0)
        self.fair = brain.fair_scale(H, gain100)
        self.win = np.zeros((self.n, self.I, self.H), np.int8)
        self.whh = np.zeros((self.n, self.H, self.H), np.int8)
        self.wout = np.zeros((self.n, self.H, O), np.int8)
        self.wr = np.zeros((self.n, self.I, R), np.int8)
        self.bh = np.zeros((self.n, self.H), np.int32)
        self.bo = np.zeros((self.n, O), np.int32)
        self.HS = np.zeros((self.n, self.H), np.int32)    # the memory
        self.last_sat = dict(hidden=0.0, out07=0.0)
        self.mut = mut
        self.last_mut = dict(draws=0.0, live=0.0)

    def randomize(self, slots, key):
        """Random founders, in chunks of 256 slots. Per block: s = the slot numbers as a uint64 column,
        idx = the numbers of that block per brain (row-major) as a row; h = hash3(seed^key^salt, s, idx)."""
        slots = np.asarray(slots, np.int64)
        for a in range(0, slots.size, 256):
            ss = slots[a:a + 256]
            m = ss.size
            s = ss.astype(np.uint64)[:, None]
            base = (self.seed ^ key) & M
            idx = np.arange(self.I * self.H, dtype=np.uint64)[None, :]      # row-major: i * H + h
            h = brain.hash3((base ^ salt('found', 'win')) & M, s, idx)
            self.win[ss] = ((h % np.uint64(255)).astype(np.int64) - 127).reshape(m, self.I, self.H).astype(np.int8)
            # whh and wout only: size-fair wiring scale (self.fair is 256 when gain100 is 0)
            for name, shp in (('whh', (self.H, self.H)), ('wout', (self.H, O))):
                idx = np.arange(shp[0] * shp[1], dtype=np.uint64)[None, :]
                h = brain.hash3((base ^ salt('found', name)) & M, s, idx)
                v = ((h % np.uint64(255)).astype(np.int64) - 127)
                v = np.sign(v) * ((np.abs(v) * self.fair + 128) >> 8)
                getattr(self, name)[ss] = v.reshape(m, shp[0], shp[1]).astype(np.int8)
            # wr: bigger steps around 0; every row NOT in REFLEX_ROWS stays 0
            idx = np.arange(self.I * R, dtype=np.uint64)[None, :]
            h = brain.hash3((base ^ salt('found', 'wr')) & M, s, idx)
            v = ((h % np.uint64(2 * self.r0 + 1)).astype(np.int64) - self.r0)
            keep = np.repeat(np.isin(np.arange(self.I), REFLEX_ROWS), R)[None, :]
            self.wr[ss] = np.where(keep, v, 0).reshape(m, self.I, R).astype(np.int8)
            # biases
            idx = np.arange(self.H, dtype=np.uint64)[None, :]
            h = brain.hash3((base ^ salt('found', 'bh')) & M, s, idx)
            self.bh[ss] = ((h % np.uint64(129)).astype(np.int64) - 64).reshape(m, self.H).astype(np.int32)
            idx = np.arange(O, dtype=np.uint64)[None, :]
            h = brain.hash3((base ^ salt('found', 'bo')) & M, s, idx)
            self.bo[ss] = ((h % np.uint64(129)).astype(np.int64) - 64).reshape(m, O).astype(np.int32)
            self.HS[ss] = 0

    def _pool_live(self):
        """spec V4: a bool array of pool_size(I, H) telling which pool weights have a live input.
        Pool order: win flat (i * H + h), then whh flat, then wout flat, then the wr rows REF_IN
        (REFLEX_ROWS < I), each row's R values. True = live: a win weight when its row i < LIVE_ROWS."""
        I, H = self.I, self.H
        live = np.zeros(pool_size(I, H), bool)
        live[:I * H] = np.repeat(np.arange(I) < LIVE_ROWS, H)
        live[I * H:] = True   # all whh, wout and pool wr weights are live
        return live

    def _mutate(self, v, key, block, c, rate16, size, jump16, jump, lo, hi, jumps, counts=None):
        """One flat int64 block of numbers: hit -> v + d clipped to lo..hi; then, if jumps, the
        independent big-jump pass (also clipped). counts: when a list, append the hit mask as int64
        (hit + hitj, or just hit when jumps is False), shape (m, positions); nothing else changes."""
        idx = np.arange(v.shape[1], dtype=np.uint64)[None, :]
        h = brain.hash3((key ^ salt('mut', block)) & M, c, idx)
        hit = (h & np.uint64(0xFFFF)) < np.uint64(rate16)
        d = ((h >> np.uint64(16)) % np.uint64(2 * size + 1)).astype(np.int64) - size
        v = np.where(hit, np.clip(v + d, lo, hi), v)
        if jumps:
            g = brain.hash3((key ^ salt('jump', block)) & M, c, idx)
            hitj = (g & np.uint64(0xFFFF)) < np.uint64(jump16)
            dj = ((g >> np.uint64(16)) % np.uint64(2 * jump + 1)).astype(np.int64) - jump
            v = np.where(hitj, np.clip(v + dj, lo, hi), v)
        if counts is not None:
            counts.append((hit.astype(np.int64) + hitj.astype(np.int64)) if jumps else hit.astype(np.int64))
        return v

    def copy_mutate(self, children, parents, key, rate16=655, size=4, jump16=0, jump=32):
        """Copy each parent row to a child row, then mutate it. ALL parent rows are read first, so
        children == parents works in place. The HS of the children becomes 0. mut='weight': today's
        per-weight int8 pass; mut='birth': spec V4 fixed draws per birth over the pool."""
        children = np.asarray(children, np.int64)
        parents = np.asarray(parents, np.int64)
        m = children.size
        pw = self.win[parents].copy()
        ph = self.whh[parents].copy()
        po = self.wout[parents].copy()
        pr = self.wr[parents].copy()
        pb = self.bh[parents].copy()
        pbo = self.bo[parents].copy()
        c = children.astype(np.uint64)[:, None]
        keep = np.repeat(np.isin(np.arange(self.I), REFLEX_ROWS), R)[None, :]
        REF_IN = [r for r in REFLEX_ROWS if r < self.I]
        if self.mut == 'birth':
            # spec V4: FIXED draws per birth (with replacement), small draws first, then jumps
            flat = np.concatenate([pw.reshape(m, -1), ph.reshape(m, -1), po.reshape(m, -1),
                                   pr[:, REF_IN, :].reshape(m, -1)], axis=1).astype(np.int64)
            P = flat.shape[1]                                    # == pool_size(I, H)
            rows = np.arange(m)
            live = self._pool_live()
            nlive = np.zeros(m, np.int64)
            for (ps, ss, cnt, half) in (('pick', 'step', birth_count(rate16), size),
                                        ('jpick', 'jstep', birth_count(jump16), jump)):
                for k in range(cnt):
                    kk = np.full((1, 1), k, np.uint64)
                    pos = (brain.hash3((key ^ BSALTS[ps]) & M, c, kk) % np.uint64(P)).astype(np.int64)[:, 0]
                    g = brain.hash3((key ^ BSALTS[ss]) & M, c, kk)
                    d = ((g % np.uint64(2 * half + 1)).astype(np.int64) - half)[:, 0]
                    flat[rows, pos] = np.clip(flat[rows, pos] + d, -127, 127)
                    nlive += live[pos]
            I, H = self.I, self.H
            self.win[children] = flat[:, 0:I * H].reshape(m, I, H).astype(np.int8)
            self.whh[children] = flat[:, I * H:I * H + H * H].reshape(m, H, H).astype(np.int8)
            self.wout[children] = flat[:, I * H + H * H:I * H + H * H + H * O].reshape(m, H, O).astype(np.int8)
            wr = np.zeros((m, I, R), np.int64)
            wr[:, REF_IN, :] = flat[:, I * H + H * H + H * O:].reshape(m, len(REF_IN), R)
            self.wr[children] = wr.astype(np.int8)
            self.last_mut = dict(draws=float(birth_count(rate16) + birth_count(jump16)),
                                 live=float(nlive.mean()) if m else 0.0)
        else:
            # today's per-weight int8 pass; the four hit masks feed last_mut (biases do NOT count)
            counts = []
            self.win[children] = self._mutate(pw.astype(np.int64).reshape(m, -1), key, 'win', c, rate16, size,
                                              jump16, jump, -127, 127, True, counts).reshape(m, self.I, self.H).astype(np.int8)
            self.whh[children] = self._mutate(ph.astype(np.int64).reshape(m, -1), key, 'whh', c, rate16, size,
                                              jump16, jump, -127, 127, True, counts).reshape(m, self.H, self.H).astype(np.int8)
            self.wout[children] = self._mutate(po.astype(np.int64).reshape(m, -1), key, 'wout', c, rate16, size,
                                              jump16, jump, -127, 127, True, counts).reshape(m, self.H, O).astype(np.int8)
            vr = self._mutate(pr.astype(np.int64).reshape(m, -1), key, 'wr', c, rate16, size,
                              jump16, jump, -127, 127, True, counts)
            self.wr[children] = np.where(keep, vr, 0).reshape(m, self.I, R).astype(np.int8)
            cw, ch, co, cr = counts
            pc = np.concatenate([cw, ch, co, cr.reshape(m, self.I, R)[:, REF_IN, :].reshape(m, -1)], axis=1)
            draws = pc.sum(1).mean() if m else 0.0
            live = pc[:, self._pool_live()].sum(1).mean() if m else 0.0
            self.last_mut = dict(draws=float(draws), live=float(live))
        # biases: the same small step, NO jump
        for name, old in (('bh', pb), ('bo', pbo)):
            v = old.astype(np.int64)
            v = self._mutate(v, key, name, c, rate16, size, 0, jump, -32767, 32767, False)
            getattr(self, name)[children] = v.astype(np.int32)
        self.HS[children] = 0

    def think(self, slots, X):
        """One step -> int32 (len(slots), 16). a = clip((bh + x.win + h.whh + r) >> 9, -127, 127);
        leak blends h toward a; q = bo + h2.wout (+ reflex into 0..7); out = clip((q + r) >> 9, -127, 127)."""
        slots = np.asarray(slots, np.int64)
        n = slots.size
        x = np.asarray(X, np.int64).reshape(n, self.I)
        h = self.HS[slots].astype(np.int64)
        r = 256 if self.rnd == 1 else 0
        a = np.clip((self.bh[slots].astype(np.int64)
                     + np.einsum("ni,nih->nh", x, self.win[slots].astype(np.int64))
                     + np.einsum("nk,nkh->nh", h, self.whh[slots].astype(np.int64))
                     + r) >> SHIFT, -127, 127)
        if self.leak == 0:
            h2 = a
        elif self.rnd == 1:
            h2 = h + (((a - h) + (1 << (self.leak - 1))) >> self.leak)
        else:
            h2 = h + ((a - h) >> self.leak)
        q = self.bo[slots].astype(np.int64) + np.einsum("nk,nko->no", h2, self.wout[slots].astype(np.int64))
        if self.rmul > 0:
            q[:, 0:8] += np.einsum("ni,nir->nr", x, self.wr[slots].astype(np.int64)) * self.rmul
        out = np.clip((q + r) >> SHIFT, -127, 127)
        self.HS[slots] = h2.astype(np.int32)
        self.last_sat = dict(hidden=float(np.mean(np.abs(a) == 127)),
                             out07=float(np.mean(np.abs(out[:, 0:8]) == 127)))
        return out.astype(np.int32)

    def subset(self, slots):
        """A NEW V2Brains (same settings) whose row k copies row slots[k] of all 6 blocks and HS.
        Slots may repeat: twins and families are made this way."""
        slots = np.asarray(slots, np.int64)
        b = V2Brains(slots.size, I=self.I, H=self.H, seed=self.seed, rnd=self.rnd, leak=self.leak,
                     rmul=self.rmul, gain100=self.gain100, r0=self.r0, mut=self.mut)
        b.win = self.win[slots].copy()
        b.whh = self.whh[slots].copy()
        b.wout = self.wout[slots].copy()
        b.wr = self.wr[slots].copy()
        b.bh = self.bh[slots].copy()
        b.bo = self.bo[slots].copy()
        b.HS = self.HS[slots].copy()
        return b

    def widen(self, I_new):
        """The growth path: a NEW V2Brains with I = I_new (64), everything copied (HS too), but the new
        input rows I..I_new-1 of win and wr start at zero, so outputs stay identical."""
        b = V2Brains(self.n, I=I_new, H=self.H, seed=self.seed, rnd=self.rnd, leak=self.leak,
                     rmul=self.rmul, gain100=self.gain100, r0=self.r0, mut=self.mut)
        b.win[:, :self.I, :] = self.win
        b.wr[:, :self.I, :] = self.wr
        b.whh = self.whh.copy()
        b.wout = self.wout.copy()
        b.bh = self.bh.copy()
        b.bo = self.bo.copy()
        b.HS = self.HS.copy()
        return b


def from_today(W, H, rnd):
    """Today's packed rows (W (n, BW) uint32, brain.CpuBrains.W) -> a v2 brain with I = 64, leak 0, rmul 0.
    Outputs 0..7 and the memory then behave exactly like today's think."""
    n = W.shape[0]
    b = V2Brains(n, I=64, H=H, rnd=rnd)
    L = brain.layout(H)
    Wb = np.ascontiguousarray(W)
    seg = Wb[:, L['OFF_WIN']:L['OFF_WHH']]
    b.win = seg.view(np.int8).reshape(n, 16, H, 4).transpose(0, 1, 3, 2).reshape(n, 64, H).copy()
    seg = Wb[:, L['OFF_WHH']:L['OFF_WOUT']]
    b.whh = seg.view(np.int8).reshape(n, H // 4, H, 4).transpose(0, 1, 3, 2).reshape(n, H, H).copy()
    seg = Wb[:, L['OFF_WOUT']:L['OFF_BH']]
    b.wout[:, :, 0:8] = seg.view(np.int8).reshape(n, H // 4, 8, 4).transpose(0, 1, 3, 2).reshape(n, H, 8)
    b.bh = Wb[:, L['OFF_BH']:L['OFF_BO']].view(np.int32).copy()
    b.bo[:, 0:8] = Wb[:, L['OFF_BO']:L['BW']].view(np.int32)
    return b


def selftest():
    rng = np.random.default_rng(0)
    ok = True

    def check(num, name, good, bad):
        nonlocal ok
        ok = ok and bool(good)
        print(f"{num} {name}: " + ("PASS" if good else "FAIL " + bad))

    # 1 IDENTITY (spec F5): from_today with leak 0, rmul 0 gives today's 8 outputs and memory
    good1, why1 = True, []
    for H in (16, 32, 64):
        for rnd in (0, 1):
            cpu = brain.CpuBrains(H, 300, 11, gain100=0, rnd=rnd)
            cpu.randomize(np.arange(300), 5)
            v = from_today(cpu.W, H, rnd)
            X = rng.integers(-127, 128, (300, 64))
            for t in range(5):
                if not np.array_equal(cpu.think(np.arange(300), X), v.think(np.arange(300), X)[:, 0:8]):
                    good1 = False
                    why1.append(f"H={H} rnd={rnd} step {t}")
            if not np.array_equal(v.HS, cpu.HS):
                good1 = False
                why1.append(f"H={H} rnd={rnd} HS")
    check(1, "IDENTITY", good1, "from_today differs from today (" + ",".join(why1) + ")")

    # 2 GROWTH (spec W1b): widened rows start at zero; also exercise subset (slots may repeat)
    good2 = True
    b = V2Brains(200, I=32, H=32, leak=2, rmul=1)
    b.randomize(np.arange(200), 7)
    w = b.widen(64)
    X64 = rng.integers(-127, 128, (200, 64))
    for t in range(5):
        if not np.array_equal(w.think(np.arange(200), X64), b.think(np.arange(200), X64[:, 0:32])):
            good2 = False
    if not np.array_equal(w.HS, b.HS):
        good2 = False
    sl = np.array([3, 1, 1, 9, 9, 9, 199])
    s = b.subset(sl)
    if not (s.I == b.I and s.H == b.H and s.seed == b.seed and s.rnd == b.rnd and s.leak == b.leak
            and s.rmul == b.rmul and s.gain100 == b.gain100 and s.r0 == b.r0
            and np.array_equal(s.win, b.win[sl]) and np.array_equal(s.whh, b.whh[sl])
            and np.array_equal(s.wout, b.wout[sl]) and np.array_equal(s.wr, b.wr[sl])
            and np.array_equal(s.bh, b.bh[sl]) and np.array_equal(s.bo, b.bo[sl])
            and np.array_equal(s.HS, b.HS[sl])):
        good2 = False
    check(2, "GROWTH", good2, "widen changed results, or subset copies differ")

    # 3 WORKED EXAMPLE: a = 4; reflex x.wr = 32*64 = 2048 enters output 0 before the shift
    X3 = np.zeros((1, 32), np.int64)
    X3[0, 1] = 32
    good3 = True
    for K, want in ((0, 1), (1, 5), (2, 9)):
        b3 = V2Brains(1, I=32, H=16, rnd=1, rmul=K)
        b3.win[0, 1, 0] = 64
        b3.wout[0, 0, 0] = 100
        b3.wr[0, 1, 0] = 64
        out = b3.think(np.array([0]), X3)[0]
        if out[0] != want or np.any(out[1:]):
            good3 = False
    b3 = V2Brains(1, I=32, H=16, rnd=0, rmul=1)
    b3.win[0, 1, 0] = 64
    b3.wout[0, 0, 0] = 100
    b3.wr[0, 1, 0] = 64
    out = b3.think(np.array([0]), X3)[0]
    if out[0] != 4 or np.any(out[1:]):
        good3 = False
    check(3, "WORKED", good3, "worked example outputs wrong")

    # 4 LEAK EXAMPLES: h2 = h + ((a - h) rounded by rnd, shifted by leak), floor shift
    good4 = True
    for h0, A, L, rd, exp in ((0, 5, 2, 1, 1), (0, -5, 2, 1, -1), (0, 5, 2, 0, 1),
                              (0, -5, 2, 0, -2), (10, -7, 1, 1, 2), (10, -7, 1, 0, 1)):
        b4 = V2Brains(1, I=32, H=16, leak=L, rnd=rd)
        b4.bh[0, 0] = A * 512
        b4.HS[0, 0] = h0
        b4.think(np.array([0]), np.zeros((1, 32), np.int64))
        if b4.HS[0, 0] != exp:
            good4 = False
    check(4, "LEAK", good4, "leak update wrong")

    # 5 NUMBERS
    good5 = (numbers(32, 32) == 2864 and numbers(64, 32) == 4144 and numbers(32, 16) == 1312
             and numbers(64, 64) == 9808 and salt('jump', 'bo') == 0x4A4D0005)
    check(5, "NUMBERS", good5, "numbers or salt wrong")

    # 6 OUTPUTS 8-15 NEVER FEED 0-7 (spec W10)
    rng6 = np.random.default_rng(21)
    b6 = V2Brains(100, I=32, H=32, seed=4)
    b6.randomize(np.arange(100), 11)
    c6 = b6.subset(np.arange(100))
    c6.wout[:, :, 8:16] = rng6.integers(-127, 128, (100, 32, 8)).astype(np.int8)
    c6.bo[:, 8:16] = rng6.integers(-127, 128, (100, 8)).astype(np.int32)
    X6 = rng6.integers(-127, 128, (100, 32))
    good6 = True
    for t in range(3):
        o = b6.think(np.arange(100), X6)
        p = c6.think(np.arange(100), X6)
        if not (np.array_equal(o[:, 0:8], p[:, 0:8]) and np.array_equal(b6.HS, c6.HS)):
            good6 = False
    check(6, "OUT8-15", good6, "outputs 8..15 feed into 0..7")

    # 7 FOUNDERS
    b7 = V2Brains(100, I=32, H=32, seed=9)
    b7.randomize(np.arange(100), 3)
    snap = [b7.win.copy(), b7.whh.copy(), b7.wout.copy(), b7.wr.copy(), b7.bh.copy(), b7.bo.copy()]
    b7.randomize(np.arange(100), 3)
    good7 = all(np.array_equal(a, c) for a, c in
                zip(snap, (b7.win, b7.whh, b7.wout, b7.wr, b7.bh, b7.bo)))
    b7.randomize(np.arange(100), 4)
    good7 = good7 and not np.array_equal(b7.win, snap[0])
    good7 = good7 and b7.win.min() == -127 and b7.win.max() == 127
    good7 = good7 and np.all(b7.wr[:, ~np.isin(np.arange(b7.I), REFLEX_ROWS), :] == 0)
    good7 = good7 and np.all(np.abs(b7.wr.astype(np.int64)) <= 64) and np.all(np.abs(b7.bh) <= 64)
    check(7, "FOUNDERS", good7, "randomize wrong (determinism, ranges or reflex rows)")

    # 8 MUTATION
    rng8 = np.random.default_rng(31)
    pars = rng8.choice(2100, 2000, replace=False)
    kids = np.arange(2000)
    nref = np.isin(np.arange(32), REFLEX_ROWS)

    def share4(now, was):
        tot = chg = 0
        for a, b in zip(now, was):
            tot += b.size
            chg += int(np.count_nonzero(a != b))
        return chg / tot

    b8 = V2Brains(2100, I=32, H=32, seed=13)
    b8.randomize(np.arange(2100), 2)
    was = (b8.win[pars], b8.whh[pars], b8.wout[pars], b8.wr[pars])
    b8.copy_mutate(kids, pars, key=100, rate16=0, size=4, jump16=0, jump=32)
    good8 = all(np.array_equal(a, b) for a, b in
                zip((b8.win[kids], b8.whh[kids], b8.wout[kids], b8.wr[kids]), was))
    good8 = good8 and np.all(b8.wr[kids][:, ~nref, :] == 0) and np.all(b8.HS[kids] == 0)

    b8b = V2Brains(2100, I=32, H=32, seed=14)
    b8b.randomize(np.arange(2100), 2)
    was = (b8b.win[pars], b8b.whh[pars], b8b.wout[pars], b8b.wr[pars])
    b8b.copy_mutate(kids, pars, key=101, rate16=655, size=4, jump16=0, jump=32)
    sh = share4((b8b.win[kids], b8b.whh[kids], b8b.wout[kids], b8b.wr[kids]), was)
    good8 = good8 and 0.006 <= sh <= 0.012
    good8 = good8 and np.all(b8b.wr[kids][:, ~nref, :] == 0)

    b8c = V2Brains(2100, I=32, H=32, seed=15)
    b8c.randomize(np.arange(2100), 2)
    was = (b8c.win[pars], b8c.whh[pars], b8c.wout[pars], b8c.wr[pars])
    b8c.copy_mutate(kids, pars, key=102, rate16=655, size=4, jump16=655, jump=32)
    sh = share4((b8c.win[kids], b8c.whh[kids], b8c.wout[kids], b8c.wr[kids]), was)
    good8 = good8 and 0.014 <= sh <= 0.024
    good8 = good8 and np.all(b8c.wr[kids][:, ~nref, :] == 0) and np.all(b8c.HS[kids] == 0)
    check(8, "MUTATION", good8, f"mutation shares or zero rows wrong (last share {sh:.4f})")

    # 9 FEATURES ACT
    bA = V2Brains(100, I=32, H=32, seed=17)
    bB = V2Brains(100, I=32, H=32, seed=17, rmul=1)
    bC = V2Brains(100, I=32, H=32, seed=17)
    bD = V2Brains(100, I=32, H=32, seed=17, leak=2)
    for bb in (bA, bB, bC, bD):
        bb.randomize(np.arange(100), 6)
    X9 = rng.integers(-127, 128, (100, 32))
    same0 = all(np.array_equal(a, c) for a, c in
                zip((bA.win, bA.whh, bA.wout, bA.wr, bA.bh, bA.bo),
                    (bB.win, bB.whh, bB.wout, bB.wr, bB.bh, bB.bo)))
    dr = dl = False
    for t in range(3):
        if not np.array_equal(bA.think(np.arange(100), X9), bB.think(np.arange(100), X9)):
            dr = True
        if not np.array_equal(bC.think(np.arange(100), X9), bD.think(np.arange(100), X9)):
            dl = True
    check(9, "FEATURES", same0 and dr and dl, "rmul or leak had no effect")

    # 10 BIRTH MUTATION (spec BV2 v2 V4): fixed draws per birth over the pool
    good10 = True
    good10 = good10 and birth_count(655) == 28 and birth_count(0) == 0 and birth_count(6554) == 282
    good10 = good10 and pool_size(32, 32) == 2704 and pool_size(64, 32) == 3728 and pool_size(32, 16) == 1168
    rng10 = np.random.default_rng(41)
    pars10 = rng10.choice(2100, 2000, replace=False)
    kids10 = np.arange(2000)

    def blocks(b, slots):
        return tuple(getattr(b, nm)[slots] for nm in ('win', 'whh', 'wout', 'wr'))

    def parent_copy(b, slots):
        p = V2Brains(slots.size, I=b.I, H=b.H)
        for nm in ('win', 'whh', 'wout', 'wr'):
            getattr(p, nm)[:] = getattr(b, nm)[slots]
        return p

    def changed_per_child(b, was):
        cnt = np.zeros(kids10.size, np.int64)
        for nm in ('win', 'whh', 'wout', 'wr'):
            cnt += np.count_nonzero(getattr(b, nm)[kids10] != getattr(was, nm), axis=(1, 2))
        return cnt

    b10 = V2Brains(2100, I=32, H=32, seed=21, mut='birth')
    good10 = good10 and int(b10._pool_live().sum()) == 2320
    b10.randomize(np.arange(2100), 2)
    was10 = parent_copy(b10, pars10)
    b10.copy_mutate(kids10, pars10, key=200, rate16=0, size=4, jump16=0, jump=32)
    good10 = good10 and all(np.array_equal(a, b) for a, b in zip(blocks(b10, kids10), blocks(was10, np.arange(2000))))
    good10 = good10 and b10.last_mut['draws'] == 0.0

    b11 = V2Brains(2100, I=32, H=32, seed=22, mut='birth')
    b11.randomize(np.arange(2100), 2)
    was11 = parent_copy(b11, pars10)
    b11.copy_mutate(kids10, pars10, key=201, rate16=655, size=4, jump16=0, jump=32)
    ch11 = changed_per_child(b11, was11)
    good10 = good10 and int(ch11.max()) <= 28 and 23.0 <= float(ch11.mean()) <= 27.0
    good10 = good10 and b11.last_mut['draws'] == 28.0 and 22.5 <= b11.last_mut['live'] <= 25.5
    good10 = good10 and np.all(b11.wr[kids10][:, ~nref, :] == 0) and np.all(b11.HS[kids10] == 0)
    b12 = V2Brains(2100, I=32, H=32, seed=22, mut='birth')
    b12.randomize(np.arange(2100), 2)
    b12.copy_mutate(kids10, pars10, key=201, rate16=655, size=4, jump16=0, jump=32)
    good10 = good10 and all(np.array_equal(a, b) for a, b in zip(blocks(b11, kids10), blocks(b12, kids10)))

    b13 = V2Brains(2100, I=32, H=32, seed=23, mut='birth')
    b13.randomize(np.arange(2100), 2)
    was13 = parent_copy(b13, pars10)
    b13.copy_mutate(kids10, pars10, key=202, rate16=655, size=4, jump16=655, jump=32)
    ch13 = changed_per_child(b13, was13)
    good10 = good10 and int(ch13.max()) <= 56 and 48.0 <= float(ch13.mean()) <= 55.0
    good10 = good10 and b13.last_mut['draws'] == 56.0

    b14 = V2Brains(2000, I=64, H=32, seed=24, mut='birth')
    b14.randomize(np.arange(2000), 2)
    b14.copy_mutate(np.arange(2000), np.arange(2000), key=203, rate16=655, size=4, jump16=0, jump=32)
    good10 = good10 and 16.0 <= b14.last_mut['live'] <= 19.0

    good10 = good10 and b10.subset([0, 1]).mut == 'birth' and b10.widen(64).mut == 'birth'

    b16 = V2Brains(2100, I=32, H=32, seed=25)          # default mut 'weight'
    b16.randomize(np.arange(2100), 2)
    b16.copy_mutate(kids10, pars10, key=204, rate16=655, size=4, jump16=0, jump=32)
    good10 = good10 and 22.0 <= b16.last_mut['draws'] <= 30.0
    good10 = good10 and b16.last_mut['live'] < b16.last_mut['draws']
    check(10, "BIRTH MUTATION", good10, "birth mutation counts or pool wrong")

    if ok:
        print("BV2 REF SELFTEST OK")
        return 0
    return 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    raise SystemExit(selftest() if a.selftest else 0)
