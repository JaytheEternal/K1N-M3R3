# gene_report.py -- spec GENES "The reading": did a gene help? It reads the daily files bp_terrain writes and says
# whether the gene of a world sits away from the idle genes of the same worlds, by how much, and in which way.
# Only numpy, csv, argparse, os and sys: nothing here imports wgpu or a world module (spec GENES).
import argparse
import csv
import os
import sys

import numpy as np

import study_page

WAYS = ("waste", "sun0", "sun2", "own", "broad")   # spec GENES: the ways() classes, in the order of the table
MIN_N = 4000    # spec GENES: a way with fewer creatures says nothing
Z = 3.5         # spec GENES: the bar is z standard errors of the idle genes
LAST_LINE = "Extra descendants a day for a gene of 1 against 0."


def _path(folder, name, day):
    """spec GENES: the name of one daily file of one world."""
    return os.path.join(folder, "%s-genes-d%02d.npz" % (name, int(day)))


def load_day(folder, name, day):
    """spec GENES: the arrays of one day of one world; a missing file names itself."""
    path = _path(folder, name, day)
    longer = _path(folder, name + "-x", day)   # spec GENES: bp_terrain --extend writes its days under NAME-x
    if not os.path.exists(path) and os.path.exists(longer):
        path = longer
    if not os.path.exists(path):
        raise FileNotFoundError("no gene file %s" % path)
    with np.load(path, allow_pickle=False) as z:
        return dict((k, z[k]) for k in z.files)


def day_sums(A, B):
    """spec GENES: the reading of one gene against descendants, in every way, without a loop over creatures.
    A = the file of the day before, B = the file of the day; desc[i] = how many of B carry A's slot i as a label.
    A group is the creatures of A with the same (line, way); x and y are their gene and their descendants, with
    the group's mean taken off. num[way, g] = sum x * y, den[way, g] = sum x * x, over the creatures of that way."""
    slot = np.asarray(A["slot"], dtype=np.int64)
    genes = np.asarray(A["genes"], dtype=np.float64) / 65536.0
    line = np.asarray(A["line"], dtype=np.int64)
    way = np.asarray(A["way"], dtype=np.int64)
    kids = np.bincount(np.asarray(B["line"], dtype=np.int64),
                       minlength=int(slot.max(initial=0)) + 1).astype(np.float64)
    desc = kids[slot]
    key = line * 8 + way   # spec GENES: one number per (line, way) group
    _, grp = np.unique(key, return_inverse=True)
    ng = int(grp.max(initial=0)) + 1
    cnt = np.bincount(grp, minlength=ng).astype(np.float64)
    gsum = np.empty((ng, 10), dtype=np.float64)
    for g in range(10):
        gsum[:, g] = np.bincount(grp, weights=genes[:, g], minlength=ng)
    dsum = np.bincount(grp, weights=desc, minlength=ng).astype(np.float64)
    x = genes - gsum[grp] / cnt[grp][:, None]
    y = (desc - dsum[grp] / cnt[grp])[:, None]
    num = np.zeros((5, 10), dtype=np.float64)
    den = np.zeros((5, 10), dtype=np.float64)
    for wi in range(5):
        m = way == wi
        num[wi] = (x[m] * y[m]).sum(axis=0)
        den[wi] = (x[m] ** 2).sum(axis=0)
    return num, den


def _ratio(num, den):
    """spec GENES: num / den, nan where a way has no spread to read."""
    return np.divide(num, den, out=np.full(num.shape, np.nan), where=den != 0.0)


def world_read(folder, name, first=2, last=16):
    """spec GENES: the reading of a world over the days first..last. effect = the summed num over the summed den,
    plain = the mean gene of every way on the last day, n = the creatures of every way, daily = every day's num/den."""
    days = list(range(int(first), int(last) + 1))
    num = np.zeros((5, 10), dtype=np.float64)
    den = np.zeros((5, 10), dtype=np.float64)
    daily = np.zeros((len(days), 5, 10), dtype=np.float64)
    for i, d in enumerate(days):
        n_, d_ = day_sums(load_day(folder, name, d - 1), load_day(folder, name, d))
        num += n_
        den += d_
        daily[i] = _ratio(n_, d_)
    last_day = load_day(folder, name, int(last))
    way = np.asarray(last_day["way"], dtype=np.int64)
    genes = np.asarray(last_day["genes"], dtype=np.float64) / 65536.0
    plain = np.full((5, 10), np.nan, dtype=np.float64)
    n = np.zeros(5, dtype=np.int64)
    for wi in range(5):
        m = way == wi
        n[wi] = int(m.sum())
        if n[wi]:
            plain[wi] = genes[m].sum(axis=0) / float(n[wi])
    return dict(effect=_ratio(num, den), plain=plain, n=n, daily=daily)


def verdict(worlds, gene, idle, z=Z, min_n=MIN_N):
    """spec GENES: one dict per way. gap = the gene against the mean of the idle genes; bar = z times the standard
    error of that; se = the gap in standard errors; plain = the same difference in plain genes."""
    idle = [int(g) for g in idle]
    k = len(worlds)
    rows = []
    for wi, way in enumerate(WAYS):
        eff = np.array([np.asarray(w["effect"][wi], dtype=np.float64) for w in worlds])
        pl = np.array([np.asarray(w["plain"][wi], dtype=np.float64) for w in worlds])
        n = int(min(int(w["n"][wi]) for w in worlds))
        base = eff[:, idle].mean(axis=1)
        gap = float(np.mean(eff[:, int(gene)] - base))
        sd = float(np.sqrt(np.mean(np.var(eff[:, idle], axis=1, ddof=1))))
        bar = float(z * sd * np.sqrt((1.0 + 1.0 / len(idle)) / float(k)))
        plain = float(np.mean(pl[:, int(gene)] - pl[:, idle].mean(axis=1)))
        se = float(gap / (bar / z)) if bar > 0.0 else float("nan")
        if n < min_n:
            word = "no test"
        elif np.isnan(gap) or not (abs(gap) >= bar and bar > 0.0):
            word = "not shown"
        elif gap * plain <= 0.0:
            word = "not settled"
        elif k >= 4:
            word = "chosen" if gap > 0.0 else "rejected"
        else:
            word = "sign for" if gap > 0.0 else "sign against"
        rows.append(dict(way=way, n=n, gap=gap, sd=sd, bar=bar, se=se, plain=plain, word=word))
    return rows


def _idle_list(text):
    """spec GENES: the idle list back as text, "2-9" and "1,3,5" both read."""
    out = []
    for part in str(text).split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            lo, hi = part.split("-")
            out.extend(range(int(lo), int(hi) + 1))
        else:
            out.append(int(part))
    return sorted(set(out))


def _selftest():
    """spec GENES: six creatures in two groups, with the num and the den written out by hand underneath."""
    import tempfile
    import kin_tmp; kin_tmp.use()
    folder = tempfile.mkdtemp(prefix="genes_selftest_")
    slot = np.array([1, 2, 3, 4, 5, 6], np.int32)
    line = np.array([10, 10, 10, 11, 11, 11], np.uint32)
    way = np.array([0, 0, 0, 1, 1, 1], np.uint8)
    genes = np.zeros((6, 10), np.uint32)
    genes[:3, 0] = (0, 1000, 2000)
    genes[3:, 0] = (4000, 5000, 6000)
    labels = np.array([1, 1, 2, 4, 5, 5], np.uint32)   # spec GENES: the day after, slot 1 has two descendants, slot 3 none
    for day, lab in ((0, line), (1, labels)):
        np.savez(_path(folder, "st", day), slot=slot, line=lab, genes=genes, way=way,
                 low=np.zeros(6, np.uint8), day=np.array(day, np.int64), t=np.array(day * 10, np.int64))
    got = world_read(folder, "st", 1, 1)
    # x = -1000, 0, 1000 in both groups; y = 1, 0, -1 in the first and 0, 1, -1 in the second
    hand = [-2000.0 * 65536.0 / 2000000.0, -1000.0 * 65536.0 / 2000000.0]
    ok = (np.allclose(got["effect"][:2, 0], hand, atol=1e-9)
          and int(got["n"][0]) == 3 and int(got["n"][1]) == 3 and int(got["n"][2]) == 0
          and np.isnan(got["effect"][2, 0]) and np.isnan(got["daily"][0, 2, 0])
          and abs(got["plain"][0, 0] - 1000.0 / 65536.0) < 1e-12)
    try:
        world_read(folder, "st", 1, 3)
        ok = False
    except FileNotFoundError:
        pass
    words = [r["word"] for r in verdict([got] * 2, 0, [1])]
    print("GENE REPORT SELFTEST OK" if ok else "GENE REPORT SELFTEST FAILED %s %s" % (words, got["effect"]))
    return 0 if ok else 1


def main():
    why = study_page.pop_open_anyway(sys.argv)
    ap = argparse.ArgumentParser(description="spec GENES: the reading of a gene against the idle genes")
    ap.add_argument("worlds", nargs="+", help="NAME-PATH: a folder and the name of a world")
    ap.add_argument("--gene", type=int, default=0, help="the gene under test")
    ap.add_argument("--idle", default="2-9", help='the idle genes, "2-9" or "1,3,5"')
    ap.add_argument("--first", type=int, default=2, help="the first day read")
    ap.add_argument("--last", type=int, default=16, help="the last day read")
    ap.add_argument("--csv", default=None, help="write the rows of verdict to this file")
    a = ap.parse_args()
    idle = _idle_list(a.idle)
    if len(idle) < 2 or not all(0 <= g < 10 for g in idle + [a.gene]):
        ap.error("genes are 0..9 and at least two must be idle")
    if a.gene in idle:
        ap.error("--gene %d stands in the idle list %s" % (a.gene, a.idle))
    runs = [p + end for p in a.worlds for end in ("", "-x")]
    if why is None:   # the numbers wait for the bets and for what Jay saw in the films
        study_page.require_open(runs)
    else:
        study_page.note_opened(a.worlds, why)
    worlds = []
    for p in a.worlds:
        folder, name = os.path.split(p)
        worlds.append(world_read(folder or ".", name, a.first, a.last))
    rows = verdict(worlds, a.gene, idle)
    eff = [[float(np.asarray(w["effect"][wi][a.gene], dtype=np.float64)) for w in worlds] for wi in range(5)]
    print("GENE REPORT %d worlds, days %d..%d, gene %d, idle %s" % (
        len(worlds), a.first, a.last, a.gene, ",".join(str(g) for g in idle)))
    print("way      creatures  effect against idle       bar   standard errors  plain gap  word")
    for wi, r in enumerate(rows):
        print("%-8s %9d  %19.4f  %9.4f  %15.4f %10.4f  %s"
              % (r["way"], r["n"], r["gap"], r["bar"], r["se"], r["plain"], r["word"]))
        print("          effect in every world: " + "  ".join("%.4f" % e for e in eff[wi]))
    if a.csv:
        with open(a.csv, "w", newline="") as fh:
            wr = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            wr.writeheader()
            for r in rows:
                wr.writerow(r)
    print(LAST_LINE)


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        raise SystemExit(_selftest())
    main()
