# F4 replicate (spec BP-1 v1.6): hz 0 vs 1/4 on fresh seeds 7-9, each from its own seeded spin-up, 2M cap.
# First a seed-1 hz-0 check: the new --seed/--ladder options must reproduce the registered run's CSVs.
# Usage (from Kinmere): bash PROJECTS/f4_run.sh > PROJECTS/bp-f4-run.log 2>&1
set -u
cd "$(dirname "$0")/../gpu"
echo "START $(date +%H:%M:%S) s1check"
python -B bp_ladder.py --out ../runs/bp-f4-s1check --capacity 2000000 --seed 1 --ladder 0 || echo "FAIL s1check"
for s in 7 8 9; do
  echo "START $(date +%H:%M:%S) seed $s"
  python -B bp_ladder.py --out ../runs/bp-f4-s$s --capacity 2000000 --seed $s --ladder 0,16384 || echo "FAIL seed $s"
done
echo "F4 ALL DONE $(date +%H:%M:%S)"
