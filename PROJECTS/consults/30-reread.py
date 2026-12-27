# 30-reread.py -- consult 30. Reads the daily gene files of stage 1 again. Reads only, numpy only, no graphics card, no new run.
# Usage: python -B 30-reread.py OUT.json RUN [RUN ...]     RUN = folder/name, files are RUN-genes-dDD.npz (days 0..16)
# Per run, day (1..16), way of life and gene:
#   within = the study's own reading (creatures of one day-old line and one way of life), split into
#            all descendants / the creature itself still alive / the others (its offspring's line)
#   across = the same slope over all creatures of the way of life, families included
import json, os, sys
from multiprocessing import Pool
import numpy as np
W = 5

def load(run, d):
    with np.load("%s-genes-d%02d.npz" % (run, d), allow_pickle=False) as z:
        return {k: z[k] for k in ("slot", "line", "genes", "way", "low")}

def sums(x, y, way):
    """num and den per way for every gene: sum of x*y and of x*x"""
    n = np.stack([np.bincount(way, x[:, g] * y, W) for g in range(x.shape[1])], 1)
    return n.round(5).tolist()

def center(v, grp, cnt):
    return v - (np.bincount(grp, v, cnt.size) / cnt)[grp]

def one(run):
    out, A = [], load(run, 0)
    for d in range(1, 17):
        B = load(run, d)
        slot, way = A["slot"].astype(np.int64), A["way"].astype(np.int64)
        G = A["genes"] / 65536.0
        top = int(max(slot.max(), B["slot"].max(), B["line"].max())) + 1
        kids = np.bincount(B["line"].astype(np.int64), minlength=top)[slot].astype(float)
        self_ = np.zeros(top); s = B["slot"].astype(np.int64); self_[s[B["line"] == s]] = 1   # a reused slot can rarely fool this
        alive = self_[slot]
        _, grp = np.unique(A["line"].astype(np.int64) * 8 + way, return_inverse=True)
        cnt = np.bincount(grp).astype(float)
        x = np.stack([center(G[:, g], grp, cnt) for g in range(10)], 1)
        wn = np.bincount(way, minlength=W).astype(float)
        xa = np.stack([center(G[:, g], way, np.maximum(wn, 1)) for g in range(10)], 1)
        back = np.full(top, 9); back[slot] = way
        frm = back[B["line"].astype(np.int64)]
        sw = np.zeros((W, W), int); ok = frm < W
        np.add.at(sw, (frm[ok], B["way"][ok].astype(int)), 1)
        r = dict(day=d, n=wn.tolist(), desc=(np.bincount(way, kids, W) / np.maximum(wn, 1)).tolist(),
                 desc_var=(np.bincount(way, kids ** 2, W) / np.maximum(wn, 1)).tolist(),
                 alive=(np.bincount(way, alive, W) / np.maximum(wn, 1)).tolist(),
                 mean=[(np.bincount(way, G[:, g], W) / np.maximum(wn, 1)).round(5).tolist() for g in range(10)],
                 den=[np.bincount(way, x[:, g] ** 2, W).round(4).tolist() for g in range(10)],
                 all=sums(x, kids, way), alive_num=sums(x, alive, way),
                 across=sums(xa, kids, way), across_den=[np.bincount(way, xa[:, g] ** 2, W).round(4).tolist() for g in range(10)],
                 switch=sw.tolist())
        for side in (0, 1):
            m = A["low"] == side
            r["all_low%d" % side] = sums(x[m], kids[m], way[m])
            r["den_low%d" % side] = [np.bincount(way[m], x[m, g] ** 2, W).round(4).tolist() for g in range(10)]
        out.append(r); A = B
    wn = np.bincount(A["way"].astype(int), minlength=W).astype(float)
    last = [(np.bincount(A["way"].astype(int), A["genes"][:, g] / 65536.0, W) / np.maximum(wn, 1)).round(5).tolist() for g in range(10)]
    extra = {}
    for f in (run + ".csv", run + "-ladder.csv"):
        if os.path.exists(f):
            with open(f) as h:
                head = h.readline().strip().split(","); rows = [l.strip().split(",") for l in h]
            keep = [c for c in head if c in ("t", "day", "n", "n_live", "births", "deaths") or "birth" in c]
            extra[os.path.basename(f)] = dict(cols=keep, rows=[[r[head.index(c)] for c in keep] for r in rows][::10])
    return dict(run=os.path.basename(run), days=out, last_mean=last, last_n=wn.tolist(), table=extra)

if __name__ == "__main__":
    with Pool(2) as p:
        res = p.map(one, sys.argv[2:])
    with open(sys.argv[1], "w") as f:
        json.dump(res, f)
    for r in res:   # check line: must equal the "effect in every world" of gene_report.py for gene 0
        n = np.array([d["all"] for d in r["days"][1:]]).sum(0)[:, 0]; q = np.array([d["den"] for d in r["days"][1:]]).sum(0)[0]
        print(r["run"], "gene 0, days 2-16:", (n / np.maximum(q, 1e-12)).round(4))
