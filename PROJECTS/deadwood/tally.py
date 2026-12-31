# tally.py -- counts what every creature eats, writes, bears and loses in one step, from the creature table before and after it.
# Reads only. Every count is kept per square, so that places and falling trees can be worked out afterwards from the same numbers.
import numpy as np
import globe_cpu as gc

KINDS = ["waste eaters", "grass eaters", "plains eaters", "own waste", "everything", "own waste, nearly grass", "own waste, nearly plains"]
W = len(KINDS)
HEADS, BORN, DIED, E0, E1, E2, E3 = range(7)      # counted per kind and square; E0..E3: energy eaten from food channel 0..3


def kinds(a):
    """the five ways of life of bp_terrain.ways; creatures that eat their own waste, but whose sun food alone is 65 % or more, apart"""
    from bp_terrain import ways
    a = np.asarray(a, np.int64)
    k, tot = ways(a), a.sum(0)
    return np.where((k == 3) & (100 * a[0] >= 65 * tot), 5, np.where((k == 3) & (100 * a[2] >= 65 * tot), 6, k))


def square(P, i, N):
    return (P[gc.ROW_FACE, i].astype(np.int64) * N + (P[gc.ROW_PU, i] >> 16)) * N + (P[gc.ROW_PV, i] >> 16)


class Tally:
    def __init__(self, P, N, wf16, linked, carry16, low, recent):
        """P: rows 0..14 of the creature table (place, energy, diet, write recipe); low: True on lowland squares; recent: steps that count as 'lately'"""
        self.N, self.S, self.wf, self.linked, self.carry, self.low, self.recent = N, 6 * N * N, int(wf16), linked, int(carry16), low, recent
        self.kind = kinds(P[gc.ROW_A:gc.ROW_A + 4])
        self.seen = np.full(P.shape[1], -10 ** 9, np.int64)       # the last step in which this creature, or the parent it came from, stood in a lowland
        self.clear()

    def clear(self):
        """starts the next stretch of steps"""
        self.B = np.zeros((7, W, self.S)); self.lowly = np.zeros(self.S); self.wrote1 = np.zeros(self.S); self.wrote = np.zeros((4, 2), np.int64)

    def step(self, t, P, Q, food, pairs):
        """P before, Q after the step; food: rows of the meals of the step (4, cap); pairs: (child, parent) slots. Returns (eaten, written) of all."""
        N, S, i = self.N, self.S, np.flatnonzero(P[gc.ROW_ALIVE] == 1)
        sq = square(P, i, N); at = self.kind[i] * S + sq; f = food[:, i].astype(np.int64)
        self.seen[i[self.low[sq]]] = t
        self.B[HEADS] += np.bincount(at, minlength=W * S).reshape(W, S)
        for c in range(4):
            self.B[E0 + c] += np.bincount(at, f[c], minlength=W * S).reshape(W, S)
        m = (self.kind[i] == 0) & (t - self.seen[i] <= self.recent)
        self.lowly += np.bincount(sq[m], f[1, m], minlength=S)
        amount = ((P[gc.ROW_E, i].astype(np.int64) + f.sum(0)) * self.wf) >> 16
        for c in range(4):
            share = P[gc.ROW_A + (c + 3) % 4, i] if self.linked else P[gc.ROW_A + 4 + c, i]
            wr = (amount * share.astype(np.int64)) >> 16
            sent = (wr * self.carry) >> 16 if c in (1, 3) else np.zeros_like(wr)
            self.wrote[c] += [int((wr - sent).sum()), int(sent.sum())]
            if c == 1: self.wrote1 += np.bincount(sq, wr - sent, minlength=S)
        child = np.zeros(P.shape[1], bool); child[pairs[:, 0]] = True
        gone = (child | (Q[gc.ROW_ALIVE] != 1))[i]
        self.B[DIED] += np.bincount(at[gone], minlength=W * S).reshape(W, S)
        if len(pairs):
            c, par = pairs[:, 0], pairs[:, 1]
            self.kind[c] = kinds(Q[gc.ROW_A:gc.ROW_A + 4][:, c]); self.seen[c] = self.seen[par]
            self.B[BORN] += np.bincount(self.kind[c] * S + square(Q, c, N), minlength=W * S).reshape(W, S)
        return int(f.sum()), int(gone.sum())
