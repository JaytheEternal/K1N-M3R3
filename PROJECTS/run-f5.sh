#!/bin/sh
# F5 (spec BP-1 F5 + spec BV2 v2 V6): seeds 1, 7, 8, 9, brain-era seeded spin-up, hz 0 / 1/4 + scrambled, 4 days.
cd "$(dirname "$0")/../gpu" || exit 1
for s in 1 7 8 9; do
  if [ "$s" = 1 ]; then pb=../runs/bp-d4-v15/d4.json; else pb=../runs/bp-f4-s$s/d4.json; fi
  echo "=== seed $s $(date)"
  python -B bp_ladder.py --brains --seed $s --ladder 0,16384 --days 4 --capacity 1000000 \
    --out ../runs/f5-s$s --prebrain $pb > ../PROJECTS/f5-s$s-run.log 2>&1
  echo "seed $s exit $? $(date)"
done
