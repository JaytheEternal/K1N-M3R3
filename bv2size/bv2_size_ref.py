# bv2_size_ref.py -- CPU answer key for evolvable brain size (spec BV2 V11).
# numpy only, CPU only. Extends brain_v2_ref.py without editing it; always run with `python -B`.

import os
import sys

_BV2_DIR = os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'Kinmere', 'proofwork', 'bv2')
)
if not os.path.isdir(_BV2_DIR):
    _BV2_DIR = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'proofwork', 'bv2'))
if _BV2_DIR not in sys.path:
    sys.path.insert(0, _BV2_DIR)

import numpy as np

import brain
from brain_v2_ref import (
    BSALTS,
    LIVE_ROWS,
    M,
    O,
    R,
    REFLEX_ROWS,
    SALTS,
    SHIFT,
    TESTED,
    V2Brains,
    birth_count,
    pool_size,
    salt,
)

HMIN = 4
HSTEP = 4
SIZE_SALTS = dict(grow=0x535A4700, shrink=0x535A5300, new=0x535A4E00)  # spec BV2 V11 / W8


def _pool_live(I, H):
    """Bool mask over pool_size(I, H): True where the weight sees a live input or is whh/wout/wr."""
    live = np.zeros(pool_size(I, H), bool)
    live[:I * H] = np.repeat(np.arange(I) < LIVE_ROWS, H)
    live[I * H:] = True
    return live


def _mutate_block(v, key, block, c, rate16, size, lo, hi):
    """Per-weight small mutation pass matching V2Brains._mutate(..., jumps=False)."""
    idx = np.arange(v.shape[1], dtype=np.uint64)[None, :]
    h = brain.hash3((key ^ salt('mut', block)) & M, c, idx)
    hit = (h & np.uint64(0xFFFF)) < np.uint64(rate16)
    d = ((h >> np.uint64(16)) % np.uint64(2 * size + 1)).astype(np.int64) - size
    return np.where(hit, np.clip(v + d, lo, hi), v)


class SizedBrains:
    """CPU answer key for brain v2 with per-creature active width h in {4, 8, ..., HMAX}."""

    def __init__(self, n, I=64, HMAX=32, h0=16, seed=1, rnd=1, leak=0, rmul=0, gain100=0, r0=64, grow16=0,
                 shrink16=None):
        assert I in (32, 64), "v2 I must be 32 or 64"
        assert HMAX == 32, "V11 HMAX must be 32"
        assert HMIN <= h0 <= HMAX and h0 % HSTEP == 0, "h0 must be 4..HMAX and divisible by 4"
        assert rnd in (0, 1), "v2 rnd must be 0 (floor) or 1 (round to nearest)"
        assert 0 <= leak <= 7, "v2 leak must be 0..7"
        assert rmul >= 0, "v2 rmul must be >= 0"
        assert 1 <= r0 <= 127, "v2 r0 must be 1..127"
        if shrink16 is None:
            shrink16 = grow16
        assert 0 <= int(grow16) <= 65536 and 0 <= int(shrink16) <= 65536, "grow16/shrink16 must be 0..65536"

        self.n, self.I, self.HMAX, self.h0 = int(n), int(I), int(HMAX), int(h0)
        self.seed, self.rnd = int(seed) & M, int(rnd)
        self.leak, self.rmul = int(leak), int(rmul)
        self.gain100, self.r0 = int(gain100), int(r0)
        self.grow16, self.shrink16 = int(grow16), int(shrink16)
        self.fair = brain.fair_scale(self.h0, self.gain100)
        self.mut = 'birth'

        self.win = np.zeros((self.n, self.I, self.HMAX), np.int8)
        self.whh = np.zeros((self.n, self.HMAX, self.HMAX), np.int8)
        self.wout = np.zeros((self.n, self.HMAX, O), np.int8)
        self.wr = np.zeros((self.n, self.I, R), np.int8)
        self.bh = np.zeros((self.n, self.HMAX), np.int32)
        self.bo = np.zeros((self.n, O), np.int32)
        self.HS = np.zeros((self.n, self.HMAX), np.int32)
        self.h = np.full(self.n, self.h0, np.int32)
        self.last_sat = dict(hidden=0.0, out07=0.0)
        self.last_mut = dict(draws=0.0, live=0.0, grew=0, shrunk=0)

    def randomize(self, slots, key):
        """Initialize founder slots as V2Brains(H=h0) embedded in the top-left of HMAX arrays."""
        slots = np.asarray(slots, np.int64)
        v = V2Brains(
            self.n,
            I=self.I,
            H=self.h0,
            seed=self.seed,
            rnd=self.rnd,
            leak=self.leak,
            rmul=self.rmul,
            gain100=self.gain100,
            r0=self.r0,
            mut='birth',
        )
        v.randomize(slots, key)
        h0 = self.h0
        self.win[slots] = 0
        self.whh[slots] = 0
        self.wout[slots] = 0
        self.bh[slots] = 0
        self.HS[slots] = 0
        self.win[slots, :, :h0] = v.win[slots]
        self.whh[slots, :h0, :h0] = v.whh[slots]
        self.wout[slots, :h0, :] = v.wout[slots]
        self.wr[slots] = v.wr[slots]
        self.bh[slots, :h0] = v.bh[slots]
        self.bo[slots] = v.bo[slots]
        self.h[slots] = h0

    def _apply_grow(self, grow_idx, pw, ph, pb, ch, c, key):
        """Populate 4 new incoming-only units j = h..h+3 for growing children."""
        base_new = (self.seed ^ int(key)) & M
        ch0 = ch.copy()   # group by the width BEFORE this step: a child grows at most once (fix 12/18)
        for h_old in np.unique(ch0[grow_idx]):
            h_old = int(h_old)
            sub = grow_idx[ch0[grow_idx] == h_old]
            cs = c[sub]
            ms = sub.size

            idx_in = np.arange(self.I * HSTEP, dtype=np.uint64)[None, :]
            h_in = brain.hash3((base_new ^ (SIZE_SALTS['new'] + 0)) & M, cs, idx_in)
            v_in = ((h_in % np.uint64(255)).astype(np.int64) - 127).reshape(ms, self.I, HSTEP).astype(np.int8)
            pw[sub, :, h_old:h_old + HSTEP] = v_in

            idx_hh = np.arange(h_old * HSTEP, dtype=np.uint64)[None, :]
            h_hh = brain.hash3((base_new ^ (SIZE_SALTS['new'] + 1)) & M, cs, idx_hh)
            v_hh = (h_hh % np.uint64(255)).astype(np.int64) - 127
            v_hh = np.sign(v_hh) * ((np.abs(v_hh) * self.fair + 128) >> 8)
            ph[sub, :h_old, h_old:h_old + HSTEP] = v_hh.reshape(ms, h_old, HSTEP).astype(np.int8)

            idx_bh = np.arange(HSTEP, dtype=np.uint64)[None, :]
            h_bh = brain.hash3((base_new ^ (SIZE_SALTS['new'] + 2)) & M, cs, idx_bh)
            pb[sub, h_old:h_old + HSTEP] = ((h_bh % np.uint64(129)).astype(np.int64) - 64).astype(np.int32)

            ch[sub] = h_old + HSTEP

    def _apply_shrink(self, shrink_idx, pw, ph, po, pb, ch):
        """Zero top 4 active units (in and out) and decrement h by 4."""
        ch0 = ch.copy()   # group by the width BEFORE this step: a child shrinks at most once (fix 12/18)
        for h_old in np.unique(ch0[shrink_idx]):
            h_old = int(h_old)
            h_new = h_old - HSTEP
            sub = shrink_idx[ch0[shrink_idx] == h_old]
            pw[sub, :, h_new:h_old] = 0
            ph[sub, h_new:h_old, :] = 0
            ph[sub, :, h_new:h_old] = 0
            po[sub, h_new:h_old, :] = 0
            pb[sub, h_new:h_old] = 0
            ch[sub] = h_new

    def copy_mutate(self, children, parents, key, rate16=655, size=4, jump16=655, jump=32):
        """Copy parents -> size step -> V4 draws over active pool -> active bh & bo -> HS = 0."""
        children = np.asarray(children, np.int64)
        parents = np.asarray(parents, np.int64)
        m = children.size
        if m == 0:
            self.last_mut = dict(draws=0.0, live=0.0, grew=0, shrunk=0)
            return

        pw = self.win[parents].copy()
        ph = self.whh[parents].copy()
        po = self.wout[parents].copy()
        pr = self.wr[parents].copy()
        pb = self.bh[parents].copy()
        pbo = self.bo[parents].copy()
        ch = self.h[parents].copy()

        c = children.astype(np.uint64)[:, None]
        z0 = np.uint64(0)
        hg = (brain.hash3((int(key) ^ SIZE_SALTS['grow']) & M, c, z0) & np.uint64(0xFFFF))[:, 0] < np.uint64(
            self.grow16
        )
        hs = (brain.hash3((int(key) ^ SIZE_SALTS['shrink']) & M, c, z0) & np.uint64(0xFFFF))[:, 0] < np.uint64(
            self.shrink16
        )
        grow_idx = np.flatnonzero(hg & (~hs) & (ch < self.HMAX))
        shrink_idx = np.flatnonzero(hs & (~hg) & (ch > HMIN))

        if grow_idx.size:
            self._apply_grow(grow_idx, pw, ph, pb, ch, c, key)
        if shrink_idx.size:
            self._apply_shrink(shrink_idx, pw, ph, po, pb, ch)

        REF_IN = [r for r in REFLEX_ROWS if r < self.I]
        n_small = birth_count(rate16)
        n_jump = birth_count(jump16)
        nlive_all = np.zeros(m, np.int64)

        for h_cur in np.unique(ch):
            h_cur = int(h_cur)
            sub = np.flatnonzero(ch == h_cur)
            ms = sub.size
            cs = c[sub]
            flat = np.concatenate(
                [
                    pw[sub, :, :h_cur].reshape(ms, -1),
                    ph[sub, :h_cur, :h_cur].reshape(ms, -1),
                    po[sub, :h_cur, :].reshape(ms, -1),
                    pr[sub][:, REF_IN, :].reshape(ms, -1),
                ],
                axis=1,
            ).astype(np.int64)
            P = flat.shape[1]
            rows = np.arange(ms)
            live = _pool_live(self.I, h_cur)
            nlive = np.zeros(ms, np.int64)

            for ps, ss, cnt, half in (
                ('pick', 'step', n_small, size),
                ('jpick', 'jstep', n_jump, jump),
            ):
                for k in range(cnt):
                    kk = np.full((1, 1), k, np.uint64)
                    pos = (brain.hash3((int(key) ^ BSALTS[ps]) & M, cs, kk) % np.uint64(P)).astype(np.int64)[:, 0]
                    g = brain.hash3((int(key) ^ BSALTS[ss]) & M, cs, kk)
                    d = ((g % np.uint64(2 * half + 1)).astype(np.int64) - half)[:, 0]
                    flat[rows, pos] = np.clip(flat[rows, pos] + d, -127, 127)
                    nlive += live[pos]

            nlive_all[sub] = nlive
            off1 = self.I * h_cur
            off2 = off1 + h_cur * h_cur
            off3 = off2 + h_cur * O
            pw[sub, :, :h_cur] = flat[:, 0:off1].reshape(ms, self.I, h_cur).astype(np.int8)
            ph[sub, :h_cur, :h_cur] = flat[:, off1:off2].reshape(ms, h_cur, h_cur).astype(np.int8)
            po[sub, :h_cur, :] = flat[:, off2:off3].reshape(ms, h_cur, O).astype(np.int8)
            wr_sub = np.zeros((ms, self.I, R), np.int8)
            wr_sub[:, REF_IN, :] = flat[:, off3:].reshape(ms, len(REF_IN), R).astype(np.int8)
            pr[sub] = wr_sub

            bh_mut = _mutate_block(pb[sub, :h_cur].astype(np.int64), int(key), 'bh', cs, rate16, size, -32767, 32767)
            pb[sub, :h_cur] = bh_mut.astype(np.int32)

        bo_mut = _mutate_block(pbo.astype(np.int64), int(key), 'bo', c, rate16, size, -32767, 32767)

        self.win[children] = pw
        self.whh[children] = ph
        self.wout[children] = po
        self.wr[children] = pr
        self.bh[children] = pb
        self.bo[children] = bo_mut.astype(np.int32)
        self.HS[children] = 0
        self.h[children] = ch

        self.last_mut = dict(
            draws=float(n_small + n_jump),
            live=float(nlive_all.mean()),
            grew=int(grow_idx.size),
            shrunk=int(shrink_idx.size),
        )

    def think(self, slots, X):
        """One step on the HMAX-wide arrays -> int32 (len(slots), 16), matching V2Brains.think."""
        slots = np.asarray(slots, np.int64)
        n = slots.size
        x = np.asarray(X, np.int64).reshape(n, self.I)
        h = self.HS[slots].astype(np.int64)
        r = 256 if self.rnd == 1 else 0
        a = np.clip(
            (
                self.bh[slots].astype(np.int64)
                + np.einsum("ni,nih->nh", x, self.win[slots].astype(np.int64))
                + np.einsum("nk,nkh->nh", h, self.whh[slots].astype(np.int64))
                + r
            )
            >> SHIFT,
            -127,
            127,
        )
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
        self.last_sat = dict(
            hidden=float(np.mean(np.abs(a) == 127)),
            out07=float(np.mean(np.abs(out[:, 0:8]) == 127)),
        )
        return out.astype(np.int32)
