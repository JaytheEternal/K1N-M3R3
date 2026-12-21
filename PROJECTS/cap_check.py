"""Claude 12/19: did F5's 'CAPACITY REACHED spinup' refuse births? Replays F5 seed 1's brain-era seeded spin-up
(bp_ladder.seeded_spinup, same calls), then steps the first hour after add_guild g3 and logs EVERY step's
n_alive, n_split, n_free, births. Refused births per step = max(0, n_split - n_free) (spec LS1 F1).
Determinism check: the hour's last n_alive should match runs/f5-s1/spinup.csv row 1 (380447).
Usage (from gpu/): python -B ../PROJECTS/cap_check.py [seed]"""
import csv
import os
import sys

import numpy as np

sys.path.insert(0, os.getcwd())
import bp_ladder as bl  # noqa: E402
import bp_detect as bd  # noqa: E402
import globe_gpu as gg  # noqa: E402
import dataclasses  # noqa: E402

seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
out = os.path.join("..", "PROJECTS", "cap-check-s%d" % seed)
os.makedirs(out, exist_ok=True)
cap = 1000000
p = dataclasses.replace(bd.world_params("B", False, cap), mut_sigma=0.0, seed=seed)
p = bl.brain_params(p, 16)
k = 1000 * (seed - 1)
w = gg.GpuGlobe(p)
bd.set_founders(w, [0, 2])
bl.track(w, "seed02", 4, out)
bd.add_guild(w, 1, 0.02, np.random.default_rng(2001 + k))
bl.track(w, "seed1", 4, out)
bd.add_guild(w, 3, 0.02, np.random.default_rng(2003 + k))
rows = []
for i in range(2 * bd.DAY // 24 + 1):   # two hours after the add
    r = w.step()
    rows.append(dict(i=i, t=r["t"], n_alive=r["n_alive"], births=r["births"], deaths=r["deaths"],
                     n_split=r["n_split"], n_free=r["n_free"],
                     refused=max(0, r["n_split"] - r["n_free"])))
with open(os.path.join(out, "steps.csv"), "w", newline="") as fh:
    wr = csv.DictWriter(fh, fieldnames=list(rows[0]))
    wr.writeheader()
    wr.writerows(rows)
hour = bd.DAY // 24
na = [x["n_alive"] for x in rows]
ref = [x["refused"] for x in rows]
print("CAP CHECK seed %d: n_alive max %d at step %d; refused total %d over %d steps (%d steps with any); "
      "n_alive after 1 h %d (F5 spinup.csv row 1: 380447 for seed 1)"
      % (seed, max(na), int(np.argmax(na)), sum(ref), len(rows), sum(1 for x in ref if x), na[hour - 1]),
      flush=True)
