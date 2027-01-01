# excess.py -- how many creatures are there because of the edges: those within 6 squares of a turned edge, minus what the strip
# 10 to 13 squares in would give. python -B PROJECTS/lines/excess.py SAVE.kin
import sys

import numpy as np

from lines import gg, read

d = read(sys.argv[1])
N = d["p"].N
g = gg.build_geom(N)
a = (g["area"] / g["area"].mean()).reshape(6, N, N)
c = np.bincount(d["sq"], minlength=6 * N * N).reshape(6, N, N)
extra = {0: 0.0, 90: 0.0, 180: 0.0}
for f in range(6):
    for s in range(4):
        st = lambda m, q: [m[f, N - 1 - q, :], m[f, q, :], m[f, :, N - 1 - q], m[f, :, q]][s]
        base = sum(st(c, q).sum() for q in range(10, 14)) / sum(st(a, q).sum() for q in range(10, 14))
        extra[{1: 0, 0: 90, -1: 180}[int(g["EM"][f, s, 3])]] += sum(st(c, q).sum() - base * st(a, q).sum() for q in range(6))
n = d["sq"].size
print(sys.argv[1][-30:], "alive", n, {k: "%d (%.1f %%)" % (v, 100 * v / n) for k, v in extra.items()})
