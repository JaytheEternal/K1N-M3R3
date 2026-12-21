"""Brain gate read-out (runs/brain_gate/GATE.md, rules fixed before the run). Writes runs/brain_gate/RESULT.md.
  python -B proofwork/bg_analyze.py
"""
import csv
import glob
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.environ.get("BG_DIR") or os.path.normpath(os.path.join(HERE, "..", "runs", "brain_gate"))


def rows(path):
    with open(path, newline="") as fh:
        return [{k: float(v) for k, v in r.items()} for r in csv.DictReader(fh)]


def last(arm, s):
    p = os.path.join(D, "%s_s%d" % (arm, s), "samples.csv")
    if not os.path.exists(p):
        return None, None
    rr = rows(p)
    return rr, rr[-1]


def drift(arm, s):
    p = os.path.join(D, "%s_s%d" % (arm, s), "drift.csv")
    if not os.path.exists(p):
        return None
    with open(p, newline="") as fh:
        return next(csv.DictReader(fh))


seeds = sorted({int(os.path.basename(x).split("_s")[1]) for x in glob.glob(os.path.join(D, "s1_s*"))})
L = ["# Brain gate RESULT (read with the rules in GATE.md, fixed before the run)\n"]
L.append("| seed | S1: S day 4 | SCR: S day 4 | delta | S1 mean response | S1 std S | chemo S1 / SCR | top share S1 / SCR | "
         "families S1 / SCR | drift S1 mean / abs | ledger err |")
L.append("|---|---|---|---|---|---|---|---|---|---|---|")
deltas, means, breaks = [], [], []
for s in seeds:
    r1, a1 = last("s1", s)
    r2, a2 = last("scr", s)
    if a1 is None or a2 is None:
        L.append("| %d | missing run |" % s)
        continue
    d1, d2 = drift("s1", s), drift("scr", s)
    delta = a1["S"] - a2["S"]
    deltas.append(delta)
    means.append(a1["mean_r_weighted"])
    day1 = [r for r in r1 if abs(r["day"] - 1.0) < 1e-9]
    if day1 and day1[0]["top_share"] > 0.5:
        breaks.append("seed %d: one family > 50%% at day 1 (S1)" % s)
    if d1 and abs(float(d1["mean_drift"])) > 0.5:
        breaks.append("seed %d: S1 drift %+.2f > 0.5 units" % (s, float(d1["mean_drift"])))
    if a1["max_abs_error"] or a2["max_abs_error"]:
        breaks.append("seed %d: ledger error" % s)
    L.append("| %d | %+.3f | %+.3f | %+.3f | %+.3f | %+.2f | %+.4f / %+.4f | %.3f / %.3f | %d / %d | %s | %d / %d |" % (
        s, a1["S"], a2["S"], delta, a1["mean_r_weighted"], a1["S_std"], a1["chemo_index"], a2["chemo_index"],
        a1["top_share"], a2["top_share"], a1["families"], a2["families"],
        ("%+.2f / %.2f" % (float(d1["mean_drift"]), float(d1["mean_abs_drift"]))) if d1 else "-",
        a1["max_abs_error"], a2["max_abs_error"]))
n = len(deltas)
pos = sum(1 for x in deltas if x > 0)
mean_s1 = float(np.mean(means)) if means else 0.0
if n == 8 or n == 12:
    need = 7 if n == 8 else 10
    if pos >= need and mean_s1 >= 1.5:
        verdict = "GO"
    elif pos >= need:
        verdict = "REWORK-CHECK (direction right, response < +1.5 units)"
    elif n == 8 and pos == 6:
        verdict = "BORDERLINE: run 4 more paired seeds"
    elif n == 12 and pos in (8, 9):
        verdict = "REWORK-CHECK (still borderline at 12 seeds)"
    else:
        verdict = "NO-GO"
else:
    verdict = "INCOMPLETE (%d paired seeds; the gate needs 8)" % n
L.append("")
L.append("delta > 0 in %d / %d seeds; mean S1 response %+.3f units (GO needs >= +1.5); mean delta %+.3f" % (
    pos, n, mean_s1, float(np.mean(deltas)) if deltas else 0.0))
L.append("READ-RULE FLAGS: " + ("; ".join(breaks) if breaks else "none"))
L.append("VERDICT: " + verdict)
L.append("\n## Selection differential over time (mean over seeds)\n")
L.append("| day | S1 S | SCR S | S1 chemo | SCR chemo | S1 alive | SCR alive |")
L.append("|---|---|---|---|---|---|---|")
by = {}
for arm in ("s1", "scr"):
    for s in seeds:
        rr, _ = last(arm, s)
        for r in rr or []:
            by.setdefault((arm, round(r["day"], 2)), []).append(r)
for day in sorted({k[1] for k in by}):
    a, b = by.get(("s1", day), []), by.get(("scr", day), [])
    f = lambda xs, k: np.mean([x[k] for x in xs]) if xs else float("nan")
    L.append("| %.2f | %+.3f | %+.3f | %+.4f | %+.4f | %.0f | %.0f |" % (day, f(a, "S"), f(b, "S"), f(a, "chemo_index"),
                                                                     f(b, "chemo_index"), f(a, "n_alive"), f(b, "n_alive")))
open(os.path.join(D, "RESULT.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
print("\n".join(L[:4 + n + 5]))
