"""fair_probe.py - size-fair wiring probe (Claude, 12/11 PM) with the REAL CpuBrains + a stand-in scale step.

Proposal: after today's randomize, every W_hh and W_out number v becomes sign(v) * ((|v| * f + 128) >> 8), with
f = min(256, max(1, round(g * 512 * 256 / (SIGMA * sqrt(H))))) and SIGMA = std of uniform -127..127 = 73.6116.
f = 256 leaves v unchanged (so 'off' = f 256 = today's brains bit for bit).
Prediction (written before running): with g = 0.90, H48..H128 get loop gain 0.88-0.92 (spectral radius of W_hh/512),
mean |memory|, saturation and |push| roughly EQUAL across H48..H128 (within ~1.5x of each other, not today's 5.6 -> 66.5
spread); H16/H32 stay capped (f 256, gain 0.58/0.82) and quieter. If H96/H128 still saturate (> 5%), the proposal fails.
Also prints the crc32 fingerprint of today's randomize (the 'off must not change' anchor for the proof).
"""
import os
import sys
import zlib

import numpy as np

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'gpu')))
import brain   # noqa: E402

SIGMA = float(np.sqrt((255 ** 2 - 1) / 12.0))
N, STEPS, WARM = 2000, 300, 100


def fscale(H, g):
    if g <= 0:
        return 256
    return int(min(256, max(1, np.floor(g * 512 * 256 / (SIGMA * np.sqrt(H)) + 0.5))))


def apply_scale(b, f):
    L = b.L
    a, z = L["OFF_WHH"], L["OFF_BH"]
    blk = np.ascontiguousarray(b.W[:, a:z])
    v = blk.view(np.int8).astype(np.int32)
    s = np.sign(v) * ((np.abs(v) * f + 128) >> 8)
    b.W[:, a:z] = s.astype(np.int8).view(np.uint32).reshape(blk.shape)


def radius(b, H, n=100):
    L = b.L
    r = []
    for k in range(n):
        by = b.W[k, L["OFF_WHH"]:L["OFF_WOUT"]].view(np.int8).reshape(H // 4, H, 4)
        Wm = by.transpose(0, 2, 1).reshape(H, H).astype(np.float64) / 512.0
        r.append(np.abs(np.linalg.eigvals(Wm)).max())
    return float(np.mean(r))


def run(H, g):
    rng = np.random.default_rng(1)
    b = brain.CpuBrains(H, N, seed=1)
    slots = np.arange(N)
    b.randomize(slots, 1)
    f = fscale(H, g)
    apply_scale(b, f)
    rad = radius(b, H)
    mem = sat = push = 0.0
    k = 0
    for t in range(STEPS):
        X = np.zeros((N, brain.I), np.int32)
        X[:, 0] = rng.integers(-127, 128, N)
        out = b.think(slots, X)
        if t >= WARM:
            hs = np.abs(b.HS[slots]).astype(np.float64)
            mem += hs.mean()
            sat += (hs >= 127).mean()
            push += np.abs(out[:, 0]).mean()
            k += 1
    return f, rad, mem / k, 100 * sat / k, push / k


def main():
    for H in (16, 64, 128):
        b = brain.CpuBrains(H, 300, seed=11)
        b.randomize(np.arange(0, 300, 3), 5)
        print('FINGERPRINT today H=%d cap=300 seed=11 slots 0,3..297 key=5: crc32 W = %08x' %
              (H, zlib.crc32(b.W.tobytes()) & 0xffffffff))
    for g in (0.0, 0.9, 0.57):
        print('\ng = %.2f (0 = today)' % g)
        print('| H | f | loop gain (radius) | mean abs memory | memories at +-127 | mean abs push u |')
        print('|---|---|---|---|---|---|')
        for H in (16, 32, 48, 64, 96, 128):
            f, rad, mem, sat, push = run(H, g)
            print('| %d | %d | %.2f | %.1f | %.1f%% | %.1f |' % (H, f, rad, mem, sat, push))


if __name__ == '__main__':
    main()
