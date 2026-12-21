"""gain_probe.py - test the 'bigger brains are louder' hypothesis (Claude, 12/11 PM) with the REAL CpuBrains.

Hypothesis: with today's fixed wiring scale (weights uniform -127..127, sums divided by 2^9), the memory loop's gain is
about 73.6 * sqrt(H) / 512, which crosses 1 near H = 49: below it memories fade toward the small input-driven level,
above it they feed themselves and saturate at +-127, so the push outputs get big. S0 senses: slot 0 = random -127..127.
Prediction (written before running): mean |memory| and mean |push| jump between H32 and H48, and saturation (share of
memories at +-127) is near 0 for H16/H32 and large for H64. If H16..H64 rise smoothly instead, the hypothesis fails.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'gpu')))
import brain   # noqa: E402

N, STEPS, WARM = 2000, 300, 100


def main():
    print('| H | loop gain (73.6*sqrt(H)/512) | mean abs memory | memories at +-127 | mean abs push u | share split |')
    print('|---|---|---|---|---|---|')
    for H in (16, 32, 48, 64):
        rng = np.random.default_rng(1)
        b = brain.CpuBrains(H, N, seed=1)
        slots = np.arange(N)
        b.randomize(slots, 1)
        mem, sat, push, split, k = 0.0, 0.0, 0.0, 0.0, 0
        for t in range(STEPS):
            X = np.zeros((N, brain.I), np.int32)
            X[:, 0] = rng.integers(-127, 128, N)
            out = b.think(slots, X)
            if t >= WARM:
                hs = np.abs(b.HS[slots]).astype(np.float64)
                mem += hs.mean()
                sat += (hs >= 127).mean()
                push += np.abs(out[:, 0]).mean()
                split += (out[:, 2] > 0).mean()
                k += 1
        gain = 73.6 * np.sqrt(H) / 512.0
        print('| %d | %.2f | %.1f | %.1f%% | %.1f | %.3f |' % (H, gain, mem / k, 100 * sat / k, push / k, split / k))


if __name__ == '__main__':
    main()
