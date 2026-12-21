#!/usr/bin/env python3
"""CPU selftest for bv2size/bv2_size_ref.py (brief 001 acceptance checks 1-6).

Run from the worktree root:
  python -B bv2size/test_bv2_size_ref.py
"""
import os
import subprocess
import sys

import numpy as np

from bv2_size_ref import (
    HSTEP,
    M,
    SIZE_SALTS,
    SizedBrains,
    V2Brains,
    brain,
    pool_size,
)

OLD_KEY_SCRIPT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'proofwork', 'bv2', 'brain_v2_ref.py'))
fails = []


def check(num, name, ok, detail=''):
    tag = 'PASS' if ok else 'FAIL'
    print('%d. %s: %s (%s)' % (num, name, tag, detail))
    if not ok:
        fails.append(name)


def check_zero_identical(num, h0):
    rng = np.random.default_rng(5)
    X = rng.integers(-127, 128, (512, 64))
    sb = SizedBrains(n=512, I=64, h0=h0, seed=7, grow16=0)
    vb = V2Brains(n=512, I=64, H=h0, seed=7, mut='birth')
    sb.randomize(np.arange(256), 11)
    vb.randomize(np.arange(256), 11)

    all_ok = True
    bad_detail = ''
    all_slots = np.arange(512)
    for rnd_idx in range(20):
        if rnd_idx % 2 == 0:
            parents, children = np.arange(256), np.arange(256, 512)
        else:
            parents, children = np.arange(256, 512), np.arange(256)
        key = 100 + rnd_idx
        sb.copy_mutate(children, parents, key=key, rate16=655, jump16=655)
        vb.copy_mutate(children, parents, key=key, rate16=655, jump16=655)

        out_s = sb.think(all_slots, X)
        out_v = vb.think(all_slots, X)

        active_ok = (
            bool(np.all(sb.h == h0))
            and np.array_equal(sb.win[:, :, :h0], vb.win)
            and np.array_equal(sb.whh[:, :h0, :h0], vb.whh)
            and np.array_equal(sb.wout[:, :h0, :], vb.wout)
            and np.array_equal(sb.wr, vb.wr)
            and np.array_equal(sb.bh[:, :h0], vb.bh)
            and np.array_equal(sb.bo, vb.bo)
            and np.array_equal(sb.HS[:, :h0], vb.HS)
            and np.array_equal(out_s, out_v)
        )
        inactive_ok = (
            np.all(sb.win[:, :, h0:] == 0)
            and np.all(sb.whh[:, h0:, :] == 0)
            and np.all(sb.whh[:, :, h0:] == 0)
            and np.all(sb.wout[:, h0:, :] == 0)
            and np.all(sb.bh[:, h0:] == 0)
            and np.all(sb.HS[:, h0:] == 0)
        )
        if not (active_ok and inactive_ok):
            all_ok = False
            bad_detail = 'round=%d active_ok=%s inactive_ok=%s' % (rnd_idx, active_ok, inactive_ok)
            break
    detail = 'h0=%d 20 rounds x 512 slots byte-identical' % h0 if all_ok else bad_detail
    check(num, 'ZERO = IDENTICAL at h0=%d' % h0, all_ok, detail)


def check_grow_neutral():
    rng = np.random.default_rng(13)
    sb = SizedBrains(n=512, I=64, h0=16, seed=9, grow16=65536, shrink16=0)
    parents = np.arange(256)
    children = np.arange(256, 512)
    sb.randomize(parents, 21)
    sb.copy_mutate(children, parents, key=301, rate16=0, size=0, jump16=0, jump=0)

    h_ok = bool(np.all(sb.h[parents] == 16) and np.all(sb.h[children] == 20))
    sb.HS[:] = 0

    out_same = True
    for _ in range(64):
        x_step = rng.integers(-127, 128, (256, 64))
        op = sb.think(parents, x_step)
        oc = sb.think(children, x_step)
        if not np.array_equal(op, oc):
            out_same = False
            break

    win_new = sb.win[children, :, 16:20]
    whh_in = sb.whh[children, :16, 16:20]
    wout_new = sb.wout[children, 16:20, :]
    whh_out = sb.whh[children, 16:20, :]

    in_nonzero = bool(np.any(win_new != 0) and np.any(whh_in != 0))
    out_zero = bool(np.all(wout_new == 0) and np.all(whh_out == 0))
    ok = h_ok and out_same and in_nonzero and out_zero
    detail = 'h16->20 64 steps out_same=%s in_nonzero=%s out_zero=%s' % (out_same, in_nonzero, out_zero)
    check(3, 'GROW IS NEUTRAL', ok, detail)


def expected_grow_units(seed, key, child_slot, h_old, I, h0, gain100):
    """Independent recomputation of V11 grow values for one child slot."""
    base = (int(seed) ^ int(key)) & M
    fair = brain.fair_scale(h0, gain100)
    c = np.array([[child_slot]], dtype=np.uint64)

    idx_in = np.arange(I * HSTEP, dtype=np.uint64)[None, :]
    h_in = brain.hash3((base ^ (SIZE_SALTS['new'] + 0)) & M, c, idx_in)
    win_new = ((h_in % np.uint64(255)).astype(np.int64) - 127).reshape(I, HSTEP).astype(np.int8)

    idx_hh = np.arange(h_old * HSTEP, dtype=np.uint64)[None, :]
    h_hh = brain.hash3((base ^ (SIZE_SALTS['new'] + 1)) & M, c, idx_hh)
    v_hh = (h_hh % np.uint64(255)).astype(np.int64) - 127
    whh_in = (np.sign(v_hh) * ((np.abs(v_hh) * fair + 128) >> 8)).reshape(h_old, HSTEP).astype(np.int8)

    idx_bh = np.arange(HSTEP, dtype=np.uint64)[None, :]
    h_bh = brain.hash3((base ^ (SIZE_SALTS['new'] + 2)) & M, c, idx_bh)
    bh_new = ((h_bh % np.uint64(129)).astype(np.int64) - 64).reshape(HSTEP).astype(np.int32)
    return win_new, whh_in, bh_new


def check_shrink_clean():
    sb = SizedBrains(n=64, I=64, h0=16, seed=19, gain100=80, grow16=65536, shrink16=0)
    slots = np.arange(64)
    sb.randomize(slots, 5)
    # Grow 16 -> 20
    sb.copy_mutate(slots, slots, key=401, rate16=0, size=0, jump16=0, jump=0)
    # Mutate a few rounds so new units 16..19 get outgoing weights, and set non-zero HS
    sb.grow16 = 0
    for r in range(6):
        sb.copy_mutate(slots, slots, key=410 + r, rate16=655, jump16=655)
    sb.think(slots, np.ones((64, 64), np.int64) * 32)
    old_win = sb.win[:, :, 16:20].copy()
    old_whh = sb.whh[:, :16, 16:20].copy()
    old_bh = sb.bh[:, 16:20].copy()
    had_outgoing = bool(np.any(sb.wout[:, 16:20, :] != 0) and np.any(sb.whh[:, 16:20, :] != 0))

    # Shrink 20 -> 16
    sb.grow16 = 0
    sb.shrink16 = 65536
    sb.copy_mutate(slots, slots, key=420, rate16=0, size=0, jump16=0, jump=0)
    zeroed = bool(
        np.all(sb.h == 16)
        and np.all(sb.win[:, :, 16:] == 0)
        and np.all(sb.whh[:, 16:, :] == 0)
        and np.all(sb.whh[:, :, 16:] == 0)
        and np.all(sb.wout[:, 16:, :] == 0)
        and np.all(sb.bh[:, 16:] == 0)
        and np.all(sb.HS[:, 16:] == 0)
    )

    # Regrow 16 -> 20
    regrow_key = 430
    sb.grow16 = 65536
    sb.shrink16 = 0
    sb.copy_mutate(slots, slots, key=regrow_key, rate16=0, size=0, jump16=0, jump=0)
    regrow_exact = True
    differ_old = False
    for s in range(64):
        ew, eh, eb = expected_grow_units(19, regrow_key, s, 16, 64, 16, 80)
        if not (
            np.array_equal(sb.win[s, :, 16:20], ew)
            and np.array_equal(sb.whh[s, :16, 16:20], eh)
            and np.array_equal(sb.bh[s, 16:20], eb)
            and np.all(sb.wout[s, 16:20, :] == 0)
            and np.all(sb.whh[s, 16:20, :] == 0)
        ):
            regrow_exact = False
            break
        if not (
            np.array_equal(sb.win[s, :, 16:20], old_win[s])
            and np.array_equal(sb.whh[s, :16, 16:20], old_whh[s])
            and np.array_equal(sb.bh[s, 16:20], old_bh[s])
        ):
            differ_old = True

    ok = had_outgoing and zeroed and regrow_exact and differ_old
    detail = 'had_outgoing=%s zeroed=%s regrow_exact=%s differ_old=%s' % (
        had_outgoing,
        zeroed,
        regrow_exact,
        differ_old,
    )
    check(4, 'SHRINK IS CLEAN', ok, detail)


def check_bounds_and_rates():
    sb = SizedBrains(n=512, I=64, h0=16, seed=23, grow16=256)
    slots = np.arange(512)
    sb.randomize(slots, 31)
    valid_sizes = set(range(4, 33, 4))
    bounds_ok = True
    total_grew = 0
    total_shrunk = 0
    total_births = 200 * 512

    for r in range(200):
        sb.copy_mutate(slots, slots, key=500 + r, rate16=655, jump16=655)
        total_grew += sb.last_mut['grew']
        total_shrunk += sb.last_mut['shrunk']
        if not set(np.unique(sb.h).tolist()).issubset(valid_sizes):
            bounds_ok = False
            break

    target = 256.0 / 65536.0
    grow_share = total_grew / total_births
    shrink_share = total_shrunk / total_births
    rates_ok = (0.8 * target <= grow_share <= 1.2 * target) and (0.8 * target <= shrink_share <= 1.2 * target)
    hist = {hv: int(np.count_nonzero(sb.h == hv)) for hv in range(4, 33, 4)}

    draws_ok = True
    pools_ok = True
    pool_lines = []
    for hv in range(4, 33, 4):
        sb_h = SizedBrains(n=8, I=64, h0=16, seed=29, grow16=0)
        sb_h.h[:] = hv
        sb_h.copy_mutate(np.arange(8), np.arange(8), key=700 + hv, rate16=655, jump16=655)
        if sb_h.last_mut['draws'] != 56.0:
            draws_ok = False
        ps = pool_size(64, hv)
        exp_ps = 64 * hv + hv * hv + 16 * hv + 144
        if ps != exp_ps:
            pools_ok = False
        pool_lines.append('h=%d:%d' % (hv, ps))

    print('   grow_share=%.6f shrink_share=%.6f target=%.6f hist=%s' % (grow_share, shrink_share, target, hist))
    print('   pool_size(64,h): %s' % ', '.join(pool_lines))
    ok = bounds_ok and rates_ok and draws_ok and pools_ok
    detail = 'bounds=%s rates=%s draws56=%s pools=%s' % (bounds_ok, rates_ok, draws_ok, pools_ok)
    check(5, 'BOUNDS AND RATES', ok, detail)


def check_old_key_unchanged():
    old_dir = os.path.dirname(OLD_KEY_SCRIPT)
    p = subprocess.run(
        [sys.executable, '-B', OLD_KEY_SCRIPT, '--selftest'],
        cwd=old_dir,
        capture_output=True,
        text=True,
        timeout=60,
    )
    lines = [ln.strip() for ln in (p.stdout + p.stderr).splitlines() if ln.strip()]
    last = lines[-1] if lines else ''
    ok = p.returncode == 0 and 'BV2 REF SELFTEST OK' in lines
    check(6, 'OLD KEY UNCHANGED', ok, 'exit=%d line=%s' % (p.returncode, last))


def main():
    check_zero_identical(1, 16)
    check_zero_identical(2, 32)
    check_grow_neutral()
    check_shrink_clean()
    check_bounds_and_rates()
    check_old_key_unchanged()
    if fails:
        print('FAILED: %s' % ', '.join(fails))
        return 1
    print('BV2 SIZE REF SELFTEST OK')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
