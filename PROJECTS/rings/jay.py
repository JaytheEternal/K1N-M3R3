# jay.py -- Jay's two predictions, read from the replay: do strayers die, and do the same types stay at a patch?
import glob

import numpy as np

import rings_lib as r

nbr, cen, area = r.geom()
CAP = 2001380
files = sorted(glob.glob(r.DATA + "/replay/s*.npz"))
lon = np.arctan2(cen[:, 1], cen[:, 0])
G = r.ground(np.load(sorted(glob.glob(r.DATA + "/rings-t*.npz"))[0])["tmap"])
land = G < 2
WAYS = ["waste", "grass", "plains", "own waste", "everything"]
hours = lambda t: ((lon + 2 * np.pi * (t % 4300) / 4300 - np.pi / 2) % (2 * np.pi)) * 12 / np.pi
EDGE = [0, 1, 2, 3, 5, 9, 15, 99]                 # distance to the nearest tree, in squares
LAB = ["on trees", "1", "2", "3-4", "5-8", "9-14", "15+"]
tab = np.zeros((2, 7, 2))                         # all / had been on trees earlier in its life; seen, dead 43 steps later
hourly = np.zeros((12, 2, 2))                     # hour of the night, on trees or not: seen, dead
block = (np.arange(G.size) // 40000) * 400 + ((np.arange(G.size) // 200 % 200) // 10) * 20 + (np.arange(G.size) % 200) // 10
mixes = {}                                        # sample -> types on the trees of each block of 10 by 10 squares, 4 to 8 hours after sunset
once, prev = np.zeros(CAP, bool), None
for k, f in enumerate(files):
    z = dict(np.load(f))
    slot, sq, h, tree = z["slot"], z["sq"].astype(np.int64), hours(z["t"]), z["cover"] & land
    d = r.dist(tree, nbr, 40)
    if prev is not None:
        lived = np.zeros(CAP, bool)
        lived[slot[z["same"]]] = True
        ps, pq, pb, ph, po, pt = prev
        m = land[pq] & (ph[pq] > 1) & (ph[pq] < 11)
        dead = ~lived[ps]
        for q, mm in ((0, m), (1, m & po)):
            tab[q, :, 0] += np.bincount(pb[mm], minlength=7)
            tab[q, :, 1] += np.bincount(pb[mm], dead[mm], 7)
        n = land[pq] & (ph[pq] < 12)
        for q in (0, 1):
            j = n & (pt[pq] == (q == 0))
            hourly[:, q, 0] += np.bincount(ph[pq[j]].astype(int), minlength=12)
            hourly[:, q, 1] += np.bincount(ph[pq[j]].astype(int), dead[j], 12)
        keep = np.zeros(CAP, bool)
        keep[slot] = z["same"] & once[slot]
        once = keep
    once[slot[tree[sq]]] = True
    prev = (slot, sq, np.digitize(d[sq], EDGE) - 1, h, once[slot].copy(), tree)
    if k % 25 == 0:
        c = tree[sq] & (h[sq] > 4) & (h[sq] < 8)
        mixes[k] = np.bincount(block[sq[c]] * 5 + z["way"][c], minlength=2400 * 5).reshape(2400, 5).astype(float)
for q, name in ((0, "every land creature, 1 to 11 hours after sunset"), (1, "only those that had been on trees earlier in their life")):
    print(name)
    for i in range(7):
        print("   %-9s seen %9d  dead within 43 steps (0.24 h) %.2f%%" % (LAB[i], tab[q, i, 0], 100 * tab[q, i, 1] / max(tab[q, i, 0], 1)))
print("dead within 43 steps by hour after sunset, on trees:", np.round(100 * hourly[:, 0, 1] / hourly[:, 0, 0], 1))
print("                                         off trees:", np.round(100 * hourly[:, 1, 1] / hourly[:, 1, 0], 1))
rng = np.random.default_rng(1)
for lag in (100, 200, 300, 400):
    same, other, over, over0, cnt, tot = 0, 0, 0., 0., 0, np.zeros(5)
    for k in mixes:
        if k + lag not in mixes:
            continue
        a, b = mixes[k], mixes[k + lag]
        ok = np.flatnonzero((a.sum(1) >= 20) & (b.sum(1) >= 20))
        A, B = a[ok] / a[ok].sum(1, keepdims=True), b[ok] / b[ok].sum(1, keepdims=True)
        tot += a.sum(0)
        same += (A.argmax(1) == B.argmax(1)).sum()
        over += np.minimum(A, B).sum()
        for _ in range(20):
            p = rng.permutation(ok.size)
            other += (A.argmax(1) == B[p].argmax(1)).sum() / 20
            over0 += np.minimum(A, B[p]).sum() / 20
        cnt += ok.size
    print("%d day(s) later, %d patches: same leading type %.0f%% (patches shuffled %.0f%%); shared mix %.0f%% (shuffled %.0f%%)" % (
        lag // 100, cnt, 100 * same / cnt, 100 * other / cnt, 100 * over / cnt, 100 * over0 / cnt))
    if lag == 100:
        print("   types on trees at night:", dict(zip(WAYS, np.round(100 * tot / tot.sum(), 1).tolist())))
