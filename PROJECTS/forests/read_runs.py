# read_runs.py -- the reading of spec-FOREST-ALONE.md, part E, as fixed on 1/1/2027 before the runs were read.
#   python -B read_runs.py --out FOLDER      prints the tables; works with part of the runs and says what is missing
import argparse
import json
import os
import sys

sys.dont_write_bytecode = True
import run_all as ra

ALONE = ra.ALONE
LATE = (ALONE + 150, ALONE + 200)               # days 150 to 200 after the rare type was added
EVOLVED = (600, 800)
BOOK = 1e-6


def load(out, T):
    runs = {}
    for j in ra.plan(T):
        if os.path.isfile(os.path.join(out, j["name"], "done.json")):
            days = ra.lines_of(out, j["name"])
            if days[-1]["day"] >= j["days"]:
                runs[j["name"]] = days
    return runs


def over(days, first, last, get):
    v = [get(d) for d in days if first <= d["day"] <= last]
    v = [x for x in v if x is not None]
    return sum(v) / len(v) if v else None


def broken(name, days):
    """-> (why it must not be read, or ''; True if the common type could not live alone)"""
    two = name.startswith("invade")
    cover = [(d["day"], d["globe"]["cover"]) for d in days if d["day"] >= 50]
    alone = two and any(c < 0.05 for t, c in cover if t <= ALONE)
    why = []
    if any(c > 0.60 for _, c in cover):
        why.append("cover above 60 %")
    if any(c < 0.05 for t, c in cover if not two or t > ALONE) and not alone:
        why.append("cover below 5 %")
    if max(max(d["books"].values()) for d in days) > BOOK:
        why.append("a book does not close")
    return ", ".join(why), alone


def rare(days, where="globe"):
    """mean share of the rare type; no trees at all counts as 0"""
    return over(days, *LATE, lambda d: d[where].get("rare") or 0.0)


def peak(days):
    """the highest share of the marked type in any 10-day line of the same days"""
    return max(d["globe"].get("rare") or 0.0 for d in days if LATE[0] <= d["day"] <= LATE[1])


def age(d):
    """mean age at death, both causes"""
    n = [d["deaths_soil"], d["deaths_debt"]]
    return sum(k * (d["age_at_death_" + c] or 0) for k, c in zip(n, ("soil", "debt"))) / sum(n) if sum(n) else None


def f(x, n=3):
    return "-" if x is None else f"{x:.{n}f}"


def question1(runs, bad, alone):
    print("\n1. Does a mix last? Share of the rare type, days 150 to 200 after it was added")
    neutral = [peak(d) for n, d in runs.items() if n.startswith("neutral") and not bad[n]]
    if len(neutral) < 6:
        print(f"   only {len(neutral)} of 6 neutral runs can be read: no verdicts yet")
        return
    bar = max(0.10, max(neutral))
    print(f"   neutral, highest in those days: {' '.join(f(x) for x in neutral)}; bar {bar:.3f}")
    lasts = {}
    for kind, at in (("invade-A", "k"), ("invade-B", "k (shown only)"), ("invade-half", "k/2"), ("invade-double", "2k")):
        rises, whole, side = {}, True, {b: True for b in ra.fa.BANDS}
        for way in ("tallrare", "lowrare"):
            names = [f"{kind}-{way}-seed{s}" for s in ra.THREE]
            if any(n not in runs for n in names):
                print(f"   {kind}: runs are missing")
                whole = False
                break
            x = [rare(runs[n]) for n in names]
            marks = ["broken" if bad[n] else "can't live alone" if alone[n] else "rises" if v > bar else "no" for n, v in zip(names, x)]
            print(f"   {kind:14}{way:9} {' '.join(f(v) for v in x)}   {', '.join(marks)}   "
                  f"cover at the end {' '.join(f(runs[n][-1]['globe']['cover']) for n in names)}")
            rises[way] = marks
            for b in side:
                side[b] &= all(0.10 <= rare(runs[n], b) <= 0.90 for n in names)
        if not whole:
            continue
        for way, common in (("tallrare", "low"), ("lowrare", "tall")):
            n = rises[way].count("can't live alone")
            if n:
                print(f"   {kind}: the {common} type CAN'T LIVE ALONE in {n} of 3 seeds; not counted as a rise of the other")
                rises[way] = ["no" if m == "can't live alone" else m for m in rises[way]]
        flat = rises["tallrare"] + rises["lowrare"]
        one = {w: set(m) for w, m in rises.items()}
        if "broken" in flat:
            verdict = "can't be read: a run is broken"
        elif any(len(m) > 1 for m in one.values()):
            verdict = "not settled: the seeds disagree"
        elif one["tallrare"] == one["lowrare"] == {"rises"}:
            where = [b for b in side if side[b]]
            verdict = "A MIX LASTS AT THIS PRICE, " + (f"side by side ({', '.join(where)})" if where else "but in two places")
            lasts[kind] = True
        elif flat.count("rises") == 0:
            verdict = "whoever is there first stays"
        else:
            verdict = f"the {'tall' if one['tallrare'] == {'rises'} else 'low'} type takes over"
        print(f"   {kind} at {at}: {verdict}")
    if lasts.get("invade-A"):
        general = lasts.get("invade-half") or lasts.get("invade-double")
        print("   In general: " + ("a mix lasts (also at another price)" if general else "only at this price"))


def main():
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--out", required=True)
    o = ap.parse_args()
    with open(os.path.join(o.out, "price.json"), encoding="utf-8") as x:
        T = json.load(x)["target"]
    runs = load(o.out, T)
    print(f"{len(runs)} of {len(ra.plan(T))} runs are done")
    bad, alone = {}, {}
    for n, d in runs.items():
        bad[n], alone[n] = broken(n, d)
        if bad[n]:
            print(f"   BROKEN, not read: {n}: {bad[n]}")
    question1(runs, bad, alone)

    ok = {n: d for n, d in runs.items() if not bad[n]}
    H = lambda n, a=EVOLVED, p="mean": over(ok[n], *a, lambda d: (d["globe"]["H"] or {}).get(p)) if n in ok else None
    print("\n2. What evolves? H over days 600 to 800 (mean, 10, 50, 90 % points), then the same on day 1000; no rule")
    for n in ok:
        if ok[n][-1]["day"] >= 1000:
            last = ok[n][-1]["globe"]["H"]
            print(f"   {n:18} {' '.join(f(H(n, p=p), 2) for p in ('mean', 'p10', 'p50', 'p90'))}   day 1000: {' '.join(f(last and last[p], 2) for p in ('mean', 'p10', 'p50', 'p90'))}   "
                  f"cover {f(over(ok[n], *EVOLVED, lambda d: d['globe']['cover']))}")
    for n in ok:
        if n.startswith(("main", "luck")):
            b = [over(ok[n], *EVOLVED, lambda d: d["globe"]["H"] and d["globe"]["H"]["bins"][i]) or 0 for i in range(24)]
            last = ok[n][-1]["globe"]["H"]
            for when, v in (("days 600 to 800", b), ("day 1000", last["bins"] if last else [0] * 24)):
                print(f"   {n:12} {when:15} bins of 0.25, % of trees: {' '.join(f'{100 * x / max(sum(v), 1):.0f}' for x in v)}")

    def pairs(a, b, seeds):
        x = [(H(f"{a}-seed{s}"), H(f"{b}-seed{s}")) for s in seeds]
        return [None if None in p else p[0] - p[1] for p in x]

    def say(title, diffs, test, yes, no):
        text = "not all runs there" if None in diffs else yes if all(map(test, diffs)) else no
        print(f"\n{title}\n   {' '.join(f(x, 2) for x in diffs)}: {text}")
    say("3. Does shade cause height? Mean H of main less noshade", pairs("main", "noshade", ra.THREE), lambda x: x >= 0.5, "yes", "not by the rule")
    say("4. Does the start matter? Mean H, tall start less low start", pairs("start-tall", "start-low", ra.TWO), lambda x: abs(x) <= 0.5, "no", "yes")

    print("\n5. Price: the tall type at k/2, k, 2k (shown, not judged; forecast about 5, 4, 2)")
    with open(os.path.join(o.out, "price.json"), encoding="utf-8") as x:
        k = json.load(x)["k"]
    path = os.path.join(o.out, "types-invade-A.json")
    mid = json.load(open(path, encoding="utf-8")) if os.path.isfile(path) else {}
    print(f"   {ra.pair(k / 2)['tall']:.1f} (by the income table), {f(mid.get('tall'), 2)} (evolved in main), {ra.pair(2 * k)['tall']:.1f} (by the income table)")

    print("\n6. Soil rule: mean H, cover, mean age at death, days 600 to 800")
    for s in ra.TWO:
        for a in ("main", "soilfixed"):
            n = f"{a}-seed{s}"
            if n in ok:
                print(f"   {n:18} {f(H(n), 2)}  {f(over(ok[n], *EVOLVED, lambda d: d['globe']['cover']))}  {f(over(ok[n], *EVOLVED, age), 2)}")

    print("\n7. Check of the code: F in main, days 800 to 1,000, should be below 0.05")
    for s in ra.SIX:
        n = f"main-seed{s}"
        if n in ok:
            x = over(ok[n], 800, 1000, lambda d: d["F"])
            print(f"   {n:18} {f(x)} {'-' if x is None else 'ok' if x < 0.05 else 'NOT BELOW'}")


if __name__ == "__main__":
    main()
