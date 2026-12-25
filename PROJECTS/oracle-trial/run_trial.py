"""Oracle trial: strict one-food eaters, sunlight ladder and late arrivals. See README.md.
python run_trial.py PATH_TO_ORACLE_EXE OUTPUT_FOLDER   (use an -O3 build; the light build is ~28x slower)"""
import csv, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

EXE, OUT = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
OUT.mkdir(parents=True, exist_ok=True)
SUN, DAY = 34133, 4300
# name, grid, sunlight divisor, late g1 arrival?, seeds, lengths in steps. Biggest worlds first, so workers stay busy.
FULL = (DAY, 4 * DAY, 10 * DAY)
LATE = (2000 + DAY, 2000 + 4 * DAY)
ARMS = [("late 1/16 wide", 156, 16, True, 4, LATE), ("1/4 wide", 78, 4, False, 8, FULL), ("late 1/4 wide", 78, 4, True, 4, LATE),
        ("1/16 wide", 156, 16, False, 8, FULL), ("full", 39, 1, False, 8, FULL), ("1/2", 39, 2, False, 8, FULL),
        ("1/4", 39, 4, False, 8, FULL), ("1/8", 39, 8, False, 8, FULL), ("1/16", 39, 16, False, 8, FULL),
        ("1/32", 39, 32, False, 8, FULL), ("late full", 39, 1, True, 4, LATE)]


def series(job):
    arm, grid, div, late, seed, lengths = job
    rows = []
    for steps in lengths:
        tag = f"{arm.replace('/', '_').replace(' ', '-')}-s{seed}-t{steps}"
        life = ("start = g0:200, g2:200\nadd = g1:2% of population_before at step 2000\nnewcomer_energy = 1.0 energy\n" if late
                else "start = g0:200, g1:200, g2:200, g3:200\n")
        (OUT / f"{tag}.txt").write_text(
            f"grid = {grid}\nseed = {seed}\nlimit = 40000\nsteps = {steps}\nsun_file = sun-{div}.txt\n{life}"
            "expect energy_error = 0..0 energy [paper]\nexpect deaths_unexplained = 0..0 deaths [paper]\n",
            encoding="utf-8", newline="\n")
        p = subprocess.run([str(EXE), f"{tag}.txt"], cwd=OUT, capture_output=True, text=True, encoding="utf-8")
        (OUT / f"{tag}.report.txt").write_text(p.stdout + p.stderr, encoding="utf-8")
        m = re.search(r"population per kind at end: g0 ([\d,]+), g1 ([\d,]+), g2 ([\d,]+), g3 ([\d,]+)", p.stdout)
        if p.returncode or not m:
            raise RuntimeError(f"{tag}: exit {p.returncode}\n{p.stdout[:500]}{p.stderr[:500]}")
        kinds = [int(x.replace(",", "")) for x in m.groups()]
        rows.append([arm, grid, div, seed, steps, *kinds, p.stdout.splitlines()[0]])
        if kinds[1] == kinds[3] == 0:   # nobody can come back, so longer runs of this seed can't differ here
            break
    return rows


for div in {a[2] for a in ARMS}:
    s = SUN // div
    (OUT / f"sun-{div}.txt").write_text(f"version = even-div{div}\nsunlight_per_square = {s} units\n"
                                        f"split = g0:{s - s // 2}, g2:{s // 2}\n", encoding="utf-8", newline="\n")
jobs = [(a, g, d, l, seed, st) for a, g, d, l, n, st in ARMS for seed in range(1, n + 1)]
with ThreadPoolExecutor(8) as ex, open(OUT / "results.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow("arm grid divisor seed steps g0 g1 g2 g3 first_line".split())
    for rows in ex.map(series, jobs):
        w.writerows(rows)
        f.flush()
print("done", len(jobs))
