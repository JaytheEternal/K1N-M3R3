# F3-lite check (spec BP-1 v1.7): (1) the old 23 columns of every F3 rerun row match F4's CSV byte for byte (an 8-day
# arm has no row at F4's partial end row t0 + 4 days, so that one row is skipped and named); (2) per-guild food / harm /
# births / deaths sum to the row totals; (3) seed 8 "persists" if g3 >= 1,000 on every row of days 7-8 at hz 1/4
# (bd.day_rows, both ends included), else "slow extinction". Also prints a per-day table of the new columns.
# Usage (from Kinmere): python -B PROJECTS/f3_check.py
import csv
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gpu"))
import bp_detect as bd   # noqa: E402  (day_rows, DAY)

PAIRS = {8: ("runs/bp-f4-s8", "runs/bp-f3-s8"), 9: ("runs/bp-f4-s9", "runs/bp-f3-s9")}
ARMS = ("hz0", "hz16384")
G = ("g0", "g1", "g2", "g3", "gen")
OLD = 23


def lines(path):
    with open(path) as fh:
        return fh.read().splitlines()


def dicts(path):
    with open(path, newline="") as fh:
        return [{k: num(v) for k, v in r.items()} for r in csv.DictReader(fh)]


def num(v):
    try:
        return int(v)
    except ValueError:
        return float(v)


bad = []
for seed, (f4, f3) in PAIRS.items():
    for arm in ARMS:
        a = lines(os.path.join(f4, arm + ".csv"))
        b = [",".join(x.split(",")[:OLD]) for x in lines(os.path.join(f3, arm + ".csv"))]
        tb = {x.split(",")[0]: x for x in b}
        skipped = []
        for k, x in enumerate(a):
            t = x.split(",")[0]
            if t not in tb:
                if k == len(a) - 1 and len(b) > len(a):
                    skipped.append(t)
                    continue
                bad.append("seed %d %s: F4 row t=%s missing in F3" % (seed, arm, t))
            elif tb[t] != x:
                bad.append("seed %d %s: row t=%s differs" % (seed, arm, t))
        print("seed %d %s: %d F4 rows, %d F3 rows, byte check %s%s" % (
            seed, arm, len(a), len(b), "OK" if not [m for m in bad if m.startswith("seed %d %s" % (seed, arm))]
            else "FAIL", (" (skipped F4 end row t=%s)" % skipped[0]) if skipped else ""))
        rs = dicts(os.path.join(f3, arm + ".csv"))
        for r in rs:
            for key, tot in (("food_", "food"), ("harm_", "harm"), ("births_", "births"), ("deaths_", "deaths")):
                s = sum(r[key + g] for g in G)
                if s != r[tot]:
                    bad.append("seed %d %s t=%d: sum %s* %d != %s %d" % (seed, arm, r["t"], key, s, tot, r[tot]))
        t0 = rs[0]["t"]
        ndays = round((rs[-1]["t"] - t0) / bd.DAY)
        print("  day  n_g3   food_g3/n  harm_g3/n  births_g3  deaths_g3  harm/food_g3  stock1  stock3")
        for d in range(1, ndays + 1):
            dr = bd.day_rows(rs, t0, d)[1:]   # the rows inside day d (not the row that ended day d-1)
            n3 = sum(r["n_g3"] for r in dr) / len(dr)
            f = sum(r["food_g3"] for r in dr)
            h = sum(r["harm_g3"] for r in dr)
            print("  %3d %6.0f %10.0f %10.0f %10d %10d %12.3f %.3g %.3g" % (
                d, n3, f / max(n3, 1) / len(dr), h / max(n3, 1) / len(dr), sum(r["births_g3"] for r in dr),
                sum(r["deaths_g3"] for r in dr), h / f if f else float("nan"), dr[-1]["stock1"], dr[-1]["stock3"]))
        if seed == 8 and arm == "hz16384" and ndays >= 8:
            rows78 = bd.day_rows(rs, t0, 7) + bd.day_rows(rs, t0, 8)[1:]
            low = min(r["n_g3"] for r in rows78)
            print("  SEED 8 VERDICT (registered): %s (lowest g3 on days 7-8 = %d over %d rows)" % (
                "PERSISTS" if low >= 1000 else "SLOW EXTINCTION", low, len(rows78)))
for m in bad[:20]:
    print("FAIL", m)
print("F3 CHECK " + ("OK" if not bad else "FAIL (%d)" % len(bad)))
