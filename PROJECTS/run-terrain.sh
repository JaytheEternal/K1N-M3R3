#!/bin/sh
# TR1 lowlands queue (PROJECTS/lowlands/spec-TR1.md section 4). One process per run; a finished run (its .json exists) is skipped,
# so starting this script again goes on where it stopped. To stop after the current run: create PROJECTS/terrain-stop.
# Order: SHAM and LOW (8 runs), LOW+FOOD (4 runs), then the runs that are still rising go on to day 24 with their SHAM twins.
# Usage: run-terrain.sh   (DRY=1 only prints the order)
cd "$(dirname "$0")/../gpu" || exit 1
LOG=../PROJECTS/terrain-queue.log
OUT=../runs/tr1
stop() { [ -e ../PROJECTS/terrain-stop ] && { echo "STOPPED before $1 $(date)" >> $LOG; exit 0; }; return 0; }
one() {   # arm start seed
  n=$1-$2-s$3
  [ "$2" = spec ] && f=../runs/f5-s$3/branch.npz || f=../runs/size-s$3/fixed-world.npz
  [ -e "$OUT/$n.json" ] && return 0
  if [ -n "$DRY" ]; then echo "$n $f"; return 0; fi
  stop "$n"
  echo "START $n $(date)" >> $LOG
  python -B bp_terrain.py --start "$f" --arm "$1" --days 16 --out $OUT --name "$n" --no-bets "bars set beforehand in spec-TR1.md" >> $OUT/run.log 2>&1
  echo "END $n exit $? $(date)" >> $LOG
}
runs() {
  for t in spec mixed; do for s in 1 7; do for a in sham low; do one $a $t $s; done; done; done
  for t in spec mixed; do for s in 1 7; do one food $t $s; done; done
}
if [ -n "$DRY" ]; then runs; exit 0; fi
mkdir -p $OUT
for t in test_terrain:TERRAIN test_terrain2:TERRAIN2 test_bp_terrain:"BP TERRAIN"; do   # gate: the tests pass on this machine first
  python -B "${t%%:*}.py" > ../PROJECTS/terrain-test.log 2>&1
  tail -1 ../PROJECTS/terrain-test.log | grep -q "^${t#*:} OK" || { echo "GATE FAILED ${t%%:*} $(date)" >> $LOG; exit 1; }
done
echo "GATE OK $(date)" >> $LOG
runs; runs   # the second pass only retries runs that failed
for n in $(python -B ../PROJECTS/terrain_report.py --out $OUT --rising | tr -d '\r'); do
  [ -e "$OUT/$n-x.json" ] && continue
  stop "$n-x"
  echo "START $n-x $(date)" >> $LOG
  python -B bp_terrain.py --extend "$n" --out $OUT --days 8 --no-bets "bars set beforehand in spec-TR1.md" >> $OUT/run.log 2>&1
  echo "END $n-x exit $? $(date)" >> $LOG
done
echo "QUEUE DONE $(date)" >> $LOG
