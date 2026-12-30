# follow.py PART -- PART: rates, or the sample number a group starts at. The replay read back: nights hour by hour, births and deaths, who crosses the edge of the trees, and fixed groups.
import glob
import json
import sys

import numpy as np

import rings_lib as r

nbr, cen, area = r.geom()
CAP, DAY = 2001380, 100            # 100 samples of 43 steps = one day
files = sorted(glob.glob(r.DATA + "/replay/s*.npz"))
lon = np.arctan2(cen[:, 1], cen[:, 0])
load = lambda k: dict(np.load(files[k]))
G = r.ground(np.load(sorted(glob.glob(r.DATA + "/rings-t*.npz"))[0])["tmap"])
land = G < 2
STEP = np.pi / 2 / 200             # one square, as an angle
out = {}


def hours(t):
    """hours after sunset (0..12 is night, 12..24 is day)"""
    return ((lon + 2 * np.pi * (t % 4300) / 4300 - np.pi / 2) % (2 * np.pi)) * 12 / np.pi


def show(name, a, head=""):
    print("\n" + name, head)
    for row in np.atleast_2d(a):
        print("   ", " ".join("%8.3f" % x for x in row))


# ---- 1. every sample: density by hour, births and deaths, crossings
nh = 24
den = np.zeros((3, nh, 2))                       # trees / near (1..8) / far: creatures, squares
ev = np.zeros((3, 2, 4))                         # zone x night,day: creature-intervals, deaths, births (by the parent line's place), lived
cross = np.zeros((2, 2, 2))                      # night,day x (just outside, just inside) x (seen, crossed)
prev = None
PART = sys.argv[1]
for k in range(len(files) if PART == "rates" else 0):
    z = load(k)
    n = np.bincount(z["sq"], minlength=G.size)
    h = hours(z["t"])
    tree = z["cover"] & land
    d = r.dist(tree, nbr, 10)
    zone = np.where(tree, 0, np.where(d <= 8, 1, 2))
    for i in range(3):
        m = land & (zone == i)
        den[i, :, 0] += np.bincount(h[m].astype(int) % 24, n[m], 24)
        den[i, :, 1] += np.bincount(h[m].astype(int) % 24, minlength=24)
    if prev is not None:
        # alive now under the same name -> lived; the others of the last sample died; new ones are births of their "from"
        psq = np.full(CAP, -1, np.int64)
        psq[prev["slot"]] = prev["sq"]
        now = np.full(CAP, -1, np.int64)
        s = z["same"]
        now[z["slot"][s]] = z["sq"][s]
        a = prev["sq"]
        b = now[prev["slot"]]
        kids = np.bincount(z["src"][~s], minlength=CAP)[prev["slot"]]
        ok = land[a]
        dayside = ((prev["h"] >= 12)[a]).astype(int)
        for i in range(3):
            for q in (0, 1):
                m = ok & (prev["zone"][a] == i) & (dayside == q)
                ev[i, q] += [m.sum(), (b[m] < 0).sum(), kids[m].sum(), (b[m] >= 0).sum()]
        T = prev["tree"]
        edge_out = land & ~T & T[nbr].any(axis=1)
        edge_in = T & (land & ~T)[nbr].any(axis=1)
        lived = b >= 0
        for q in (0, 1):
            m = lived & edge_out[a] & (dayside == q)
            cross[q, 0] += [m.sum(), T[b[m]].sum()]
            m = lived & edge_in[a] & (dayside == q)
            cross[q, 1] += [m.sum(), (land & ~T)[b[m]].sum()]
    prev = dict(slot=z["slot"], sq=z["sq"].astype(np.int64), tree=tree, zone=zone, h=h)
if PART == "rates":
  show("creatures per square by hour after sunset: on trees, 1 to 8 squares away, farther", den[:, :, 0] / den[:, :, 1])
  rate = np.stack([ev[:, :, 1] / ev[:, :, 0], ev[:, :, 2] / ev[:, :, 0]], 2) * 100
  show("night: deaths a day, births a day (per creature) for trees, near, far", rate[:, 0])
  show("day:   the same", rate[:, 1])
  show("crossing in 43 steps, night then day: from just outside in, from just inside out", cross[:, :, 1] / cross[:, :, 0])
  print("    seen", cross[:, :, 0].astype(int).tolist())

# ---- 2. fixed groups: everyone on the night side at a start, followed for whole days
NAMES = ["trees", "near", "far", "lowland"]
last = len(files) - 1
for start in ([] if PART == "rates" else [int(PART)]):
    a = load(start)
    ha, tree = hours(a["t"]), a["cover"] & land
    d = r.dist(tree, nbr, 10)
    zone = np.where(~land, 3, np.where(tree, 0, np.where(d <= 8, 1, 2)))
    A = np.zeros(CAP, np.int64) - 1
    A[a["slot"]] = a["sq"]
    deep = (ha > 2) & (ha < 10)
    size = np.array([(deep[a["sq"]] & (zone[a["sq"]] == i)).sum() for i in range(4)])
    print("\nGROUPS fixed at day %.2f, 2 to 10 hours after sunset: %s" % (a["t"] / 4300, dict(zip(NAMES, size.tolist()))))
    anc, still = np.arange(CAP), np.ones(CAP, bool)
    for k in range(start + 1, last + 1):
        z = load(k)
        na, ns = np.zeros(CAP, np.int64), np.zeros(CAP, bool)
        na[z["slot"]] = anc[z["src"]]
        ns[z["slot"]] = z["same"] & still[z["src"]]
        anc, still = na, ns
        if (k - start) % 25 == 0 and k - start in (25, 50, 75, 100, 200, 300, 400):
            sq = z["sq"].astype(np.int64)
            fa = A[anc[z["slot"]]]                    # the square of the ancestor at the start
            assert (fa >= 0).all()
            hn, tr = hours(z["t"]), z["cover"] & land
            dn = r.dist(tr, nbr, 10)
            zn = np.where(~land, 3, np.where(tr, 0, np.where(dn <= 8, 1, 2)))
            far = np.arccos(np.clip((cen[sq] * cen[fa]).sum(1), -1, 1)) / STEP
            print("  +%.2f day" % ((k - start) / DAY))
            for i in range(4):
                g = deep[fa] & (zone[fa] == i)
                me = still[z["slot"]][g].sum()
                print("    from %-7s same creatures left %6d (%.2f%%)  offspring per founder %.2f  now on: " % (NAMES[i], me, 100 * me / size[i], (g.sum() - me) / size[i])
                      + " ".join("%s %.0f%%" % (NAMES[j], 100 * (zn[sq[g]] == j).mean()) for j in range(4))
                      + "  founders with offspring %.1f%%  distance %.0f (middle), %.0f (9 of 10)" % (
                          100 * np.unique(anc[z["slot"]][g]).size / size[i], np.median(far[g]), np.percentile(far[g], 90)))
            if (k - start) % DAY == 0:
                dk = (hn > 2) & (hn < 10)
                for j in range(3):
                    m = dk[sq] & (zn[sq] == j)
                    f = fa[m]
                    ring = np.zeros(4)
                    for i in range(4):
                        ring[i] = (zone[f] == i).mean()
                    print("    on the night side now, on %-5s (%d): ancestors were on " % (NAMES[j], m.sum())
                          + " ".join("%s %.0f%%" % (NAMES[i], 100 * ring[i]) for i in range(4))
                          + "; within 10 squares of here %.0f%%; trees and within 10 %.0f%%" % (100 * (far[m] <= 10).mean(), 100 * ((far[m] <= 10) & (zone[f] == 0)).mean()))
    sys.stdout.flush()
if PART == "rates":
    np.savez(r.DATA + "/follow.npz", den=den, ev=ev, cross=cross)
