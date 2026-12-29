# Random births, deaths and moves, counted a second time one creature at a time in plain Python. Usage: python -B proofwork/brainswap/test_swap_count.py
import collections
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import swap_count as sc

for seed in range(20):
    g = np.random.default_rng(seed)
    cap, day, days, look = 60, 60, 2, 20
    alive, low, group = g.random(cap) < 0.6, g.random(cap) < 0.4, g.integers(0, 3, cap)
    L = sc.Lines(alive, low, group, 3, day, days)
    C = {s: dict(root=s, pl=int(low[s]), born=None, since=0, split=-10 ** 6, child=0) for s in np.flatnonzero(alive)}
    T, D, B = (collections.Counter() for _ in range(3))
    ages, soon, splits = collections.Counter(), [0, 0], 0

    def die(c, t):
        k = (c["root"], min((t - 1) // day, days - 1), c["pl"])
        D[k] += 1
        T[k] += (t - c["since"]) / 2
        if c["born"] is not None:
            ages[1, group[c["root"]], (t - c["born"]) // sc.AGE] += 1
        if t - c["split"] <= sc.SOON:
            soon[c["child"]] += 1
    gone = {}                                       # died in the world, not yet noticed by the books
    for t in range(1, day * days + 1):
        for s in [s for s in C if g.random() < 0.04]:
            gone[s] = C.pop(s)
        mums = [s for s in C if g.random() < 0.05]
        free = [s for s in range(cap) if s not in C]
        kids = list(g.permutation(free)[:len(mums)])
        mums = mums[:len(kids)]
        L.births(np.array([kids, mums], np.int64).T.reshape(-1, 2), t)
        for k in kids:
            if k in gone:
                die(gone.pop(k), t)
        for k, m in zip(kids, mums):
            B[C[m]["root"], min((t - 1) // day, days - 1), C[m]["pl"]] += 1
            C[m]["split"], C[m]["child"] = t, 0
            C[k] = dict(root=C[m]["root"], pl=C[m]["pl"], born=t, since=t, split=t, child=1)
            splits += 1
        if t % look == 0:
            for s in list(gone):
                die(gone.pop(s), t)
            low = g.random(cap) < 0.4
            L.look(np.array([s in C for s in range(cap)]), low, t)
            for s, c in C.items():
                c["pl"] = int(low[s])
                T[c["root"], (t - 1) // day, c["pl"]] += t - c["since"]
                c["since"] = t
    end = L.finish(t)
    for s, c in C.items():
        if c["born"] is not None:
            ages[0, group[c["root"]], (t - c["born"]) // sc.AGE] += 1
    for mine, his in ((L.time, T), (L.deaths, D), (L.births_, B), (L.ages, ages)):
        want = np.zeros(mine.shape)
        for k, v in his.items():
            want[k] = v
        assert np.array_equal(mine, want), seed
    assert list(L.soon) == soon and L.splits == splits
    assert np.array_equal(end, np.bincount([c["root"] for c in C.values()], minlength=cap))

g = np.random.default_rng(1)                       # the standard error: 400 draws with a true difference of +10 %
z = []
for _ in range(400):
    late = np.repeat([0, 1], 2000)
    b = g.poisson(3, 4000)
    a = b * g.exponential(1 + 0.1 * late)
    _, _, d, se = sc.compare(a, b, late)
    z.append((d - 10) / se)
assert abs(np.mean(z)) < 0.15 and 0.9 < np.std(z) < 1.1, (np.mean(z), np.std(z))
print("SWAP COUNT PASS: 20 random worlds, standard error right (spread %.2f)" % np.std(z))
