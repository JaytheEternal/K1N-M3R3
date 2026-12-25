# terrain_report.py -- TR1 lowlands report (spec TR1 section 6). Stdlib only.
import argparse
import csv
import json
import os
import sys

ARMS = ("low", "sham", "food")
STARTS = ("spec", "mixed")
SEEDS = (1, 7)
RULES = ("R1", "R2", "R3", "R4", "R5")


def _name(arm, start, seed):
    return "%s-%s-s%d" % (arm, start, seed)


def _parse_rows(path):
    rows = {}
    with open(path, newline="") as fh:
        for raw in csv.DictReader(fh):
            try:
                day = int(raw["day"])
            except (KeyError, TypeError, ValueError):
                continue
            row = dict()
            for key, val in raw.items():
                if key in ("gap_new", "gap_old"):
                    try:
                        row[key] = float(val)
                    except (TypeError, ValueError):
                        row[key] = None
                else:
                    try:
                        row[key] = int(val)
                    except (TypeError, ValueError):
                        row[key] = None
            rows[day] = row
    return rows


def _is_invalid(doc):
    try:
        return int(doc.get("invalid", 0)) != 0
    except (TypeError, ValueError):
        return bool(doc.get("invalid", 0))


def load_run(out, arm, start, seed):
    # One run: base json and csv, plus -x rows appended when -x.json exists.
    name = _name(arm, start, seed)
    info = dict(name=name, arm=arm, start=start, seed=seed, status="NO DATA",
                rows=dict(), extended=False, days=None)
    json_path = os.path.join(out, name + ".json")
    if not os.path.exists(json_path):
        return info
    try:
        with open(json_path) as fh:
            doc = json.load(fh)
    except (OSError, ValueError):
        return info
    info["days"] = doc.get("days")
    if _is_invalid(doc):
        info["status"] = "INVALID"
        return info
    csv_path = os.path.join(out, name + "-days.csv")
    if not os.path.exists(csv_path):
        return info
    try:
        info["rows"] = _parse_rows(csv_path)
    except OSError:
        return info
    x_json = os.path.join(out, name + "-x.json")
    if os.path.exists(x_json):
        info["extended"] = True
        try:
            with open(x_json) as fh:
                x_doc = json.load(fh)
        except (OSError, ValueError):
            info["status"] = "NO DATA"
            return info
        if _is_invalid(x_doc):
            info["status"] = "INVALID"
            return info
        x_csv = os.path.join(out, name + "-x-days.csv")
        if not os.path.exists(x_csv):
            info["status"] = "NO DATA"
            return info
        try:
            info["rows"].update(_parse_rows(x_csv))
        except OSError:
            info["status"] = "NO DATA"
            return info
    info["status"] = "OK"
    return info


def waste_share(row):
    if not row or not row.get("n"):
        return None
    low = row.get("n_waste_low")
    land = row.get("n_waste_land")
    if low is None or land is None:
        return None
    return (low + land) / float(row["n"])


def sun_share(row):
    if not row or not row.get("n"):
        return None
    vals = (row.get("n_sun0_low"), row.get("n_sun0_land"),
            row.get("n_sun2_low"), row.get("n_sun2_land"))
    if any(v is None for v in vals):
        return None
    return sum(vals) / float(row["n"])


def low_waste_ratio(row):
    if not row or not row.get("n_low"):
        return None
    if row.get("n_waste_low") is None:
        return None
    return row["n_waste_low"] / float(row["n_low"])


def land_waste_ratio(row):
    if not row or not row.get("n_land"):
        return None
    if row.get("n_waste_land") is None:
        return None
    return row["n_waste_land"] / float(row["n_land"])


def _window(run):
    return list(range(21, 25)) if run.get("extended") else list(range(13, 17))


# A SHAM that went on only for its FOOD twin is still compared with a 16-day LOW run on days 13-16.
def _pair_window(low):
    if low.get("extended"):
        return list(range(21, 25))
    return list(range(13, 17))


def _mean(values):
    if any(v is None for v in values):
        return None
    if not values:
        return None
    return sum(values) / float(len(values))


def _bad_status(runs):
    if any(r.get("status") == "INVALID" for r in runs):
        return "INVALID"
    if any(r.get("status") != "OK" for r in runs):
        return "NO DATA"
    return None


def _finish(rule, names, numbers, bad, ok):
    ev = dict(rule=rule, names=list(names), numbers=dict(numbers))
    if bad is not None:
        ev["status"] = bad
        return ev
    if ok is None:
        ev["status"] = "NO DATA"
        return ev
    ev["status"] = "PASS" if ok else "FAIL"
    return ev


# R1: per low run, waste share >= 0.05 on every day of L.
def evaluate_r1(run):
    bad = _bad_status((run,))
    shares = [waste_share(run["rows"].get(d)) for d in _window(run)]
    numbers = dict(min_waste=min(shares) if shares and all(v is not None for v in shares) else None,
                   shares=shares)
    if bad is not None:
        return _finish("R1", (run["name"],), numbers, bad, None)
    if any(v is None for v in shares):
        return _finish("R1", (run["name"],), numbers, None, None)
    return _finish("R1", (run["name"],), numbers, None,
                   all(v >= 0.05 for v in shares))


# R2: per pair, mean sham waste share over L is under half the low mean.
def evaluate_r2(low, sham):
    bad = _bad_status((low, sham))
    window = _pair_window(low)
    low_mean = _mean([waste_share(low["rows"].get(d)) for d in window])
    sham_mean = _mean([waste_share(sham["rows"].get(d)) for d in window])
    numbers = dict(low_mean=low_mean, sham_mean=sham_mean)
    if bad is not None:
        return _finish("R2", (low["name"], sham["name"]), numbers, bad, None)
    if low_mean is None or sham_mean is None:
        return _finish("R2", (low["name"], sham["name"]), numbers, None, None)
    return _finish("R2", (low["name"], sham["name"]), numbers, None,
                   sham_mean < 0.5 * low_mean)


# R3: per low run, low-side waste ratio mean >= 1.5 x land-side mean, low mean > 0.
def evaluate_r3(run):
    bad = _bad_status((run,))
    lows = [low_waste_ratio(run["rows"].get(d)) for d in _window(run)]
    lands = [land_waste_ratio(run["rows"].get(d)) for d in _window(run)]
    low_mean = _mean(lows)
    land_mean = _mean(lands)
    numbers = dict(low_mean=low_mean, land_mean=land_mean)
    if bad is not None:
        return _finish("R3", (run["name"],), numbers, bad, None)
    if low_mean is None or land_mean is None:
        return _finish("R3", (run["name"],), numbers, None, None)
    return _finish("R3", (run["name"],), numbers, None,
                   low_mean > 0 and low_mean >= 1.5 * land_mean)


# R4: per food run, R1 waste bar plus sun share >= 0.10 on every day of L.
def evaluate_r4(run):
    bad = _bad_status((run,))
    wastes = [waste_share(run["rows"].get(d)) for d in _window(run)]
    suns = [sun_share(run["rows"].get(d)) for d in _window(run)]
    numbers = dict(min_waste=min(wastes) if wastes and all(v is not None for v in wastes) else None,
                   min_sun=min(suns) if suns and all(v is not None for v in suns) else None)
    if bad is not None:
        return _finish("R4", (run["name"],), numbers, bad, None)
    if any(v is None for v in wastes) or any(v is None for v in suns):
        return _finish("R4", (run["name"],), numbers, None, None)
    return _finish("R4", (run["name"],), numbers, None,
                   all(v >= 0.05 for v in wastes) and all(v >= 0.10 for v in suns))


# R5: per pair, low gap_new on the last day of L >= 0.20 and >= 1.5 x sham.
def evaluate_r5(low, sham):
    bad = _bad_status((low, sham))
    window = _pair_window(low)
    day = window[-1]
    low_row = low["rows"].get(day)
    sham_row = sham["rows"].get(day)
    low_gap = low_row.get("gap_new") if low_row else None
    sham_gap = sham_row.get("gap_new") if sham_row else None
    numbers = dict(day=day, low_gap=low_gap, sham_gap=sham_gap)
    if bad is not None:
        return _finish("R5", (low["name"], sham["name"]), numbers, bad, None)
    if low_gap is None or sham_gap is None:
        return _finish("R5", (low["name"], sham["name"]), numbers, None, None)
    return _finish("R5", (low["name"], sham["name"]), numbers, None,
                   low_gap >= 0.20 and low_gap >= 1.5 * sham_gap)


def _fmt(value):
    return "%.4f" % value if isinstance(value, (int, float)) else "none"


def _print_eval(ev):
    rule = ev["rule"]
    names = ev["names"]
    nums = ev["numbers"]
    if rule == "R1":
        shares = nums.get("shares") or []
        text = ",".join(_fmt(v) for v in shares) if shares else "none"
        print("R1 %s min_waste=%s shares=%s %s" % (names[0], _fmt(nums.get("min_waste")), text, ev["status"]))
    elif rule == "R2":
        print("R2 %s %s low_mean=%s sham_mean=%s %s"
              % (names[0], names[1], _fmt(nums.get("low_mean")), _fmt(nums.get("sham_mean")), ev["status"]))
    elif rule == "R3":
        print("R3 %s low_mean=%s land_mean=%s %s"
              % (names[0], _fmt(nums.get("low_mean")), _fmt(nums.get("land_mean")), ev["status"]))
    elif rule == "R4":
        print("R4 %s min_waste=%s min_sun=%s %s"
              % (names[0], _fmt(nums.get("min_waste")), _fmt(nums.get("min_sun")), ev["status"]))
    elif rule == "R5":
        print("R5 %s %s day=%s low_gap=%s sham_gap=%s %s"
              % (names[0], names[1], nums.get("day"), _fmt(nums.get("low_gap")), _fmt(nums.get("sham_gap")), ev["status"]))


def last_day_info(run):
    if run.get("status") != "OK" or not run["rows"]:
        return None
    day = max(run["rows"])
    row = run["rows"][day]
    if row.get("n") is None:
        return None
    def total(a, b):
        return (a + b) if (a is not None and b is not None) else None
    g1p = total(row.get("g1p_low"), row.get("g1p_land"))
    g3p = total(row.get("g3p_low"), row.get("g3p_land"))
    stock1 = total(row.get("stock1_low"), row.get("stock1_land"))
    stock3 = total(row.get("stock3_low"), row.get("stock3_land"))
    pool1 = row.get("pool1")
    pool3 = row.get("pool3")
    combined = None
    if None not in (stock1, stock3, pool1, pool3):
        combined = stock1 + stock3 + pool1 + pool3
    return dict(day=day, n=row.get("n"), waste=waste_share(row), g1p=g1p, g3p=g3p,
                stock1=stock1, stock3=stock3, pool1=pool1, pool3=pool3,
                stock_pool_total=combined)


def _print_last(run):
    info = last_day_info(run)
    if run.get("status") != "OK":
        print("LAST %s %s" % (run["name"], run["status"]))
        return None
    if info is None:
        print("LAST %s NO DATA" % run["name"])
        return None
    print("LAST %s day %d n=%s waste=%s g1p=%s g3p=%s stock1=%s stock3=%s "
          "pool1=%s pool3=%s stock_pool_total=%s"
          % (run["name"], info["day"], info["n"], _fmt(info["waste"]), info["g1p"],
             info["g3p"], info["stock1"], info["stock3"], info["pool1"],
             info["pool3"], info["stock_pool_total"]))
    return info


def early_die_off(run):
    if run.get("status") != "OK":
        return run.get("status", "NO DATA")
    for day in (1, 2, 3):
        share = waste_share(run["rows"].get(day))
        if share is not None and share < 0.005:
            return day
    return "never"


# rising: mixed low/food runs of 16 days whose day-16 waste share is under
# 0.05, at least 0.001, and at least 1.5 x the day-12 share, plus sham twins.
def rising(out):
    found = []
    for arm in ("low", "food"):
        for seed in SEEDS:
            run = load_run(out, arm, "mixed", seed)
            if run.get("status") != "OK" or run.get("extended"):
                continue
            if run.get("days") is not None:
                try:
                    if int(run["days"]) != 16:
                        continue
                except (TypeError, ValueError):
                    continue
            share12 = waste_share(run["rows"].get(12))
            share16 = waste_share(run["rows"].get(16))
            if share12 is None or share16 is None:
                continue
            if share16 < 0.05 and share16 >= 0.001 and share16 >= 1.5 * share12:
                if run["name"] not in found:
                    found.append(run["name"])
                twin = _name("sham", "mixed", seed)
                if twin not in found:
                    found.append(twin)
    return found


def report(out):
    runs = []
    for arm in ARMS:
        for start in STARTS:
            for seed in SEEDS:
                runs.append(load_run(out, arm, start, seed))

    def find(arm, start, seed):
        for run in runs:
            if run["arm"] == arm and run["start"] == start and run["seed"] == seed:
                return run
        return None

    by_rule = dict()
    by_rule["R1"] = [evaluate_r1(find("low", s, sd)) for s in STARTS for sd in SEEDS]
    by_rule["R2"] = [evaluate_r2(find("low", s, sd), find("sham", s, sd))
                     for s in STARTS for sd in SEEDS]
    by_rule["R3"] = [evaluate_r3(find("low", s, sd)) for s in STARTS for sd in SEEDS]
    by_rule["R4"] = [evaluate_r4(find("food", s, sd)) for s in STARTS for sd in SEEDS]
    by_rule["R5"] = [evaluate_r5(find("low", s, sd), find("sham", s, sd))
                     for s in STARTS for sd in SEEDS]
    evaluations = []
    for rule in RULES:
        for ev in by_rule[rule]:
            _print_eval(ev)
            evaluations.append(ev)
    overall = dict()
    for rule in RULES:
        if any(ev["status"] in ("NO DATA", "INVALID") for ev in by_rule[rule]):
            overall[rule] = "NO DATA"
        elif any(ev["status"] == "FAIL" for ev in by_rule[rule]):
            overall[rule] = "FAIL"
        else:
            overall[rule] = "PASS"
    last_info = dict()
    for run in runs:
        info = _print_last(run)
        last_info[run["name"]] = info if info is not None else dict(status=run["status"])
    early = dict()
    for run in runs:
        if run["start"] == "spec":
            value = early_die_off(run)
            early[run["name"]] = value
            print("EARLY %s %s" % (run["name"], value))
    for rule in RULES:
        print("%s %s" % (rule, overall[rule]))
    doc = dict(rules=overall, evaluations=evaluations, last_day=last_info, early=early)
    with open(os.path.join(out, "report.json"), "w") as fh:
        json.dump(doc, fh, indent=1)
    return doc


def main(argv=None):
    ap = argparse.ArgumentParser(description="TR1 lowlands report")
    ap.add_argument("--out", required=True)
    ap.add_argument("--rising", action="store_true")
    args = ap.parse_args(argv)
    if args.rising:
        for name in rising(args.out):
            print(name)
        return 0
    report(args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
