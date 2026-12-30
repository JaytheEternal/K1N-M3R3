# books the card, waits, reads the booking again, runs the replay under the memory guard, frees the card
export TEMP='F:\Kinmere-data\rings-1230' TMP='F:\Kinmere-data\rings-1230' TMPDIR='F:\Kinmere-data\rings-1230'
B=../../Claude-Handoffs/GPU-BOOKING.md   # run from the repo folder
python -B tools/book.py wait "Claude-Project: Kinmere rings" --max-min 60 || exit 3
python -B tools/book.py add "Claude-Project: Kinmere rings | none (sim) | $(python -B tools/book.py stamp) | 15 minutes | replay of the big world, who stays on the forest rings"
sleep 30
if [ "$(tail -n +2 $B | grep -c '|')" = 1 ]; then
python -B proofwork/guard_run.py --limit 1800 -- python -B PROJECTS/rings/replay.py F:/Kinmere-data/bigworld-1230/code/gpu "$(pwd -W)"/saves/world_N200_seed2_step157147.kin F:/Kinmere-data/rings-1230/replay ${1:-400}
X=$?; else echo NOT ALONE; X=9; fi
python -B tools/book.py del "Kinmere rings |"; exit $X
