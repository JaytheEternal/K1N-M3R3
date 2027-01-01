# test_by_hand.py -- part B once more, tree by tree in plain Python, against forest_alone.py. Fills what the seven tests leave open:
# income average, seed decay, growing, reserve, pot, the soil under trees, birth chance, parent choice, mirrored noise, the two-height start.
# python -B test_by_hand.py --out FOLDER        processor only, under a minute
import argparse
import math

import test_forest_alone as ta
import forest_alone as fa
import numpy as np

ap = argparse.ArgumentParser(); ap.add_argument("--out"); fa.low_priority()
k, E0, Q0, DT = 0.186109, 1.016091, 1.074, 0.05
b = ta.Bench(fa.out_folder(ap.parse_args().out), k, E0, Q0)
w = b.world()
bad, worst, seen = 0, 0.0, dict(growing=0, arrived=0, spare=0, dropped=0, debt=0)
births = expected = spread = 0.0
parents, parents_want, parents_var = 0.0, 0.0, 0.0
low = high = 0.0


def check(name, ok, text):
    global bad
    bad += not ok
    print(f"{'OK  ' if ok else 'FAIL'} {name}: {text}", flush=True)


for t in range(3 * fa.TICKS_DAY):
    old = {n: getattr(w, n).copy() for n in ("tree", "soil", "h", "s", "f", "q", "a", "w", "grow", "traits")}
    compare = t >= 2 * fa.TICKS_DAY and t % 25 == 0                       # four updates of day 3, every tree
    if compare:
        L, by, to_u = w.light_now()
        L, by = L.tolist(), by.tolist()
        bank = [0.0] * fa.S
        for i in range(fa.S):
            blocked = by[i] != 0xFFFFFFFF
            if old["tree"][i]:
                bank[i] += 0.25 * L[i] if blocked else 0.5 * L[i]
            if blocked:
                bank[by[i]] += 0.5 * L[i]
    free = np.flatnonzero(~old["tree"] & (old["soil"] >= 0.8))
    nb = b.globe.nbr[free]
    m = np.minimum(np.minimum(old["q"][nb] / Q0, 4).sum(1), 4)
    p = 0.08 * old["soil"][free] * b.globe.daylight[free] * (m / 4) ** 2 + 1e-6 * old["soil"][free] ** 4
    expected += p.sum(); spread += (p * (1 - p)).sum()
    born, parent = w.tick()
    births += len(born)
    for sq, pa in zip(born.tolist(), parent.tolist()):                    # is the parent the neighbour with most seeds as often as its share says?
        if pa >= 0:
            q4 = old["q"][b.globe.nbr[sq]]
            share = q4[q4 == q4.max()].sum() / q4.sum()                   # trees that earned nothing since the start are equal: count them all
            parents += old["q"][pa] == q4.max(); parents_want += share; parents_var += share * (1 - share)
    low, high = min(low, (w.traits / fa.TOP).min()), max(high, (w.traits / fa.TOP).max())
    if compare:
        for i in np.flatnonzero(old["tree"]).tolist():
            h, s, f, q, a, wood, goal = (float(old[n][i]) for n in ("h", "s", "f", "q", "a", "w", "grow"))
            F, W = float(old["traits"][i, 1]), float(old["traits"][i, 3])
            e = bank[i] * to_u
            soil = old["soil"][i] * (1 - 0.0025 * (0.5 + 0.5 * a / E0))
            s += e; a += (e / DT - a) * DT; s -= 0.8 * k * h * h * DT
            if s < 0:
                seen["debt"] += 1; worst = max(worst, float(w.tree[i])); continue
            R = 0.6 * k * h * h
            if h < goal and s > R:
                seen["growing"] += 1
                new = math.sqrt((wood + s - R) / k)
                if new >= goal:
                    s -= k * goal ** 2 - wood; h = goal; seen["arrived"] += 1
                else:
                    s = R; h = new
                wood = k * h * h
            R = 0.6 * k * h * h                                           # NOTES.md: the reserve of the height it has now
            if h == goal and s > R:
                f += F * (s - R); q += (1 - F) * (s - R); s = R; seen["spare"] += 1
            if f >= 2 * W:
                seen["dropped"] += f > 0; f = 0.0
            q *= 0.5 ** DT
            if w.tree[i]:                                                 # not taken by the soil in this tick
                got = (w.h[i], w.s[i], w.f[i], w.q[i], w.a[i], w.w[i], w.soil[i])
                worst = max(worst, *(abs(x - y) for x, y in zip(got, (h, s, f, q, a, wood, soil))))

check("energy and soil, tree by tree", worst < 1e-9 and all(seen.values()), f"worst difference {worst:.1e}; cases met: {seen}")
z = (births - expected) / math.sqrt(spread)
check("births against the chance on the page", abs(z) < 4, f"{births:.0f} against {expected:.0f}, {z:+.1f} standard errors")
z = (parents - parents_want) / math.sqrt(parents_var)
check("parent by its share of seeds", abs(z) < 4, f"most-seeds neighbour {parents:.0f} times against {parents_want:.0f}, {z:+.1f} standard errors")
check("traits stay in their ranges", low >= 0 and high <= 1, f"{low:.3f} to {high:.3f} of the range")

w = b.world(start="two:1:3", mutation=False)
H, tr = w.traits[:, 0], w.tree
ok = all(abs(w.rare[x].mean() - 0.05) < 1e-3 for x in (tr, ~tr)) and (H == np.where(w.rare, 1, 3)).all() and (w.traits[:, 1:] == (0, 0.5, 0, 0)).all()
for _ in range(300):
    w.tick()
ok2 = (w.traits[:, 0] == np.where(w.rare, 1, 3)).all()
w = b.world(start="all:2", mutation_off_day=1)
for _ in range(100):
    w.tick()
n1 = w.traits[:, 0].copy(); moved = (n1 != 2).any()
for _ in range(100):
    w.tick()
ok3 = moved and np.isin(w.traits[:, 0], n1).all()
check("two-height start, and mutation off from a day on", ok and ok2 and ok3, f"5 % marked among trees and free squares {ok}, heights stay two without mutation {ok2}, no new heights after the day {ok3}")
raise SystemExit(bool(bad))
