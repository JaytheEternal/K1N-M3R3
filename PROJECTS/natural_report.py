# natural_report.py -- the natural map beside the square one (PROJECTS/lowlands/spec-NATURAL.md). Rules N1-N3 are TR1's
# R4 (both halves) and R3, read with the same functions. Usage: natural_report.py [runs folder]
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain_report as tr

WAYS = ("waste", "sun0", "sun2", "own", "broad")


def line(run):
    if run["status"] != "OK":
        return None, "%s %s" % (run["name"], run["status"])
    r4, r3 = tr.evaluate_r4(run)["numbers"], tr.evaluate_r3(run)["numbers"]
    if None in r4.values() or None in r3.values():   # a day of 13-16 is missing, or nobody lives
        return None, "%s NO DATA" % run["name"]
    row = run["rows"][max(run["rows"])]
    n = {w: row["n_%s_low" % w] + row["n_%s_land" % w] for w in WAYS}
    ok = (r4["min_waste"] >= 0.05, r4["min_sun"] >= 0.10, r3["low_mean"] > 0 and r3["low_mean"] >= 1.5 * r3["land_mean"])
    return ok, "%-14s N1 waste %.3f %s | N2 one-food sun %.3f %s | N3 low %.3f land %.3f %s | day %d: %s | broad %.3f | gap %.3f | fewest %d" % (
        run["name"], r4["min_waste"], "PASS" if ok[0] else "FAIL", r4["min_sun"], "PASS" if ok[1] else "FAIL",
        r3["low_mean"], r3["land_mean"], "PASS" if ok[2] else "FAIL", max(run["rows"]),
        " ".join("%s %d" % (w, n[w]) for w in WAYS), n["broad"] / row["n"], row["gap_new"], min(n.values()))


def main(root):
    res = []
    for start in tr.STARTS:
        for seed in tr.SEEDS:
            for folder, arm in (("tr1", "food"), ("natural", "nat")):
                ok, text = line(tr.load_run(os.path.join(root, folder), arm, start, seed))
                print(text)
                if arm == "nat":
                    res.append(ok)
    for i in range(3):
        print("N%d" % (i + 1), "NO DATA" if None in res else "PASS" if all(r[i] for r in res) else "FAIL")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "runs"))
