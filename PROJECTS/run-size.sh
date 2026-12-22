#!/bin/sh
# BV2-S queue (PROJECTS/BV2-S-design.md). One process per run; a finished run (its .json exists) is skipped, so starting
# this script again goes on where it stopped. To stop after the current run: create PROJECTS/size-stop.
# Usage: run-size.sh main        the 20 main runs
#        run-size.sh harm 4096   the 20 main runs, then the 8 harm runs   (DRY=1 only prints the order)
cd "$(dirname "$0")/../gpu" || exit 1
LOG=../PROJECTS/size-queue.log
one() {   # seed cell out hz16
  [ -e "../runs/$3/$2.json" ] && return 0
  [ -e ../PROJECTS/size-stop ] && { echo "STOPPED before $3 $2 $(date)" >> $LOG; exit 0; }
  if [ -n "$DRY" ]; then echo "$3 $2 hz16 $4"; return 0; fi
  echo "START $3 $2 $(date)" >> $LOG
  python -B bp_size.py --branch ../runs/f5-s$1/branch.npz --push ../runs/walk-s$1/push.json --out ../runs/$3 \
    --days 16 --hz16 $4 --cells $2 >> ../PROJECTS/$3-run.log 2>&1
  echo "END $3 $2 exit $? $(date)" >> $LOG
}
main() {
  for c in free c20 fixed c5; do for s in 1 7; do one $s $c size-s$s 0; done; done
  for c in free_drift c20_drift; do for s in 1 7; do one $s $c size-s$s 0; done; done
  for c in free c20 fixed c5; do for s in 8 9; do one $s $c size-s$s 0; done; done
}
harm() {
  for s in 1 7 8 9; do for c in free c20; do one $s $c size-h$1-s$s $1; done; done   # consult 24
}
if [ -z "$DRY" ]; then   # gate: the tests must pass on this machine first (~2 min)
  python -B test_size.py > ../PROJECTS/size-test.log 2>&1
  tail -1 ../PROJECTS/size-test.log | grep -q "^SIZE OK" || { echo "GATE FAILED $(date)" >> $LOG; exit 1; }
  echo "GATE OK $(date)" >> $LOG
fi
for pass in 1 2; do   # pass 2 only retries runs that failed
  main
  [ "$1" = harm ] && harm "$2"
  [ -n "$DRY" ] && break
done
echo "QUEUE DONE $(date)" >> $LOG
