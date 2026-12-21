# F3-lite reruns (spec BP-1 v1.7): seeds 8 and 9 at hz 0 and 1/4 from their F4 day-0 saves; seed 8 runs 8 days,
# seed 9 the registered 4. Then the byte / sum check and the seed 8 verdict.
# Usage (from Kinmere): bash PROJECTS/f3_run.sh > PROJECTS/bp-f3-run.log 2>&1
set -u
cd "$(dirname "$0")/../gpu"
echo "START $(date +%H:%M:%S) seed 8 (8 days)"
python -B bp_ladder.py --out ../runs/bp-f3-s8 --capacity 2000000 --branch ../runs/bp-f4-s8/branch.npz --ladder 0,16384 --days 8 || echo "FAIL seed 8"
echo "START $(date +%H:%M:%S) seed 9 (4 days)"
python -B bp_ladder.py --out ../runs/bp-f3-s9 --capacity 2000000 --branch ../runs/bp-f4-s9/branch.npz --ladder 0,16384 || echo "FAIL seed 9"
cd ..
python -B PROJECTS/f3_check.py
echo "F3 ALL DONE $(date +%H:%M:%S)"
