# test_sun_time.py -- frozen. A slow, plain answer key (one dict per creature) against sun_time.py on random worlds, plus hand cases.
import time
import numpy as np
import sun_time as st

bad = []


def check(name, ok, note=""):
    if not ok:
        bad.append(name)
        print("FAIL", name, note)


class Slow:
    def __init__(self, cap):
        self.now, self.rows = {}, []

    def close(self, s, dead):
        c = self.now.pop(s)
        self.rows.append([c["way"], c["born"], dead] + [c[k] for k in st.COLS[3:]])

    def fresh(self, s, born, way, line):
        self.now[s] = dict(dict.fromkeys(st.COLS, 0), born=born, way=way, line=line)

    def births(self, pairs):
        got = [(int(c), self.now[int(p)]["way"], self.now[int(p)]["line"]) for c, p in pairs]
        for c, _, _ in sorted(got):
            if c in self.now:
                self.close(c, 1)
        for c, way, line in got:
            self.fresh(c, 1, way, line)

    def look(self, alive, way, light, shade, home):
        for s in sorted(self.now):
            if not alive[s]:
                self.close(s, 1)
        for s in np.flatnonzero(alive):
            s = int(s)
            if s not in self.now:
                self.fresh(s, 0, 0, 0)
            c = self.now[s]
            c["way"] = int(way[s])
            c["looks"] += 1
            c["lit"] += int(light[s])
            c["shade"] += int(light[s] and shade[s])
            c["home"] += int(home[s])
            c["streak"] = c["streak"] + 1 if light[s] else 0
            c["line"] = c["line"] + 1 if light[s] else 0
            c["best"] = max(c["best"], c["streak"])

    def finish(self):
        for s in sorted(self.now):
            self.close(s, 0)
        return np.array(self.rows, np.int64).reshape(-1, 10)


for seed in range(6):
    rng, cap = np.random.default_rng(seed), 60
    a, b, alive = st.SunTime(cap), Slow(cap), rng.random(cap) < 0.5
    for k in range(60):
        args = [alive.copy(), rng.integers(0, 5, cap), rng.random(cap) < 0.8, rng.random(cap) < 0.3, rng.random(cap) < 0.5]
        kept = [x.copy() for x in args]
        a.look(*args)
        b.look(*args)
        check("U6 look changes its input", all((x == y).all() for x, y in zip(args, kept)))
        for _ in range(3):
            alive &= rng.random(cap) > 0.05
            parents = np.flatnonzero(alive)
            free = np.flatnonzero(~alive)
            n = min(len(parents), len(free), int(rng.integers(0, 6)))
            pairs = np.column_stack([rng.permutation(free)[:n], rng.permutation(parents)[:n]]).astype(np.int64)
            a.births(pairs)
            b.births(pairs)
            alive[pairs[:, 0]] = True
    x, y = np.asarray(a.finish()), b.finish()
    check("rows, seed %d" % seed, x.shape == y.shape and x.dtype == np.int64 and (x == y).all(), "%s against %s" % (x.shape, y.shape))

on, off, w = np.array([True, False]), np.array([False, False]), np.array([1, 0])
t = st.SunTime(2)
for lit in (1, 1, 1, 0, 1):
    t.look(on, w, on if lit else off, off, on)
t.births(np.array([[1, 0]]))
t.look(np.array([True, True]), w, np.array([True, True]), off, off)
r = t.finish()
check("hand: old creature", r[0].tolist() == [1, 0, 0, 6, 5, 0, 5, 3, 2, 2], r[0].tolist())
check("hand: child keeps the line, not the streak", r[1].tolist() == [0, 1, 0, 1, 1, 0, 0, 1, 1, 2], r[1].tolist())
t = st.SunTime(4)
t.births(np.zeros((0, 2), np.int64))
check("U5 nothing", t.finish().shape == (0, 10))
t = st.SunTime(3)
t.look(np.array([True, True, False]), np.array([1, 2, 0]), np.array([True, False, False]), np.zeros(3, bool), np.zeros(3, bool))
t.births(np.array([[1, 0], [2, 1]]))
r = t.finish()
check("U2 parents are read before children are written", r[r[:, 1] == 1][:, [0, 9]].tolist() == [[1, 1], [2, 0]], r.tolist())
v = np.arange(1, 11)
check("U7", st.top(v, 0.5) == 6 and st.top(v, 0.25) == 9 and st.top(v[::-1], 0.1) == 10 and st.top([3], 0.01) == 3 and np.isnan(st.top([], 0.5)))
cap = 1000000
t, yes, ways = st.SunTime(cap), np.arange(cap) % 5 < 2, np.zeros(cap, np.int64)
t.look(yes, ways, yes, yes, yes)
t0 = time.time()
for _ in range(5):
    t.look(yes, ways, yes, yes, yes)
check("U6 speed", (time.time() - t0) / 5 < 0.4, "%.2f s a look" % ((time.time() - t0) / 5))
print("SUN TIME OK" if not bad else "SUN TIME FAILED: %d" % len(bad))
raise SystemExit(bool(bad))
