# Consult 24 planning numbers (Claude Science): python -B PROJECTS/consults/24-size-harm-sim.py  (CPU, about 1 minute)
# Part 1 carries day 2-4 trends of the F5 and walk CSVs to day 16. Part 2 simulates the size gene; not a sim result.
import os
import numpy as np, pandas as pd
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'runs')
def dayn(p, g):
    d = pd.read_csv(os.path.join(R, p)); n = len(d) - 1
    return np.array([d['n_' + g].iloc[round(n * k / 4)] for k in range(5)], float)
F = 0.076 / 0.286   # harm share of food, 1/16 against 1/4 (BP-D4 v1.5, seed 1)
for s in (1, 7, 8, 9):
    for g in ('g1', 'g3'):
        o = []
        for a in ('hz0', 'hz16384'):
            v = dayn('f5-s%d/%s.csv' % (s, a), g); o.append((np.log(v[4]), np.log(v[4] / v[2]) / 2))
        mid = tuple((1 - F) * x + F * y for x, y in zip(*o))
        print(s, g, 'day 16 at 0, 1/16, 1/4:', [int(np.exp(l + 12 * r)) for l, r in (o[0], mid, o[1])])
for s in (1, 7):
    v = dayn('walk-s%d/drift_hz0.csv' % s, 'g3'); r = np.log(v[4] / v[2]) / 2
    print(s, 'drift g3: day 16', int(v[4] * np.exp(12 * r)), 'below 1000 at day', round(4 + np.log(1000 / v[4]) / r, 1))
def sim(rng, N0, N1, b, c, dmg, days=16, dt=.1, p=1 / 256):
    # h in 4-unit blocks; birth weight 1 - c*(h-4) - dmg*(blocks below 4); guild count follows N0 -> N1
    h = np.full(int(N0), 4, np.int8); T = int(days / dt)
    for i in range(T):
        w = np.clip(1 - c * (h - 4.) - dmg * np.clip(4. - h, 0, None), .01, None)
        nb = rng.poisson(b * dt * len(h)); ch = h[rng.choice(len(h), nb, p=w / w.sum())].copy(); u = rng.random((2, nb))
        up, dn = (u[0] < p) & ~(u[1] < p), (u[1] < p) & ~(u[0] < p)
        al = np.concatenate([h, np.clip(ch + up - dn.astype(np.int8), 1, 8).astype(np.int8)])
        t = int(round(N0 * (N1 / N0) ** ((i + 1) / T))); h = al[rng.permutation(len(al))[:t]] if t < len(al) else al
    return 4 * (h.mean() - 4)
rng = np.random.default_rng(2)
for nm, N0, N1, b in (('g3 hz0', 30000, 8000, 2.3), ('g3 1/16', 23000, 3000, 2.4), ('g1 1/16', 20000, 5000, 9)):
    for dmg in (0, .05, .1, .25):
        f, c = (np.array([sim(rng, N0, N1, b, k, dmg) for _ in range(10)]) for k in (0, .05))
        print(nm, 'damage', dmg, 'free %.2f c20 %.2f shift %.2f sd per seed %.2f' % (
            f.mean(), c.mean(), c.mean() - f.mean(), np.hypot(f.std(ddof=1), c.std(ddof=1))))
