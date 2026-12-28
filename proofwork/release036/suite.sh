# the whole suite on main, one check at a time, each under the memory guard. Run through viewer4/gpu.sh
cd /d/ClaudeDev/Documents/deepseek-harness/Kinmere/gpu
O=../proofwork/release036/suite.txt; : > $O
for n in $(python -B run_checks.py --list | tr -d '\r' | sed 's/ (flaky)//'); do
  python -B ../proofwork/guard_run.py --floor 1.5 --limit 700 -- python -B run_checks.py --only $n 2>&1 | grep -v "^CHECKS OK" >> $O
done
echo "PASSED $(grep -c '^PASS' $O)"; grep -E "^(FAIL|FLAKY|unknown)|exit 97|not started" $O; echo SUITE DONE
