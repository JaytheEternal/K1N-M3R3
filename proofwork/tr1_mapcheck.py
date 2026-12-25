# Claude's independent check of the TR1 map numbers (spec-TR1 section 2 and 8, job 1). CPU only.
import os, sys, time, collections
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gpu"))
import globe_cpu as gc, bp_detect as bd
p = bd.world_params("B", False, 1000)
g = gc.gg.build_geom(p.N, d16=p.d16) if hasattr(gc, "gg") else __import__("globe_geom").build_geom(p.N, d16=p.d16)
N, S = p.N, p.S
K = gc.sun_K(p, g)
sq = np.arange(S); f, u, v = sq // (N*N), sq // N % N, sq % N
b = N // 4
low = np.array([1, 3, 0, 2])[u // b] == v // b
print("N", N, "tilt", p.tilt_deg, "beam", p.sun_beam, "low", low.sum(), "of", S)
nb = g["nbr"].astype(np.int64).reshape(S, 4)
lab = np.full(S, -1); sizes = []; 
for s in np.flatnonzero(low):
    if lab[s] < 0:
        q = [s]; lab[s] = len(sizes); n = 0
        while q:
            a = q.pop(); n += 1
            for c in nb[a]:
                if low[c] and lab[c] < 0: lab[c] = lab[s]; q.append(c)
        sizes.append(n)
print("patches", len(sizes), collections.Counter(sizes))
# touching at a corner too: two steps between neighbours reach another patch?
two = nb[nb].reshape(S, -1); bad = low[:, None] & low[two] & (lab[two] != lab[:, None])
print("corner contacts", int(bad.sum()))
def sums(step):
    tot = np.zeros(S, np.uint64); per = []
    for t in range(0, p.day_steps, step):
        L = gc.sun_light(p, g, K, gc.sun_vector(p, t)); tot += L; per.append((int(L.sum()), int(L[~low].sum())))
    return tot, np.array(per, float)
for step in (430, 43, 10):
    t0 = time.time(); tot, per = sums(step); m = float(tot.sum()) / float(tot[~low].sum())
    mult = round(m * 65536); r = per[:, 1] * mult / 65536 / per[:, 0]
    print("every", step, "ratio", m, "mult", mult, "per step", r.min(), r.max(), "sec", round(time.time() - t0, 1))
blk = (u // b + v // b) % 2; w = tot.astype(float)
print("ch0 share of land light", w[~low & (blk == 0)].sum() / w[~low].sum(), "blocks", (~low & (blk == 0)).sum() / b / b, (~low & (blk == 1)).sum() / b / b)
