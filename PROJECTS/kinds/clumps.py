# clumps.py -- clumps of diets in one save, and the same for the idle waste recipe. python -B PROJECTS/kinds/clumps.py DATA_FOLDER
import glob
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "gpu"))
from bp_terrain import gap, ways

# four shares as a point in a regular tetrahedron; one unit = 100 points of diet moved from any food to any other
CORNER = np.array([[1, 1, 1], [1, -1, -1], [-1, 1, -1], [-1, -1, 1]]) / np.sqrt(8)
BIN, PAD, SIDE = .02, 8, 36 + 16


def cells(share):
    """grid cell of every creature, share = (4, n) adding up to 65536"""
    xyz = (share.T / 65536) @ CORNER + 1 / np.sqrt(8)
    return np.ravel_multi_index(np.minimum((xyz / BIN).astype(int) + PAD, SIDE - 1).T, (SIDE,) * 3)


def middle(cell):
    xyz = (np.array(np.unravel_index(cell, (SIDE,) * 3)) - PAD + .5) * BIN - 1 / np.sqrt(8)
    d = np.clip(xyz @ CORNER.T * 2 + .25, 0, None)      # back to shares: the corners form an even frame
    return d / d.sum()


def smooth(count, sigma):
    x = np.arange(-PAD, PAD + 1)
    k = np.exp(-.5 * (x * BIN / sigma) ** 2)
    out = count.reshape((SIDE,) * 3).astype(float)
    for ax in range(3):
        out = np.apply_along_axis(np.convolve, ax, out, k / k.sum(), "same")
    return out.ravel()


STEPS = np.array([(a, b, c) for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1) if (a, b, c) != (0, 0, 0)]) @ [SIDE * SIDE, SIDE, 1]


def clumps(dens, ratio=2.):
    """for every cell the peak it belongs to; a peak less than ratio times its pass joins the higher one"""
    top, seen = np.arange(dens.size), np.zeros(dens.size, bool)

    def find(c):
        while top[c] != c:
            top[c] = top[top[c]]
            c = top[c]
        return c
    order = np.argsort(-dens, kind="stable")
    for c in order[:np.count_nonzero(dens > 0)]:
        near = c + STEPS
        near = near[(near >= 0) & (near < dens.size)]
        near = near[seen[near]]
        peaks = sorted({find(q) for q in near}, key=lambda q: (-dens[q], q))
        seen[c] = True
        if peaks:
            for q in peaks[1:]:
                if dens[q] < ratio * dens[c]:
                    top[q] = peaks[0]
            top[c] = find(near[np.argmax(dens[near])])           # uphill, not to the highest peak around
    return np.array([find(c) for c in range(dens.size)])


def one(job):
    path, gene, sigma = job
    z = np.load(path)
    share = z[gene].astype(np.int64)
    way, cell, fam = ways(share), cells(share), z["fam"]
    peak = clumps(smooth(np.bincount(cell, minlength=SIDE ** 3), sigma))[cell]
    all4 = way == 4
    out = []
    for q in np.unique(peak[all4]):
        m = peak == q
        part = (m & all4).sum() / all4.sum()
        if part >= .10:
            out.append(dict(id=int(q), part=float(part), peak=middle(q).tolist(), mean=(share[:, m & all4].mean(axis=1) / 65536).tolist(),
                            labels=(np.bincount(way[m], minlength=5) / m.sum()).tolist(), size=int(m.sum()),
                            low=float(z["low"][m & all4].mean()), fams=int(np.unique(fam[m & all4]).size),
                            topfam=float(np.bincount(fam[m & all4]).max() / (m & all4).sum())))
    out.sort(key=lambda r: -r["part"])
    pairs = [[1 - gap(fam[(peak == a["id"]) & all4], fam[(peak == b["id"]) & all4]) for b in out] for a in out]
    # what is in the box: distance to the lines, in points of share
    a = share[:, all4] / 655.36
    toown = np.min([np.maximum(80 - a[i] - a[j], (np.maximum(a[k], a[m]) - np.minimum(a[i], a[j])) / 2)
                    for i, j, k, m in ((0, 1, 2, 3), (2, 3, 0, 1))], axis=0)     # the pair must reach 80 and be the two largest
    line = dict(waste=float((a[1] + a[3] >= 70).mean()), grass=float((a[0] >= 70).mean()), plains=float((a[2] >= 70).mean()),
                own=float((toown <= 5).mean()))
    line["any"] = float(((a[1] + a[3] >= 70) | (a[0] >= 70) | (a[2] >= 70) | (toown <= 5)).mean())
    foods = np.bincount((a >= 15).sum(axis=0), minlength=5) / a.shape[1]
    return dict(file=os.path.basename(path), t=int(z["t"]), N=int(z["N"]), gene=gene, sigma=sigma, alive=int(way.size), every=float(all4.mean()),
                clumps=out, overlap=pairs, line=line, foods=foods.tolist(), fams=int(np.unique(fam[all4]).size))


if __name__ == "__main__":
    d = sys.argv[1]
    files = sorted(glob.glob(d + "/diet-N*.npz"))
    jobs = [(f, g, s) for f in files for g in ("diet", "recipe") for s in (.03, .02, .045)]
    with ProcessPoolExecutor(5) as ex:
        res = list(ex.map(one, jobs))
    json.dump(res, open(d + "/clumps.json", "w"))
