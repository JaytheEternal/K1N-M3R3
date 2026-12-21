"""Full-start gate read-out (runs/brain_gate_full/GATE.md, rules fixed before the run). Writes RESULT.md there.
  python -B proofwork/bgf_analyze.py          (BGF_DIR env var overrides the folder)
Read-rule breaks are APPLIED here (the first gate applied them by hand):
  A. one family > 50 % at day 1 (either arm) AND the same top founder in both arms -> the seed is not counted;
  B. any counted seed with |signed S1 drift| > 0.5 units -> gate on the direct day-4 sample (S1 vs SCR) for all seeds.
"""
import csv
import glob
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.environ.get("BGF_DIR") or os.path.normpath(os.path.join(HERE, "..", "runs", "brain_gate_full"))


def samples(arm, s):
    with open(os.path.join(D, "%s_s%d" % (arm, s), "samples.csv"), newline="") as fh:
        return [{k: float(v) for k, v in r.items()} for r in csv.DictReader(fh)]


def lookup(F, fams):
    """r_f and loud of founder ids fams; every id must have been quizzed (check that can fail)."""
    i = np.searchsorted(F["ids"], fams)
    i = np.minimum(i, F["ids"].size - 1)
    assert np.array_equal(F["ids"][i], fams), "a living family was not quizzed"
    return F["r"][i], F["loud"][i]


def read_seed(s):
    F = dict(np.load(os.path.join(D, "founders_s%d.npz" % s)))
    smp = np.isin(F["ids"], F["sample"])
    mean_f, sd_f = float(F["r"][smp].mean()), float(F["r"][smp].std())
    b, a0 = np.polyfit(F["loud"][smp], F["r"][smp], 1)     # descriptive loudness fit on the random sample
    resid_mean = float((F["r"][smp] - (a0 + b * F["loud"][smp])).mean())
    out = {"mean_f": mean_f, "sd_f": sd_f}
    for arm in ("s1", "scr"):
        c = np.load(os.path.join(D, "%s_s%d" % (arm, s), "counts.npz"))["counts"].astype(np.int64)
        curve = []
        for k in range(c.shape[0]):
            fam = np.flatnonzero(c[k])
            if k == 0 or fam.size == 0:
                curve.append(0.0)
                continue
            r, _ = lookup(F, fam)
            share = c[k, fam] / c[k].sum()
            curve.append(float((share * r).sum()) - mean_f)
        fam = np.flatnonzero(c[-1])
        r, loud = lookup(F, fam)
        share = c[-1, fam] / c[-1].sum()
        mr = float((share * r).sum())
        S_res = float((share * (r - (a0 + b * loud))).sum()) - resid_mean
        dz = np.load(os.path.join(D, "%s_s%d" % (arm, s), "drift.npz"))
        rf_pick, _ = lookup(F, dz["fam"].astype(np.int64))
        rows = samples(arm, s)
        day1 = [r_ for r_ in rows if abs(r_["day"] - 1.0) < 1e-9]
        out[arm] = dict(S=mr - mean_f, mean_r=mr, S_std=(mr - mean_f) / sd_f, S_res=S_res, curve=curve,
                        direct=float(dz["r_direct"].mean()), drift=float((dz["r_direct"] - rf_pick).mean()),
                        absdrift=float(np.abs(dz["r_direct"] - rf_pick).mean()), last=rows[-1],
                        top1=(day1[0]["top_family"], day1[0]["top_share"]) if day1 else (-1, 0.0), rows=rows)
    return out


def verdict(pos, n, mean_s1):
    if n not in (8, 12):
        return "INCOMPLETE (%d counted paired seeds; the gate needs 8)" % n
    need = 7 if n == 8 else 10
    if pos >= need and mean_s1 >= 1.5:
        return "GO"
    if pos >= need:
        return "REWORK-CHECK (direction right, response < +1.5 units)"
    if n == 8 and pos == 6:
        return "BORDERLINE: run 4 more paired seeds"
    if n == 12 and pos in (8, 9):
        return "REWORK-CHECK (still borderline at 12 seeds)"
    return "NO-GO"


def main():
    seeds = sorted(int(os.path.basename(x)[len("founders_s"):-4]) for x in glob.glob(os.path.join(D, "founders_s*.npz")))
    L = ["# Full-start brain gate RESULT (rules in GATE.md, fixed before the run; read-rule breaks applied by bgf_analyze.py)\n",
         "| seed | S1: S | SCR: S | delta | S1 mean response | S1 std S | S1 direct / SCR direct | S1 drift (signed / abs) | "
         "chemo S1 / SCR | families S1 / SCR | top share d1 S1 / SCR | S_res S1 / SCR (descriptive) | ledger err |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    counted, flags, R = [], [], {}
    for s in seeds:
        o = read_seed(s)
        R[s] = o
        a, b = o["s1"], o["scr"]
        drop = (max(a["top1"][1], b["top1"][1]) > 0.5) and a["top1"][0] == b["top1"][0]
        if drop:
            flags.append("seed %d: one family > 50%% at day 1 and same top founder in both arms -> NOT counted (rule A)" % s)
        if abs(a["drift"]) > 0.5:
            flags.append("seed %d: S1 signed drift %+.2f beyond 0.5 units (rule B)" % (s, a["drift"]))
        if a["last"]["max_abs_error"] or b["last"]["max_abs_error"]:
            flags.append("seed %d: ledger error" % s)
        if a["last"]["n_alive"] == 0 or b["last"]["n_alive"] == 0:
            flags.append("seed %d: a run died out" % s)
        if not drop:
            counted.append(s)
        L.append("| %d%s | %+.3f | %+.3f | %+.3f | %+.3f | %+.2f | %+.2f / %+.2f | %+.2f / %.2f | %+.4f / %+.4f | %d / %d | "
                 "%.3f / %.3f | %+.3f / %+.3f | %d / %d |" % (
                     s, "" if not drop else " (dropped)", a["S"], b["S"], a["S"] - b["S"], a["mean_r"], a["S_std"],
                     a["direct"], b["direct"], a["drift"], a["absdrift"], a["last"]["chemo_index"],
                     b["last"]["chemo_index"], a["last"]["families"], b["last"]["families"], a["top1"][1], b["top1"][1],
                     a["S_res"], b["S_res"], a["last"]["max_abs_error"], b["last"]["max_abs_error"]))
    rule_b = any(abs(R[s]["s1"]["drift"]) > 0.5 for s in counted)
    if rule_b:
        deltas = [R[s]["s1"]["direct"] - R[s]["scr"]["direct"] for s in counted]
        means = [R[s]["s1"]["direct"] for s in counted]
        basis = "DIRECT day-4 sample (rule B)"
    else:
        deltas = [R[s]["s1"]["S"] - R[s]["scr"]["S"] for s in counted]
        means = [R[s]["s1"]["mean_r"] for s in counted]
        basis = "founder-based S"
    pos, n = sum(1 for d in deltas if d > 0), len(deltas)
    mean_s1 = float(np.mean(means)) if means else 0.0
    L += ["", "Gate basis: %s. delta > 0 in %d / %d counted seeds; mean S1 response %+.3f units (GO needs >= +1.5); "
          "mean delta %+.3f" % (basis, pos, n, mean_s1, float(np.mean(deltas)) if deltas else 0.0),
          "READ-RULE FLAGS: " + ("; ".join(flags) if flags else "none"),
          "VERDICT: " + verdict(pos, n, mean_s1), "",
          "## S over time (mean over all seeds; founder-based)", "",
          "| day | S1 S | SCR S | S1 alive | SCR alive | S1 families | SCR families |", "|---|---|---|---|---|---|---|"]
    if seeds:
        for k in range(len(R[seeds[0]]["s1"]["curve"])):
            f = lambda arm, key: np.mean([R[s][arm]["rows"][k][key] for s in seeds if k < len(R[s][arm]["rows"])])
            g = lambda arm: np.mean([R[s][arm]["curve"][k] for s in seeds if k < len(R[s][arm]["curve"])])
            L.append("| %.2f | %+.3f | %+.3f | %.0f | %.0f | %.0f | %.0f |" % (
                k / 4.0, g("s1"), g("scr"), f("s1", "n_alive"), f("scr", "n_alive"), f("s1", "families"),
                f("scr", "families")))
    text = "\n".join(L) + "\n"
    open(os.path.join(D, "RESULT.md"), "w", encoding="utf-8").write(text)
    print(text)


if __name__ == "__main__":
    main()
