#!/bin/sh
# The four runs on the natural map (PROJECTS/lowlands/spec-NATURAL.md). A finished run (its .json exists) is skipped.
# To stop after the current run: create PROJECTS/natural-stop.
cd "$(dirname "$0")/../gpu" || exit 1
LOG=../PROJECTS/natural-queue.log
OUT=../runs/natural
mkdir -p $OUT
python -B terrain.py --selftest | tail -1 | grep -q "SELFTEST OK" || { echo "GATE FAILED $(date)" >> $LOG; exit 1; }
for r in "mixed 1" "mixed 7" "spec 1" "spec 7"; do
  t=${r% *}; s=${r#* }; n=nat-$t-s$s
  [ "$t" = spec ] && f=../runs/f5-s$s/branch.npz || f=../runs/size-s$s/fixed-world.npz
  [ -e ../PROJECTS/natural-stop ] && { echo "STOPPED before $n $(date)" >> $LOG; exit 0; }
  [ -e "$OUT/$n.json" ] && continue
  echo "START $n $(date)" >> $LOG
  python -B bp_terrain.py --start "$f" --arm nat --days 16 --out $OUT --name "$n" --closeups 1,8,16 --no-bets "start worlds, spec-NATURAL.md" >> $OUT/run.log 2>&1
  echo "END $n exit $? $(date)" >> $LOG
done
echo "QUEUE DONE $(date)" >> $LOG
