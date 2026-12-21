"""Tables for phase CT (competition test, mechanism check, smell gains). python -B proofwork/ct_analyze.py > proofwork/ct-analysis.md"""
import csv
import os

R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "runs")


def rows(name, f="days.csv"):
    p = os.path.join(R, name, f)
    if not os.path.exists(p):
        return None
    with open(p) as fh:
        return list(csv.DictReader(fh))


print("## Competition test (followers' share of the living)\n")
print("| run | start | t=100 | t=300 | t=500 | t=1000 | t=4300 (day 1) | day 6 | day 12 | alive day 12 | max err |")
print("|---|---|---|---|---|---|---|---|---|---|---|")
for s in (1, 2):
    for f in (1, 5, 9):
        n = f"ct_f{f}_s{s}"
        d, e = rows(n), rows(n, "early.csv")
        if not d:
            print(f"| {n} | missing |")
            continue
        em = {int(r["t"]): int(r["followers"]) / max(1, int(r["n_alive"])) for r in e}
        sh = lambda r: int(r["followers"]) / max(1, int(r["n_alive"]))  # noqa: E731
        cells = [f"{em.get(t, float('nan')) * 100:.1f} %" for t in (100, 300, 500, 1000, 4300)]
        print(f"| {n} | {f * 10} % | " + " | ".join(cells) + f" | {sh(d[5]) * 100:.2f} % | {sh(d[-1]) * 100:.2f} % | "
              f"{int(d[-1]['n_alive']):,} | {max(int(r['max_abs_error']) for r in d)} |")

print("\n## Whole-world smell gain (everyone follows): days 6-12 per-day means\n")
print("| gain | seed | alive day 12 | creature-steps/day | sun in/day | decay/day | metabolism/day | absorbed/day | "
      "crowds day 12 | busiest | check vs older run |")
print("|---|---|---|---|---|---|---|---|---|---|---|")
for g in (0, 10, 25, 50):
    for s in (1, 2, 3):
        n = f"tg{g}_s{s}"
        d = rows(n)
        if not d:
            print(f"| {g / 100} | {s} | missing |")
            continue
        late = d[5:]
        m = lambda k: sum(int(r[k]) for r in late) / len(late)  # noqa: E731
        ref = {0: f"tx0_s{s}", 50: f"impact_b0_s{s}"}.get(g)
        chk = ""
        if ref:
            lg = rows(ref, "log.csv")
            if lg:
                last = lg[-1]
                chk = "SAME" if int(last["n_alive"]) == int(d[-1]["n_alive"]) and int(last["t"]) == int(d[-1]["t"]) \
                    else f"DIFF {last['n_alive']} at {last['t']}"
        print(f"| {g / 100} | {s} | {int(d[-1]['n_alive']):,} | {m('creature_steps'):,.0f} | {m('sun_in'):,.0f} | "
              f"{m('decay_out'):,.0f} | {m('metabolism_out'):,.0f} | {m('absorbed'):,.0f} | {d[-1]['crowd_squares']} | "
              f"{d[-1]['max_on_square']} | {chk} |")
