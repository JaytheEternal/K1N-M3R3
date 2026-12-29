# check_39.py -- checks the main new numbers in Claude-Null's answer 39 from the saved files. Reads only.  Usage: python -B proofwork/suntime/check_39.py mixed|spec
import csv, sys
import numpy as np
W = sys.argv[1]
DAY = 215.0
S1 = "F:/Kinmere-data/bonding/stage1/s1-%s-" % W
R = np.load("F:/Kinmere-data/suntime/s1-%s-free-sun.npz" % W)["rows"]
way, born, dead, looks, lit, best, streak, line = (R[:, i] for i in (0, 1, 2, 3, 4, 7, 8, 9))
for g, name in ((1, "grass"), (2, "plains"), (0, "waste")):
    m = (way == g) & (looks > 0)
    d = m & (dead == 1)
    nd, nl = (looks - lit)[m].sum() / DAY, lit[m].sum() / DAY
    print(W, name, "deaths per creature-day: dark %.1f light %.1f | share of deaths with last look in light %.0f %%" % (
        (d & (streak == 0)).sum() / nd, (d & (streak > 0)).sum() / nl, 100 * (d & (streak > 0)).sum() / d.sum()))
    old = m & (born == 0)
    print("   there at the start %d, alive at the end %.1f %%" % (old.sum(), 100 * (dead[old] == 0).mean()))
    if g:
        b = m & (born == 1)
        n = looks[b]; x = dead[b] == 1
        hz = []
        for lo, hi in ((1, 5), (5, 10), (10, 22), (22, 43), (43, 65), (65, 108)):   # ages in looks
            at = np.clip(n - lo, 0, hi - lo).sum() / DAY
            hz.append("%.1f" % ((x & (n >= lo) & (n < hi)).sum() / at))
        print("   deaths per creature-day by age 0-.02 -.05 -.1 -.2 -.3 -.5 day:", *hz)
for arm in ("free", "shut"):
    T = list(csv.DictReader(open(S1 + arm + ".csv")))
    B, D = (sum(float(r[k]) for r in T) for k in ("births", "deaths"))
    print(W, arm, "starts on world day %.1f, births/deaths %.4f" % (int(T[0]["t"]) / 4300, B / D))
    Q = list(csv.DictReader(open(S1 + arm + "-bodies.csv")))
    for lo in "10":
        r = [q for q in Q if q["way"] == "0" and q["low"] == lo]
        n = sum(int(q["n"]) for q in r)
        f = lambda k: sum(int(q[k + "_body"]) + int(q[k + "_single"]) for q in r) / n * 4300   # events of one step
        print("   waste eaters", "lowland" if lo == "1" else "land   ", "deaths per creature-day %.2f, births %.2f" % (f("died"), f("born")))
    with np.load(S1 + arm + "-world.npz") as z:
        P = z["parts"]
    a = P[5] == 1
    A, e = P[7:11, a].astype(float), P[4, a] / 1048576.0
    k = np.where(A.max(0) >= 32768, A.argmax(0), 4)
    print("   energy over 2.2, share by diet label g0 g1 g2 g3 gen:", *("%.5f" % (e[k == i] > 2.2).mean() for i in range(5)))
