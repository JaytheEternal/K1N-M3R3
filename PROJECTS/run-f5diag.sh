#!/bin/sh
# Consult 22 Q2 step 1 (F5 attribution diagnostic): seeds 1 and 7 from the F5 day-0 saves, 4 cells each, 4 days.
cd "$(dirname "$0")/../gpu" || exit 1
for s in ${SEEDS:-1 7}; do
  echo "=== seed $s $(date)"
  python -B bp_f5diag.py --branch ../runs/f5-s$s/branch.npz --out ../runs/f5diag-s$s --days 4 \
    > ../PROJECTS/f5diag-s$s-run.log 2>&1
  echo "seed $s exit $? $(date)"
done
