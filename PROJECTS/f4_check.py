# F4 check (spec BP-1 v1.6): per seed, g3's last-day share of web B at hz 1/4 vs hz 0 (cons_B from d4.json),
# F1 web B ch3 capacity (a3_B x web B count, last-day mean) and the F2 guard on the hz 0 arm.
# Usage (from Kinmere): python -B PROJECTS/f4_check.py
import csv
import json
import os

DAY = 4300
RUNS = {1: "runs/bp-d4-v15", 7: "runs/bp-f4-s7", 8: "runs/bp-f4-s8", 9: "runs/bp-f4-s9"}


def rows(path):
    with open(path, newline="") as fh:
        return [{k: float(v) for k, v in r.items()} for r in csv.DictReader(fh)]


def last_day(rs):
    t_end = rs[-1]["t"]
    return [r for r in rs if r["t"] >= t_end - DAY]


def mean(xs):
    return sum(xs) / len(xs) if xs else float("nan")


def cap_B(rs):
    return mean([r["a3_B"] * (r["n_g2"] + r["n_g3"]) for r in last_day(rs)])


out = []
for seed, d in RUNS.items():
    if not os.path.exists(os.path.join(d, "d4.json")):
        print("seed %d: no d4.json yet" % seed)
        continue
    j = json.load(open(os.path.join(d, "d4.json")))
    lad = {e["hz16"]: e for e in j["ladder"]}
    z, q = rows(os.path.join(d, "hz0.csv")), rows(os.path.join(d, "hz16384.csv"))
    t_end = z[-1]["t"]
    early = [r for r in z if r["t"] < t_end - DAY]   # F2: before the hz 0 arm's last day
    lows = {}
    for g in range(4):
        m = min(r["n_g%d" % g] / r["n_alive"] for r in early)
        lows["g%d" % g] = round(m, 4)
    f2_lost = [g for g, m in lows.items() if m < 0.02]
    c0, c4 = lad[0]["cons_B"], lad[16384]["cons_B"]
    ratio = c4 / c0 if c0 else float("nan")
    holds = c0 > 0 and c4 < 0.1 * c0
    e = dict(seed=seed, day0=j["day0_shares"], cons_B_hz0=c0, cons_B_q=c4, ratio=ratio, holds=holds,
             f2_min_share_hz0=lows, f2_lost=f2_lost, capB_hz0=cap_B(z), capB_q=cap_B(q),
             capB_ratio=cap_B(q) / cap_B(z), n_ratio=lad[16384]["mean_n"] / lad[0]["mean_n"],
             harm_ratio_q=lad[16384]["harm_ratio"], cons_A_hz0=lad[0]["cons_A"], cons_A_q=lad[16384]["cons_A"],
             g3_end_q=z and q[-1]["n_g3"], g3_end_hz0=z[-1]["n_g3"],
             verdicts={h: (lad[h]["P1"], lad[h]["P2"], lad[h]["P3"]) for h in lad},
             cap_reached=j.get("cap_reached"), invalid=j.get("invalid"))
    out.append(e)
    print("seed %d day0 %s" % (seed, {k: round(v, 3) for k, v in j["day0_shares"].items()}))
    print("  cons_B hz0 %.4f  1/4 %.4f  ratio %.3f  F4 %s | F2 hz0 min shares %s lost %s" %
          (c0, c4, ratio, "HOLDS" if holds else "FAILS", lows, f2_lost or "none"))
    print("  F1 web B ch3 capacity hz0 %.0f  1/4 %.0f  (%.0f%%) | mean n 1/4 / hz0 %.2f | harm/food %.3f | "
          "cons_A %.3f -> %.3f | g3 end hz0 %d 1/4 %d | cap %s invalid %s" %
          (e["capB_hz0"], e["capB_q"], 100 * e["capB_ratio"], e["n_ratio"], e["harm_ratio_q"],
           e["cons_A_hz0"], e["cons_A_q"], e["g3_end_hz0"], e["g3_end_q"], e["cap_reached"], e["invalid"]))
json.dump(out, open("runs/bp-f4-check.json", "w"), indent=1)
