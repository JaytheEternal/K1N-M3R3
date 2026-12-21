# proof_run_checks.py - proof for run_checks.py (Kinmere's one-call check suite). Uses a folder of FAKE tests: fast, no GPU.
# Named proof_* (not test_*) so run_checks.py does not discover its own proof.
# Run: python -B proof_run_checks.py   -> prints RUN-CHECKS PROOF OK when every check passes.
import os, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
T = os.path.join(HERE, '_rc_t')
RC = os.path.join(HERE, 'run_checks.py')

FAKES = {
    'test_a.py': 'print("warming up")\nprint("A OK")\n',
    'test_b.py': 'import sys\nprint("B broke")\nsys.exit(1)\n',
    'test_c.py': 'print("FAIL c: wrong value")\nprint("done")\n',
    'test_slow.py': 'import time\ntime.sleep(10)\nprint("SLOW OK")\n',
    'test_cwd.py': 'import os, sys\nok = os.path.basename(os.getcwd()) == "_rc_t"\nprint("CWD OK" if ok else "CWD WRONG " + os.getcwd())\nsys.exit(0 if ok else 1)\n',
    'test_x.TW.py': 'import sys\nsys.exit(1)\n',
    'helper.py': 'import sys\nsys.exit(1)\n',
}


def fail(msg):
    print('FAIL ' + msg)
    sys.exit(1)


def run(*args, timeout=120):
    r = subprocess.run([sys.executable, '-B', RC, '--dir', T] + list(args), capture_output=True, text=True,
                       timeout=timeout)
    return r.returncode, r.stdout + r.stderr


def line_for(out, word, name):
    for l in out.splitlines():
        parts = l.split()
        if len(parts) >= 2 and parts[0] == word and parts[1] == name:
            return l
    return None


if os.path.isdir(T):
    shutil.rmtree(T)
os.makedirs(T)
for name, body in FAKES.items():
    with open(os.path.join(T, name), 'w', encoding='utf-8') as f:
        f.write(body)

# 1. --list: discovered test_*.py by name (sorted, no .TW copies, no other files) + the fixed Kinmere checks
code, out = run('--list')
names = out.split()
for want in ('test_a', 'test_b', 'test_c', 'test_cwd', 'test_slow',
             'brain_selftest', 'savegame_selftest', 'baseline_selftest', 'headless_gpu', 'headless_cpu', 'menutest'):
    if want not in names:
        fail('1 --list: %s missing:\n%s' % (want, out))
if code != 0 or 'test_x.TW' in out or 'test_x' in names or 'helper' in names:
    fail('1 --list: exit %s or lists a .TW copy / helper:\n%s' % (code, out))
if names.index('test_a') > names.index('test_b'):
    fail('1 --list: discovered tests not sorted:\n' + out)
code2, out2 = run('--list', '--no-fixed')
if code2 != 0 or 'menutest' in out2 or 'test_a' not in out2:
    fail('1 --list --no-fixed: fixed checks still listed or test_a gone:\n' + out2)
print('OK 1 list')

# 2. --only one passing check: PASS line shows the LAST output line; summary CHECKS OK 1/1; exit 0
code, out = run('--no-fixed', '--only', 'test_a')
l = line_for(out, 'PASS', 'test_a')
if code != 0 or not l or 'A OK' not in l or 'warming up' in l or 'CHECKS OK 1/1' not in out:
    fail('2 only test_a: exit %s:\n%s' % (code, out))
if line_for(out, 'PASS', 'test_b') or line_for(out, 'FAIL', 'test_b'):
    fail('2 only test_a: other checks ran:\n' + out)
print('OK 2 one passing check')

# 3. all fake checks, timeout 3 s: exit 1 = FAIL (nonzero exit), FAIL (a line starting FAIL), timeout = FAIL; cwd = --dir
code, out = run('--no-fixed', '--timeout', '3')
for name in ('test_b', 'test_c', 'test_slow'):
    if not line_for(out, 'FAIL', name):
        fail('3 all: no FAIL line for %s:\n%s' % (name, out))
if 'timeout' not in (line_for(out, 'FAIL', 'test_slow') or ''):
    fail('3 all: slow check not reported as timeout:\n' + out)
for name in ('test_a', 'test_cwd'):
    if not line_for(out, 'PASS', name):
        fail('3 all: no PASS line for %s:\n%s' % (name, out))
if code != 1 or 'CHECKS FAIL 3 of 5: test_b, test_c, test_slow' not in out:
    fail('3 all: want exit 1 + "CHECKS FAIL 3 of 5: test_b, test_c, test_slow", got exit %s:\n%s' % (code, out))
print('OK 3 failures, FAIL lines, timeout, cwd')

# 4. --flaky names: their failures are reported as FLAKY and do not fail the suite
code, out = run('--no-fixed', '--only', 'test_a,test_b,test_c', '--flaky', 'test_b,test_c')
if not line_for(out, 'FLAKY', 'test_b') or not line_for(out, 'FLAKY', 'test_c'):
    fail('4 flaky: no FLAKY lines:\n' + out)
if code != 0 or 'CHECKS OK 1/3 (flaky failed: test_b, test_c)' not in out:
    fail('4 flaky: want exit 0 + "CHECKS OK 1/3 (flaky failed: test_b, test_c)", got exit %s:\n%s' % (code, out))
print('OK 4 flaky')

# 5. an unknown --only name -> exit 2, nothing run
code, out = run('--no-fixed', '--only', 'test_a,zzz')
if code != 2 or 'unknown check: zzz' not in out or line_for(out, 'PASS', 'test_a'):
    fail('5 unknown: exit %s:\n%s' % (code, out))
print('OK 5 unknown name refused')

# 6. headless_gpu is flaky BY DEFAULT (known environment issue 12/10); --list marks it
code, out = run('--list')
hl = [l for l in out.splitlines() if 'headless_gpu' in l]
if not hl or 'flaky' not in hl[0]:
    fail('6 default flaky: headless_gpu not marked flaky in --list:\n' + out)
print('OK 6 headless_gpu flaky by default')

shutil.rmtree(T)
print('RUN-CHECKS PROOF OK')
