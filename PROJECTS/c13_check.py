# PROJECTS helper (Claude, 12/17): consult-13 check. hz 1/4, 4 days, from the D4 seed-1 generalist branch
# (runs/bp-d4/branch.npz): NO-IMMUN and UNLINKED. Reads last-day (g0+g2)/alive vs BP's 34.1% (hz16384 run).
# Run from gpu/:  python -B ../PROJECTS/c13_check.py
import json
import os
import sys

sys.path.insert(0, os.getcwd())
import bp_detect as bd
import bp_ladder as bl
import bp_world

OUT = os.path.join("..", "runs", "bp-c13")
BRANCH = os.path.join("..", "runs", "bp-d4", "branch.npz")
ARMS = {"noimm": dict(bp_hz16=16384, bp_noimm=1), "unlinked": dict(bp_hz16=16384, bp_link=0)}


def sun_share(rows):
    d4 = bd.day_rows(rows, rows[0]["t"], 4)
    g = sum(r["n_g0"] + r["n_g2"] for r in d4)
    n = sum(r["n_alive"] for r in d4)
    return g / n if n else float("nan"), n / len(d4)


os.makedirs(OUT, exist_ok=True)
res = {}
for name, dials in ARMS.items():
    w = bd.load(BRANCH)
    bp_world.branch(w, **dials)
    s = bl.track(w, name, 4, OUT)
    del w
    sh, n = sun_share(s["rows"])
    res[name] = dict(sun_share_day4=sh, mean_n_day4=n, invalid=bool(s["invalid"]), n_max=s["n_max"],
                     harm_ratio=s["harm"] / s["food"] if s["food"] else None)
    print(name, res[name], flush=True)
with open(os.path.join(OUT, "c13.json"), "w") as fh:
    json.dump(res, fh, indent=1)
print("C13 CHECK DONE", flush=True)
