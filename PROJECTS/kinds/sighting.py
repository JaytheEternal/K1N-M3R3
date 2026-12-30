# sighting.py -- Jay's picture of day 37: are the "everything" creatures of the lowlands and of the land different ones, and does a
# single creature switch or follow the sun? Reads the replay of the ring study. python -B PROJECTS/kinds/sighting.py DATA_FOLDER
import glob
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "rings"))
import rings_lib as r
from bp_terrain import gap, ways
from clumps import SIDE, cells, clumps, smooth

d = sys.argv[1]
nbr, cen, area = r.geom()
z = np.load(d + "/diet-N200-t0157147.npz")
share, sq, low, fam = z["diet"].astype(np.int64), z["sq"], z["low"], z["fam"]
way, cell = ways(share), cells(share)
peak = clumps(smooth(np.bincount(cell, minlength=SIDE ** 3), .03))[cell]
e = way == 4
res = dict(gap_clumps=gap(peak[e & low], peak[e & ~low]), gap_fams=gap(fam[e & low], fam[e & ~low]), low=float(low[e].mean()))
rng, cut = np.random.default_rng(1), []
for _ in range(20):
    v = rng.normal(size=3)
    h = cen[sq] @ v > 0
    cut.append((gap(peak[e & ~low & h], peak[e & ~low & ~h]), gap(fam[e & ~low & h], fam[e & ~low & ~h])))
res["cuts_clumps_fams"] = [[float(np.median(c)), float(min(c)), float(max(c))] for c in zip(*cut)]
print(json.dumps(res, indent=1), flush=True)

# ---- the replay: every creature from its first look to its last, with the save's creature it descends from
def load(f):
    q = np.load(f)
    return {k: q[k] for k in ("t", "slot", "sq", "same", "way", "src")}


files = sorted(glob.glob(r.DATA + "/replay/s*.npz"))
LOW = r.ground(np.load(r.DATA + "/rings-t0157147.npz")["tmap"]) == 2
lon, lat = np.arctan2(cen[:, 1], cen[:, 0]).astype(np.float32), np.abs(cen[:, 2])
CAP, LEAST = 2001380, 14                           # 13 steps of 43 = an eighth of a day
first, looks, inlow, sun, walk, last, anc = (np.zeros(CAP, t) for t in (np.int16, np.int16, np.int16, np.int16, np.float32, np.int32, np.int32))
kind, polar, on = np.zeros(CAP, np.int8), np.zeros(CAP, bool), np.zeros(CAP, bool)
done = []


def close(slots):
    s = slots[looks[slots] >= LEAST]
    done.append(np.stack([kind[s], looks[s], inlow[s], sun[s], walk[s], polar[s], first[s], anc[s]]).astype(np.float64))


with ThreadPoolExecutor(4) as pool:
    ahead = [pool.submit(load, f) for f in files[:6]]
    for k in range(len(files)):
        q = ahead.pop(0).result()
        if k + 6 < len(files):
            ahead.append(pool.submit(load, files[k + 6]))
        s, p, same = q["slot"].astype(np.int64), q["sq"], q["same"] & (k > 0)
        assert (q["src"][same] == s[same]).all()    # labels go back to the own slot at every look
        now = np.zeros(CAP, bool)
        now[s[same]] = True
        close(np.flatnonzero(on & ~now))
        new, old = s[~same], s[same]
        anc[s] = anc[q["src"]] if k else s         # the right side is read before anything is written
        first[new], looks[new], inlow[new], sun[new], walk[new], polar[new] = k, 0, 0, 0, 0, False
        kind[new] = q["way"][~same]
        walk[old] += (lon[p[same]] - lon[last[old]] + np.pi) % (2 * np.pi) - np.pi     # eastward, as an angle
        looks[s] += 1
        inlow[s] += LOW[p]
        sun[s] += (r.height(q["t"], cen) > 0)[p]
        polar[s] |= lat[p] > np.sin(np.pi / 3)
        last[s] = p
        on[:] = False
        on[s] = True
close(np.flatnonzero(on))
kind, looks, inlow, sun, walk, polar, first, anc = np.concatenate(done, axis=1)
at = np.full(CAP, -1)
at[z["slot"]] = np.arange(z["slot"].size)
anc = at[anc.astype(np.int64)]
assert (anc >= 0).all()
np.savez(d + "/followed.npz", kind=kind, looks=looks, inlow=inlow, sun=sun, walk=walk, polar=polar, first=first, clump=peak[anc], fam=fam[anc], ancway=way[anc])
