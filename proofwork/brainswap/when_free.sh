# when_free.sh TENTHS-OF-A-GB command ... -- wait (at most 40 minutes) until that much memory is free, then run the command under the guard at its usual floor
need=$1; shift
for i in $(seq 160); do
  f=$(powershell -NoProfile -Command "[int]((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1MB*10)")
  [ "$f" -ge "$need" ] && exec python -B proofwork/guard_run.py --limit 1200 -- "$@"
  sleep 12
done
echo "NOT STARTED: free memory stayed under $need tenths of a GB (now $f)"; exit 98
