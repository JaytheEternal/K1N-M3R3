# bp_size.py -- BV2-S, the evolvable brain size study (spec BV2 V11, consult 21): the F5 day-0 worlds go on with the
# size gene free to step at each birth, on an upkeep cost ladder. Full senses, SLOW recipe mutation, split gate on.
# Run: python -B bp_size.py --branch ../runs/f5-s1/branch.npz --push ../runs/walk-s1/push.json --out ../runs/size-s1
#      [--days 16] [--hz16 0] [--cells free,c5,c20]
# Cells (name, grow16, bc16, blind drift):
#   free / c5 / c20            size evolves, a whole H16 brain costs 0 / 5 / 20 % of basal (H16 itself pays today's basal)
#   fixed                      size locked at 16, no upkeep = the F5 world itself (does evolving size change survival?)
#   free_drift / c20_drift     the brain push is replaced by the same slow blind drift for every creature (consult 23
#                              'drift'): size cannot act through the push, only through the split choice and upkeep
# Files per cell: NAME.csv (bp_ladder.track), NAME-size.csv (sizes per guild and row; no day-0 row: every brain is H16
# there), NAME-end.npz (every creature at the end), NAME-world.npz (the end world, to run on or watch; not for the drift
# cells, a save holds no headings), NAME.json (summary).
# Does a bigger brain pay? b16_g3 = births since the last row by g3 parents of size 16, c16_g3 = children of that size that
# joined g3. Deaths of a size = its count at the last row + c - its count now (report only; labels are renewed at rows).
import argparse
import ctypes
import csv
import gc as garbage
import json
import os

import numpy as np

import bp_detect as bd
import bp_ladder
import globe_cpu as gc
import savegame

CELLS = [("free", 256, 0, 0), ("c5", 256, 819, 0), ("c20", 256, 3277, 0), ("fixed", 0, 0, 0),
         ("free_drift", 256, 0, 1), ("c20_drift", 256, 3277, 1)]
SIZES = np.arange(4, 33, 4)
G5 = ("g0", "g1", "g2", "g3", "gen")
COLS = (["t"] + ["%s_%s" % (k, g) for g in G5
                 for k in ["n", "h", "hsd", "push", "spd_h", "push_h"] + ["%s%d" % (c, s) for c in "nbc" for s in SIZES]])


def creatures(w, births):
    """Label, size, speed, push size (squares per step) and energy of every living creature that has thought (this
    step's children have not)."""
    P = w.get_parts()
    old = P[gc.ROW_ALIVE] == 1
    lb = bp_ladder.birth_pairs(w, births)
    if len(lb):
        old[lb[:, 0]] = False
    a = np.flatnonzero(old)
    h = w.think_sizes()[a]
    assert np.isin(h, SIZES).all(), "a size outside 4..32: %s" % np.unique(h)
    o = w.last_outputs()[a, :2].astype(np.float64) * w.p.push_q / 65536.0
    v = np.hypot(P[gc.ROW_VU][a].astype(np.int32), P[gc.ROW_VV][a].astype(np.int32)) / 65536.0
    return dict(slot=a, lab=bd.guild_label(P, a), h=h, spd=v, push=np.hypot(o[:, 0], o[:, 1]),
                e=P[gc.ROW_E][a])


class Counted:
    """w.step plus births by the parent's size and children by their own size, per guild label."""

    def __init__(self, w):
        self.w, self.births = w, 0
        P = w.get_parts()
        self.lab = np.full(w.p.capacity, -1, np.int64)
        a = np.flatnonzero(P[gc.ROW_ALIVE] == 1)
        self.lab[a] = bd.guild_label(P, a)
        self.kids = np.zeros(0, np.int64)   # last step's children: they think, and so show their size, in this step
        self.zero()

    def zero(self):
        self.b = np.zeros((5, SIZES.size), np.int64)
        self.c = np.zeros((5, SIZES.size), np.int64)

    def add(self, T, slots, h):
        k = self.lab[slots] * SIZES.size + h[slots] // 4 - 1
        T += np.bincount(k[self.lab[slots] >= 0], minlength=T.size).reshape(T.shape)

    def step(self):
        r = type(self.w).step(self.w)
        self.births = r["births"]
        h = self.w.think_sizes()
        self.add(self.c, self.kids, h)
        lb = bp_ladder.birth_pairs(self.w, self.births)
        self.add(self.b, lb[:, 1], h)
        self.lab[lb[:, 0]] = self.lab[lb[:, 1]]
        self.kids = lb[:, 0]
        return r


def slope(x, y):
    """Change of y per 4 units of size x (nan when every size is the same)."""
    x = x / 4.0 - (x / 4.0).mean() if x.size else x
    s = float((x * x).sum())
    return float((x * y).sum()) / s if s > 0 else float("nan")


def size_row(w, count):
    c = creatures(w, count.births)
    row = dict(t=int(w.t))
    for g, s in enumerate(G5):
        m = c["lab"] == g
        h, some = c["h"][m], bool(m.any())
        row["n_" + s] = int(m.sum())
        row["h_" + s] = "%.4f" % (h.mean() if some else float("nan"))
        row["hsd_" + s] = "%.4f" % (h.std() if some else float("nan"))
        row["push_" + s] = "%.5f" % (c["push"][m].mean() if some else float("nan"))   # the brain's push, used or not
        row["spd_h_" + s] = "%.5f" % slope(h, c["spd"][m])
        row["push_h_" + s] = "%.5f" % slope(h, c["push"][m])
        for z in SIZES:
            row["n%d_%s" % (z, s)] = int((h == z).sum())
            row["b%d_%s" % (z, s)] = int(count.b[g, z // 4 - 1])
            row["c%d_%s" % (z, s)] = int(count.c[g, z // 4 - 1])
    count.zero()
    kids = count.lab[count.kids].copy()
    count.lab[:] = -1
    count.lab[c["slot"]] = c["lab"]
    count.lab[count.kids] = kids
    return row


def run_cell(branch, cell, days, hz16, steady, out):
    name, grow16, bc16, drift = cell
    w = bd.load(branch)
    w.set_bp_dials(bp_hz16=hz16, mut_sigma=bp_ladder.MUT)
    w.set_brain_size(grow16, bc16)
    if drift:
        w.set_brain_walk(1, steady)
    rows = []
    count = Counted(w)
    w.step = count.step   # track calls w.step
    fh = open(os.path.join(out, name + "-size.csv"), "w", newline="")
    wr = csv.DictWriter(fh, COLS)
    wr.writeheader()

    def on_row(_):
        rows.append(size_row(w, count))
        wr.writerow(rows[-1])
        fh.flush()
        return False

    r = bp_ladder.track(w, name, days, out, stop=on_row)
    fh.close()
    np.savez_compressed(os.path.join(out, name + "-end.npz"), **creatures(w, count.births))
    del w.step   # w -> count -> w is a loop: break it, or this world stays on the card when the next one loads
    if not drift:
        savegame.save(w, os.path.join(out, name + "-world.npz"))
    del w, count, on_row
    garbage.collect()
    a, z, s = r["rows"][0], r["rows"][-1], rows[-1]
    doc = dict(name=name, days=days, hz16=hz16, grow16=grow16, bc16=bc16, drift_q=steady if drift else 0,
               invalid=int(r["invalid"]), n_max=r["n_max"],
               kept=dict((g, round(100.0 * z["n_" + g] / max(1, a["n_" + g]), 1)) for g in G5),
               mean_h=dict((g, float(s["h_" + g]) if s["n_" + g] else None) for g in G5))
    with open(os.path.join(out, name + ".json"), "w") as f:
        json.dump(doc, f, indent=1)
    print("CELL", json.dumps(doc), flush=True)
    return doc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--branch", required=True)
    ap.add_argument("--push", default=None, help="push.json of bp_walk --measure for this seed (drift cells)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--days", type=float, default=16)
    ap.add_argument("--hz16", type=int, default=0)
    ap.add_argument("--cells", default="free,c5,c20,fixed")
    a = ap.parse_args()
    known = dict((c[0], c) for c in CELLS)
    want = [c.strip() for c in a.cells.split(",") if c.strip()]
    bad = [c for c in want if c not in known]
    if bad:
        ap.error("unknown cells " + ",".join(bad))
    steady = 0
    if any(known[c][3] for c in want):
        if a.push is None:
            ap.error("drift cells need --push")
        with open(a.push) as fh:
            steady = json.load(fh)["steady"]
    os.makedirs(a.out, exist_ok=True)
    if os.name == "nt":   # ask Windows not to sleep while this process runs (ends with it; the screen may turn off)
        ctypes.windll.kernel32.SetThreadExecutionState(ctypes.c_uint(0x80000001))
    for c in want:
        if os.path.exists(os.path.join(a.out, c + ".json")):   # a finished cell: a restart goes on with the rest
            print("SKIP", c, flush=True)
            continue
        run_cell(a.branch, known[c], a.days, a.hz16, steady, a.out)


if __name__ == "__main__":
    main()
