"""Free taxis test (Claude Science code review 1a/5.3): the NO-BRAIN Owner world with the built-in food-smell pull
switched OFF (taxis_gain 0) for one sim year. Compare with runs/impact_b0_s1..3 (same world, taxis_gain 0.5, the
default): if population drops without the pull, following the food slope is worth something in this world.
No gpu/ code changes: builds GlobeParams directly and calls baseline_run.run (log.csv + eaten.csv).
  python -B proofwork/run_taxis.py --seed 1 [--taxis 0.0]   -> runs/tx0_s1/
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "gpu"))
import baseline_run      # noqa: E402
import globe_cpu as gc   # noqa: E402
import savegame          # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--seed", type=int, default=1)
ap.add_argument("--taxis", type=float, default=0.0)
a = ap.parse_args()
p = gc.GlobeParams(N=128, F=4, n0=5, capacity=450000, seed=a.seed, sun_total=6000.0, brains=0, taxis_gain=a.taxis)
world = savegame.make("gpu", p)
name = f"tx{int(round(a.taxis * 100))}_s{a.seed}"
root = os.path.normpath(os.path.join(HERE, ".."))
log_path = os.path.join(root, "runs", name, "log.csv")
os.makedirs(os.path.dirname(log_path), exist_ok=True)
steps_to = p.day_steps * p.year_days
secs = baseline_run.run(world, steps_to, log_path, os.path.join(root, "saves", name), 100, steps_to)
print(f"TAXIS RUN {name} DONE step {world.t} in {secs:.0f} s -> {log_path}")
