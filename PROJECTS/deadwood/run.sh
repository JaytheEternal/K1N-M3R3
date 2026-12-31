# run.sh -- waits until the graphics card is free (no booking, no viewer open, enough memory), books it, tries 4 stretches, then counts both worlds.
cd "$(dirname "$0")/../.."; R=$PWD; O=F:/Kinmere-data/deadwood; mkdir -p $O/tmp; export TEMP=$O/tmp TMP=$O/tmp TMPDIR=$O/tmp
B=$R/../../Claude-Handoffs/GPU-BOOKING.md
free() { powershell -NoProfile -Command '[int]((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1024)'; }
lines() { tail -n +2 $B | grep -c '|'; }
sims() { powershell -NoProfile -Command '@(Get-CimInstance Win32_Process | ? { $_.Name -match "^(python|pythonw|kinmere)" -and $_.CommandLine -match "Kinmere|start.py|viewer" -and $_.CommandLine -notmatch "unsloth|book.py" }).Count'; }
unbook() { python -B tools/book.py del "Kinmere deadwood | none" >/dev/null; }
trap unbook EXIT; ok=0
for i in $(seq 1 700); do
  if [ "$(lines)" = 0 ] && [ "$(sims)" = 0 ] && [ "$(free)" -ge 4400 ]; then
    python -B tools/book.py add "Claude-Project: Kinmere deadwood | none (sim) | $(python -B tools/book.py stamp) | +40 min | who eats the waste of dead trees, two replays" >/dev/null; sleep 45
    [ "$(lines)" = 1 ] && [ "$(sims)" = 0 ] && { ok=1; break; }; unbook
  fi; sleep 60
done
[ $ok = 1 ] || { echo "NOT STARTED: free $(free) MB, bookings $(lines), worlds open $(sims)"; exit 1; }
for x in "mixed 15" "mixed" "spec"; do set -- $x
  [ -z "$2" ] && [ -f $O/$1-meals.npz ] && continue
  python -B proofwork/guard_run.py --limit 2400 -- python -B PROJECTS/deadwood/who_eats.py $1 $O $2 2>&1 | tail -25; X=${PIPESTATUS[0]}
  [ $X = 0 ] || { echo "$x exit $X"; exit $X; }
done; echo BOTH DONE
