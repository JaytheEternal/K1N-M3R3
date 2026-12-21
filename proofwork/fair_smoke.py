# Coder's done-check for FAIR (CPU only, no GPU): fair_scale spot values + OFF unchanged (crc of today's brains).
import sys, zlib
import numpy as np
sys.path.insert(0, "gpu")
import brain
want = {(90, 16): 256, (90, 48): 231, (90, 64): 200, (90, 128): 142, (57, 64): 127, (0, 128): 256, (1, 4): 9}
for (g, H), f in want.items():
    got = brain.fair_scale(H, g)
    assert got == f, f"fair_scale({H}, {g}) = {got}, want {f}"
for H, c in ((16, 0xce8da0a6), (64, 0xe3c171b3), (128, 0x88c46f80)):
    for kw in ({}, {"gain100": 0}):
        b = brain.CpuBrains(H, 300, 11, **kw)
        b.randomize(np.arange(0, 300, 3), 5)
        got = zlib.crc32(b.get_state()[0].tobytes())
        assert got == c, f"H{H} {kw} crc {got:08x}, want {c:08x}"
b = brain.CpuBrains(64, 300, 11, gain100=90)
b.randomize(np.arange(0, 300, 3), 5)
assert zlib.crc32(b.get_state()[0].tobytes()) != 0xe3c171b3, "gain100=90 changed nothing"
print("FAIR SMOKE OK")
