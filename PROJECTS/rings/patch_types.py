# types.py -- same patch, next night: is the mix of types kept beyond what the ground (grass or dry plains) explains? Also how fast the trees move.
import numpy as np, glob
import rings_lib as r
nbr, cen, area = r.geom()
files = sorted(glob.glob(r.DATA + "/replay/s*.npz"))
lon = np.arctan2(cen[:, 1], cen[:, 0])
G = r.ground(np.load(sorted(glob.glob(r.DATA + "/rings-t*.npz"))[0])["tmap"]); land = G < 2
hours = lambda t: ((lon + 2 * np.pi * (t % 4300) / 4300 - np.pi / 2) % (2 * np.pi)) * 12 / np.pi
S = np.arange(G.size); block = (S // 40000) * 400 + ((S // 200 % 200) // 10) * 20 + S % 200 // 10
dry = np.bincount(block[land], G[land], 2400) / np.maximum(np.bincount(block[land], minlength=2400), 1) > .5
M, rng = {}, np.random.default_rng(1)
tr = {}
for k in range(0, len(files), 25):
    z = np.load(files[k]); sq = z["sq"].astype(int); h = hours(z["t"]); t = z["cover"] & land; tr[k] = t
    c = t[sq] & (h[sq] > 4) & (h[sq] < 8)
    M[k] = np.bincount(block[sq[c]] * 5 + z["way"][c], minlength=12000).reshape(2400, 5).astype(float)
for lag in (100, 200, 300):
    s = o = n = 0
    for k in M:
        if k + lag not in M: continue
        a, b = M[k], M[k + lag]
        for g in (False, True):
            ok = np.flatnonzero((a.sum(1) >= 20) & (b.sum(1) >= 20) & (dry == g))
            A, B = a[ok].argmax(1), b[ok].argmax(1)
            s += (A == B).sum(); n += ok.size
            o += np.mean([(A == B[rng.permutation(ok.size)]).sum() for _ in range(50)])
    print(lag // 100, "day(s) later: same leading type %.0f%%, other patches on the same ground %.0f%%, n %d" % (100 * s / n, 100 * o / n, n))
for lag in (100, 200, 400):
    x = [(tr[k] & tr[k + lag]).sum() / tr[k].sum() for k in tr if k + lag in tr]
    d = r.dist(tr[0], nbr); new = tr[lag] & ~tr[0]
    print("trees still trees after", lag // 100, "days %.0f%%" % (100 * np.mean(x)), "| new trees: distance from the old ones, middle and 9 of 10:", np.percentile(d[new], [50, 90]))
