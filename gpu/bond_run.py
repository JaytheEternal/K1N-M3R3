# bond_run.py -- watches the bonds of a running world (spec BONDS, "every table row of every run"): the bond book, the body checks,
# the measurements of bodies (body_stats.py) and a second film where bodies are coloured by size. It only reads the world.
import os

import numpy as np

import body_stats
import bp_ladder
import bp_detect as bd
import film
import globe_cpu as gc
import terrain

NONE = 0xFFFFFFFF
SIZES = (1, 2, 3, 9)   # the classes of the body film: from this size up
SIZE_NAMES = ("alone", "pair", "3 to 8", "9 or more")
SIZE_COLORS = ((95, 105, 100), (255, 225, 90), (255, 130, 40), (255, 60, 190))


def pairs(bond):
    """int64 (n, 2): every bond once, lower slot first; from the lower partner's row."""
    i, k = np.nonzero(bond != NONE)
    j = bond[i, k].astype(np.int64)
    return np.stack([i, j], 1)[i < j]


def check(bond, alive, body):
    """Texts of what is wrong with a bond table (the four body checks); empty = fine. alive: bool per slot."""
    bad = []
    i, k = np.nonzero(bond != NONE)
    j = bond[i, k].astype(np.int64)
    if j.size and int(j.max()) >= alive.size:
        return ["a bond past the last slot"]
    if not (alive[i].all() and alive[j].all()):
        bad.append("a bond to or from a dead slot")
    if (i == j).any():
        bad.append("a creature tied to itself")
    if not (bond[j] == i[:, None].astype(bond.dtype)).any(axis=1).all():
        bad.append("a bond listed by one partner only")
    s = np.sort(bond, axis=1)
    if ((s[:, 1:] == s[:, :-1]) & (s[:, 1:] != NONE)).any():
        bad.append("a partner listed twice")
    n, m = int(alive.sum()), int(np.count_nonzero(body == np.arange(alive.size)))
    if i.size != 2 * (n - m):
        bad.append("%d bonds, but %d creatures in %d bodies" % (i.size // 2, n, m))
    return bad


class Watch:
    """One per run. before(count) and after(count, r) stand around every step, look() at every table row."""

    def __init__(self, w, terr, out, name, ways, pictures=True, ground=None, land=None, t0=0):
        self.w, self.name, self.ways = w, name, ways
        self.low = (np.asarray(terr["kind"]) == terrain.LOW).astype(np.uint8)
        self.path = os.path.join(out, name + "-bodies.csv")
        if os.path.exists(self.path):
            os.remove(self.path)
        self.book = len(pairs(w.bonds()))
        self.prev = None
        self.births = np.zeros((0, 2), np.int64)
        self.film = os.path.join(out, name + "-bodies-film.bin")
        p = w.p
        sun = dict(day_steps=int(p.day_steps), year_days=int(p.year_days), tilt_deg=float(p.tilt_deg))
        self.rec = film.Recorder(self.film, int(p.N), SIZE_NAMES, SIZE_COLORS, bd.DAY, t0, ground, land, sun) if pictures else None

    def _state(self, P):
        """alive (bool), way, low and square of every slot; entries of dead slots mean nothing."""
        alive = P[gc.ROW_ALIVE] == 1
        N = int(self.w.p.N)
        sq = np.zeros(alive.size, np.int64)
        sq[alive] = ((P[gc.ROW_FACE][alive].astype(np.int64) * N + (P[gc.ROW_PU][alive] >> 16)) * N + (P[gc.ROW_PV][alive] >> 16))
        way = np.zeros(alive.size, np.int64)
        way[alive] = self.ways(P[gc.ROW_A:gc.ROW_A + 4][:, alive])
        return alive, way, self.low[sq], sq

    def before(self, next_count, last=False):
        """Just before a step that ends in a table row: remember who is alive, for the deaths of that step."""
        self.prev = None
        if next_count % bd.EVERY == 0 or last:
            P = self.w.get_parts()
            alive, way, low, _ = self._state(P)
            self.prev = (alive, way, low, (self.w.bonds() != NONE).any(axis=1))

    def after(self, r):
        self.book += r["bonds_made"] - r["bonds_died"] - r["bonds_snapped"]
        if self.prev is not None:
            self.births = bp_ladder.birth_pairs(self.w, r["births"])

    def look(self, t, P):
        w = self.w
        alive, way, low, sq = self._state(P)
        bond = w.bonds()
        if ((bond != NONE) & (bond >= alive.size)).any():   # before bodies(), which would fail on it without a clear message
            raise RuntimeError("BONDS BROKEN at step %d: a bond past the last slot" % t)
        body, size = body_stats.bodies(bond, alive.astype(np.uint32))
        bad = check(bond, alive, body)
        n = int(np.count_nonzero(bond != NONE)) // 2
        if n != self.book:
            bad.append("%d bonds in the table, %d in the book" % (n, self.book))
        if bad:
            raise RuntimeError("BONDS BROKEN at step %d: %s" % (t, "; ".join(bad)))
        births, deaths = np.zeros((0, 2), np.int64), np.zeros((0, 3), np.int64)
        if self.prev is not None:
            births = np.asarray(self.births, np.int64).reshape(-1, 2)
            was, way0, low0, tied = self.prev
            gone = was & ~alive
            gone[births[:, 0]] |= was[births[:, 0]]   # died, and the slot went to a child in the same step
            gone = np.flatnonzero(gone)
            deaths = np.stack([way0[gone], low0[gone].astype(np.int64), tied[gone].astype(np.int64)], 1)
            _, eb, ea = w.bond_debug()
            eb[births[:, 0]] = ea[births[:, 0]] = 0   # a child was not there when the energy flowed
        else:   # the start: no step yet
            eb = ea = np.zeros(alive.size, np.uint32)
        G = w.bgenes()
        body_stats.append(self.path, body_stats.measure(int(t), bond, alive.astype(np.uint32), way, low, sq, G[:, 0], G[:, 1], eb, ea, births, deaths))
        self.prev = None
        if self.rec is not None:
            self.rec.add(t, sq[alive], np.searchsorted(SIZES, size[alive], side="right") - 1)

    def close(self):
        if self.rec is not None:
            self.rec.close()

    def make(self):
        """The body film and its strip, after the world is saved."""
        if self.rec is not None:
            film.movie(self.film, self.film[:-4] + ".mp4")
            film.strip(self.film, self.film[:-9] + "-strip.png")
