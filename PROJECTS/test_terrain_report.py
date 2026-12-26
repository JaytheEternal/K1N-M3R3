# test_terrain_report.py -- TR1 report tests. Prints TERRAIN REPORT OK only
# if all pass. Made-up csv and json files in a temp folder; stdlib only.
import contextlib
import csv
import io
import json
import os
import sys
import tempfile
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gpu"))
import kin_tmp; kin_tmp.use()

import terrain_report

COLS = ["day", "n", "n_low", "n_land", "n_waste_low", "n_waste_land",
        "n_sun0_low", "n_sun0_land", "n_sun2_low", "n_sun2_land",
        "n_own_low", "n_own_land", "n_broad_low", "n_broad_land",
        "g1p_low", "g1p_land", "g3p_low", "g3p_land",
        "stock1_low", "stock1_land", "stock3_low", "stock3_land",
        "pool1", "pool3", "gap_new", "gap_old"]


def base_row(day, arm):
    row = dict(day=day, n=1000, n_low=500, n_land=500,
               n_waste_low=10, n_waste_land=10,
               n_sun0_low=0, n_sun0_land=0, n_sun2_low=0, n_sun2_land=0,
               n_own_low=0, n_own_land=0, n_broad_low=0, n_broad_land=0,
               g1p_low=10, g1p_land=20, g3p_low=30, g3p_land=40,
               stock1_low=100, stock1_land=200, stock3_low=300,
               stock3_land=400, pool1=500, pool3=600,
               gap_new=0.10, gap_old=0.05)
    if arm in ("low", "food"):
        row["n_waste_low"] = 80
        row["n_waste_land"] = 20
        row["gap_new"] = 0.40
    if arm == "food":
        row["n_sun0_low"] = 50
        row["n_sun0_land"] = 50
        row["n_sun2_low"] = 50
        row["n_sun2_land"] = 50
    return row


def _write_csv(path, rows):
    with open(path, "w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=COLS)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def write_run(out, name, arm, start, seed, days=16, mutator=None, invalid=0):
    rows = []
    for day in range(days + 1):
        row = base_row(day, arm)
        if mutator is not None:
            mutator(name, row)
        rows.append(row)
    doc = dict(name=name, arm=arm, start=start, days=days,
               invalid=invalid, n_max=1000)
    with open(os.path.join(out, name + ".json"), "w") as fh:
        json.dump(doc, fh, indent=1)
    _write_csv(os.path.join(out, name + "-days.csv"), rows)


def write_extension(out, name, arm, start, seed, mutator=None, invalid=0):
    rows = []
    for day in range(17, 25):
        row = base_row(day, arm)
        if mutator is not None:
            mutator(name, row)
        rows.append(row)
    doc = dict(name=name + "-x", arm=arm, start=start, days=8,
               invalid=invalid, n_max=1000)
    with open(os.path.join(out, name + "-x.json"), "w") as fh:
        json.dump(doc, fh, indent=1)
    _write_csv(os.path.join(out, name + "-x-days.csv"), rows)


def write_all(out, mutator=None, skip=(), invalid_names=()):
    for arm in ("low", "sham", "food"):
        for start in ("spec", "mixed"):
            for seed in (1, 7):
                name = "%s-%s-s%d" % (arm, start, seed)
                if name in skip:
                    continue
                write_run(out, name, arm, start, seed, mutator=mutator,
                          invalid=1 if name in invalid_names else 0)


def run_cli(args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = terrain_report.main(args)
    assert code == 0, code
    return buf.getvalue()


def rules_of(out):
    with open(os.path.join(out, "report.json")) as fh:
        return json.load(fh)["rules"]


def check_only_fail(out, expected):
    text = run_cli(["--out", out])
    rules = rules_of(out)
    for rule in ("R1", "R2", "R3", "R4", "R5"):
        want = "FAIL" if rule == expected else "PASS"
        assert rules[rule] == want, (expected, rules, text)
        assert ("%s %s" % (rule, want)) in text.splitlines(), (rule, text)


def test_a():
    out = tempfile.mkdtemp(prefix="terr_a_")
    write_all(out)
    text = run_cli(["--out", out])
    assert rules_of(out) == dict(R1="PASS", R2="PASS", R3="PASS",
                                 R4="PASS", R5="PASS"), text
    assert os.path.exists(os.path.join(out, "report.json"))
    assert "LAST low-spec-s1 day 16 n=1000 waste=0.1000" in text
    assert "EARLY low-spec-s1 never" in text

    def mut_r1(name, row):
        if name == "low-spec-s1" and row["day"] == 13:
            row["n_waste_low"] = 30
            row["n_waste_land"] = 10
    out = tempfile.mkdtemp(prefix="terr_a1_")
    write_all(out, mutator=mut_r1)
    check_only_fail(out, "R1")

    def mut_r2(name, row):
        if name == "sham-spec-s1" and 13 <= row["day"] <= 16:
            row["n_waste_low"] = 26
            row["n_waste_land"] = 25
    out = tempfile.mkdtemp(prefix="terr_a2_")
    write_all(out, mutator=mut_r2)
    check_only_fail(out, "R2")

    def mut_r3(name, row):
        if name == "low-spec-s1" and 13 <= row["day"] <= 16:
            row["n_waste_low"] = 50
            row["n_waste_land"] = 40
    out = tempfile.mkdtemp(prefix="terr_a3_")
    write_all(out, mutator=mut_r3)
    check_only_fail(out, "R3")

    def mut_r4(name, row):
        if name == "food-spec-s1" and row["day"] == 13:
            row["n_sun0_low"] = 23
            row["n_sun0_land"] = 22
            row["n_sun2_low"] = 23
            row["n_sun2_land"] = 22
    out = tempfile.mkdtemp(prefix="terr_a4_")
    write_all(out, mutator=mut_r4)
    check_only_fail(out, "R4")

    def mut_r5(name, row):
        if name == "low-spec-s1" and row["day"] == 16:
            row["gap_new"] = 0.19
    out = tempfile.mkdtemp(prefix="terr_a5_")
    write_all(out, mutator=mut_r5)
    check_only_fail(out, "R5")


def test_b():
    def mut(name, row):
        if name in ("low-mixed-s1", "food-mixed-s1"):
            if row["day"] == 12:
                row["n_waste_low"] = 5
                row["n_waste_land"] = 5
            elif row["day"] == 16:
                row["n_waste_low"] = 10
                row["n_waste_land"] = 10
        elif name == "low-mixed-s7":
            if row["day"] == 12:
                row["n_waste_low"] = 5
                row["n_waste_land"] = 5
            elif row["day"] == 16:
                row["n"] = 2000
                row["n_low"] = 1000
                row["n_land"] = 1000
                row["n_waste_low"] = 1
                row["n_waste_land"] = 0
        elif name == "food-mixed-s7":
            if row["day"] == 12:
                row["n_waste_low"] = 5
                row["n_waste_land"] = 5
            elif row["day"] == 16:
                row["n_waste_low"] = 30
                row["n_waste_land"] = 30
    out = tempfile.mkdtemp(prefix="terr_b_")
    write_all(out, mutator=mut)
    text = run_cli(["--out", out, "--rising"])
    assert text.splitlines() == ["low-mixed-s1", "sham-mixed-s1",
                                 "food-mixed-s1"], text
    assert terrain_report.rising(out) == ["low-mixed-s1", "sham-mixed-s1",
                                          "food-mixed-s1"]


def test_c():
    def bad_base(name, row):
        if name in ("low-mixed-s1", "sham-mixed-s1") and 13 <= row["day"] <= 16:
            row["n_waste_low"] = 20
            row["n_waste_land"] = 20
    out = tempfile.mkdtemp(prefix="terr_c_")
    write_all(out, mutator=bad_base)
    rules = rules_of(out) if os.path.exists(os.path.join(out, "report.json")) else None
    run_cli(["--out", out])
    assert rules_of(out)["R1"] == "FAIL"
    assert rules_of(out)["R2"] == "FAIL"

    def bad_early(name, row):
        if 17 <= row["day"] <= 20:
            row["n_waste_low"] = 5
            row["n_waste_land"] = 5
    write_extension(out, "low-mixed-s1", "low", "mixed", 1, mutator=bad_early)
    write_extension(out, "sham-mixed-s1", "sham", "mixed", 1, mutator=bad_early)
    text = run_cli(["--out", out])
    assert rules_of(out) == dict(R1="PASS", R2="PASS", R3="PASS",
                                 R4="PASS", R5="PASS"), text
    assert "LAST low-mixed-s1 day 24" in text
    assert "LAST sham-mixed-s1 day 24" in text

    # only FOOD went on (with its SHAM twin): LOW has 16 days, so LOW and SHAM are compared on days 13-16
    out = tempfile.mkdtemp(prefix="terr_c2_")
    write_all(out)
    write_extension(out, "food-mixed-s1", "food", "mixed", 1)
    write_extension(out, "sham-mixed-s1", "sham", "mixed", 1)
    text = run_cli(["--out", out])
    assert rules_of(out) == dict(R1="PASS", R2="PASS", R3="PASS",
                                 R4="PASS", R5="PASS"), text


def test_d():
    out = tempfile.mkdtemp(prefix="terr_d1_")
    write_all(out, invalid_names=("low-mixed-s1",))
    text = run_cli(["--out", out])
    assert any(ln.startswith("R1 low-mixed-s1") and "INVALID" in ln
               for ln in text.splitlines()), text
    assert any(ln.startswith("R3 low-mixed-s1") and "INVALID" in ln
               for ln in text.splitlines()), text
    assert rules_of(out)["R1"] != "PASS"
    assert rules_of(out)["R3"] != "PASS"

    out = tempfile.mkdtemp(prefix="terr_d2_")
    write_all(out, skip=("sham-mixed-s1",))
    text = run_cli(["--out", out])
    assert any(ln.startswith("R2") and "sham-mixed-s1" in ln and "NO DATA" in ln
               for ln in text.splitlines()), text
    assert any(ln.startswith("R5") and "sham-mixed-s1" in ln and "NO DATA" in ln
               for ln in text.splitlines()), text
    assert rules_of(out)["R2"] != "PASS"
    assert rules_of(out)["R5"] != "PASS"
    assert rules_of(out)["R1"] == "PASS"

    out = tempfile.mkdtemp(prefix="terr_d3_")
    write_all(out, skip=("low-mixed-s1",))
    text = run_cli(["--out", out])
    assert any(ln.startswith("R1 low-mixed-s1") and "NO DATA" in ln
               for ln in text.splitlines()), text
    assert rules_of(out)["R1"] != "PASS"


def main():
    test_a()
    test_b()
    test_c()
    test_d()
    print("TERRAIN REPORT OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
