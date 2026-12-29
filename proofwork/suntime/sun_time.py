# sun_time.py -- how long creatures stay in the light: the bookkeeping, one array per count (spec-SUNTIME.md). numpy only.
import math

import numpy as np

COLS = ("way", "born", "dead", "looks", "lit", "shade", "home", "best", "streak", "line")


class SunTime:
    def __init__(self, cap):
        z = np.zeros(cap, np.int64)
        self.way, self.looks, self.lit = z.copy(), z.copy(), z.copy()
        self.shade, self.home, self.streak = z.copy(), z.copy(), z.copy()
        self.best, self.line = z.copy(), z.copy()
        self.open, self.born = np.zeros(cap, bool), np.zeros(cap, bool)  # U1
        self.rows = []

    def _close(self, slots, dead):
        # U4: one row per slot in COLS order with the values held; callers pass slots in slot order.
        if len(slots):
            self.rows.append(np.column_stack([
                self.way[slots], self.born[slots], np.full(len(slots), dead, np.int64),
                self.looks[slots], self.lit[slots], self.shade[slots], self.home[slots],
                self.best[slots], self.streak[slots], self.line[slots]]).astype(np.int64))
            self.open[slots] = False

    def births(self, pairs):
        if len(pairs) == 0:
            return
        child, parent = pairs[:, 0], pairs[:, 1]
        pway, pline = self.way[parent], self.line[parent]  # U2: read all parents before writing any child
        doomed = child[self.open[child]]
        if len(doomed):
            self._close(np.sort(doomed), 1)  # U2: an open child slot means its old creature is dead
        self.open[child] = self.born[child] = True
        self.way[child], self.line[child] = pway, pline
        for name in ("looks", "lit", "shade", "home", "streak", "best"):
            getattr(self, name)[child] = 0

    def look(self, alive, way, light, shade, home):
        self._close(np.flatnonzero(self.open & ~alive), 1)  # U3a: open but not alive dies
        newborn = alive & ~self.open  # U3b: alive but not open, its birth was not seen
        self.open[newborn], self.born[newborn] = True, False
        for name in ("looks", "lit", "shade", "home", "streak", "best", "line"):
            getattr(self, name)[newborn] = 0
        self.way[alive] = way[alive]  # U3c
        self.looks[alive] += 1
        self.lit[alive] += light[alive]
        self.shade[alive] += light[alive] & shade[alive]
        self.home[alive] += home[alive]
        self.streak[alive] = np.where(light[alive], self.streak[alive] + 1, 0)
        self.line[alive] = np.where(light[alive], self.line[alive] + 1, 0)
        self.best[alive] = np.maximum(self.best[alive], self.streak[alive])

    def finish(self):
        self._close(np.flatnonzero(self.open), 0)  # U5: everything still open ends not dead
        out = np.concatenate(self.rows) if self.rows else np.zeros((0, 10), np.int64)
        self.rows = []
        return out


def top(values, share):
    v = np.asarray(values, dtype=np.float64)
    if v.size == 0:
        return math.nan
    i = min(int(math.ceil(round(v.size * (1 - share), 9))), v.size - 1)  # U7
    return np.sort(v)[i]
