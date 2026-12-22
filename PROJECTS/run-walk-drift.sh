#!/bin/sh
# Persistence test follow-up (Owner OK 12/21): the slow steady drift with harm 1/4, seeds 1 and 7, ~17 min GPU.
cd "$(dirname "$0")/../gpu" || exit 1
for s in 1 7; do
  python -B bp_walk.py --branch ../runs/f5-s$s/branch.npz --out ../runs/walk-s$s --days 4 --cells drift_hz4 \
    >> ../PROJECTS/walk-s$s-run.log 2>&1
  echo "seed $s drift_hz4 exit $? $(date)"
done
