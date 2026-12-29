# swap_count.py -- the books of the brain swap: time lived, births and deaths of every founder's family line. numpy only.
import numpy as np

AGE = 20        # steps per age bin
SOON = 40       # steps after a split in which both halves should run the same risk


class Lines:
    """Slots hold one creature at a time. births() once per step, in order; look() every few steps. t = steps since the swap."""

    def __init__(self, alive, low, group, groups, day, days):
        cap = len(alive)
        self.open, self.place, self.group, self.day, self.days = alive.copy(), low.astype(np.int64), group, day, days
        self.root = np.arange(cap)                              # the founder's slot
        self.born, self.since, self.split = np.full(cap, -1), np.zeros(cap, np.int64), np.full(cap, -10 ** 6)
        self.child = np.zeros(cap, np.int64)
        self.time, self.deaths, self.births_ = (np.zeros((cap, days, 2)) for _ in range(3))      # by founder, day, place (1 = lowland)
        self.ages = np.zeros((2, groups, day * days // AGE + 1), np.int64)     # lives born in the run: 0 still alive, 1 dead; by age at the end
        self.soon, self.splits = np.zeros(2, np.int64), 0

    def _d(self, t):
        return min((t - 1) // self.day, self.days - 1)

    def _end(self, s, t, dead):
        b = s[self.born[s] >= 0]
        np.add.at(self.ages[dead], (self.group[self.root[b]], (t - self.born[b]) // AGE), 1)

    def _close(self, s, t):
        r, pl, d = self.root[s], self.place[s], self._d(t)
        np.add.at(self.deaths, (r, d, pl), 1)
        np.add.at(self.time, (r, d, pl), (t - self.since[s]) / 2)       # it died somewhere between the last look and now
        self._end(s, t, 1)
        self.soon += np.bincount(self.child[s[t - self.split[s] <= SOON]], minlength=2)
        self.open[s] = False

    def births(self, pairs, t):
        c, p = pairs[:, 0], pairs[:, 1]
        r, pl = self.root[p], self.place[p]                     # read all parents before any child is written
        self._close(c[self.open[c]], t)
        np.add.at(self.births_, (r, self._d(t), pl), 1)
        self.split[p], self.child[p] = t, 0
        self.root[c], self.place[c], self.open[c] = r, pl, True
        self.born[c] = self.since[c] = self.split[c] = t
        self.child[c] = 1
        self.splits += len(c)

    def look(self, alive, low, t):
        self._close(np.flatnonzero(self.open & ~alive), t)
        if (alive & ~self.open).any():
            raise RuntimeError("a creature nobody saw being born")
        s = np.flatnonzero(alive)
        self.place[s] = low[s]
        k = self.root[s] * 2 + self.place[s]
        self.time[:, self._d(t)] += np.bincount(k, t - self.since[s], minlength=2 * len(alive)).reshape(-1, 2)
        self.since[s] = t

    def finish(self, t):
        s = np.flatnonzero(self.open)
        self._end(s, t, 0)
        return np.bincount(self.root[s], minlength=len(self.open))       # living members of every line


def compare(top, bottom, late):
    """Late against early of sum(top) / sum(bottom), one row per founder: (early, late, difference in %, its standard error in %)."""
    v, e = [], []
    for h in (0, 1):
        a, b = top[late == h].astype(float), bottom[late == h].astype(float)
        if len(a) < 2 or a.sum() <= 0 or b.sum() <= 0:
            return np.nan, np.nan, np.nan, np.nan
        q = a.sum() / b.sum()
        v.append(q)
        e.append(np.sqrt(len(a) * np.var(a - q * b, ddof=1)) / a.sum())
    ratio = v[1] / v[0]
    return v[0], v[1], 100 * (ratio - 1), 100 * ratio * np.hypot(*e)
