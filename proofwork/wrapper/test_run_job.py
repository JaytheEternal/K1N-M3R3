# test_run_job.py - proof for run-job.ps1 (the one-command job wrapper). Uses FAKE runner/after-run scripts: no GPU, no Studio.
# Run: python -B test_run_job.py   -> prints RUN-JOB OK when every check passes.
import os, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
T = os.path.join(HERE, '_t')
WRAP = os.path.join(HERE, 'run-job.ps1')
BOM = b'\xef\xbb\xbf'
HEADER = '# GPU booking (one line per booking; delete your line when done). Format: window | model | since (EST) | expected end | why'

FAKE_RUNNER = r'''param([string]$PromptFile,[string]$WorkDir,[string]$Label,[string]$Role,[string]$Model,[int]$MaxTurns,[string]$TestCmd,[int]$StallMinutes,[int]$MaxMinutes)
$b = [IO.File]::ReadAllText($env:FAKE_BOOKING)
$booked = if ($b -match ("(?m)^KINTEST \| " + [regex]::Escape($Model) + " \|")) { 'yes' } else { 'no' }
[IO.File]::WriteAllText((Join-Path $env:FAKE_DIR 'runner_called.txt'), "label=$Label|model=$Model|turns=$MaxTurns|max=$MaxMinutes|test=$TestCmd|booked=$booked")
if ($env:FAKE_EDIT_TEST) { Add-Content -LiteralPath $env:FAKE_EDIT_TEST '# tampered' }
if ($env:FAKE_RUN_MODE -eq 'throw') { throw 'fake runner blew up' }
if ($env:FAKE_RUN_MODE -eq 'fail') { exit 1 }
exit 0
'''
FAKE_AFTER = r'''param([string]$Label,[string]$TestFile,[string]$ApprovedTest,[string]$Note,[string]$Lesson,[string]$ReleaseBooking,[switch]$DryRun)
[IO.File]::WriteAllText((Join-Path $env:FAKE_DIR 'afterrun_called.txt'), "label=$Label|release=$ReleaseBooking|note=$Note|test=$TestFile|approved=$ApprovedTest")
$keep = @([IO.File]::ReadAllLines($env:FAKE_BOOKING) | Where-Object { $_ -notlike "$ReleaseBooking |*" })
[IO.File]::WriteAllText($env:FAKE_BOOKING, ($keep -join "`n"), (New-Object Text.UTF8Encoding($false)))
exit 0
'''

FAKE_LINT = r'''import os, sys
open(os.path.join(os.environ['FAKE_DIR'], 'lint_called.txt'), 'w').write(' '.join(sys.argv[1:]))
if os.environ.get('FAKE_LINT') == 'fail':
    print('ERROR size: 9999 words is too long')
    print('BRIEF LINT FAIL (1 errors, 0 warnings)')
    sys.exit(1)
print('BRIEF LINT OK (0 warnings)')
'''

def fail(msg):
    print('FAIL ' + msg); sys.exit(1)

def setup(extra_lines=()):
    if os.path.isdir(T): shutil.rmtree(T)
    os.makedirs(T)
    with open(os.path.join(T, 'fake_runner.ps1'), 'w', encoding='utf-8') as f: f.write(FAKE_RUNNER)
    with open(os.path.join(T, 'fake_after.ps1'), 'w', encoding='utf-8') as f: f.write(FAKE_AFTER)
    with open(os.path.join(T, 'fake_lint.py'), 'w', encoding='utf-8') as f: f.write(FAKE_LINT)
    with open(os.path.join(T, 'ok.py'), 'w') as f: f.write('print("check fine")\n')
    with open(os.path.join(T, 'bad.py'), 'w') as f: f.write('import sys\nprint("check broke")\nsys.exit(1)\n')
    with open(os.path.join(T, 'brief.txt'), 'w') as f: f.write('fake brief\n')
    text = '\r\n'.join([HEADER] + list(extra_lines)) + '\r\n'
    with open(os.path.join(T, 'booking.md'), 'wb') as f: f.write(BOM + text.encode('utf-8'))

def booking_bytes():
    with open(os.path.join(T, 'booking.md'), 'rb') as f: return f.read()

def read(name):
    p = os.path.join(T, name)
    if not os.path.exists(p): return None
    with open(p, encoding='utf-8-sig') as f: return f.read()

def run(mode='ok', check='', extra=(), studio=False, lint='ok', edit_test=''):
    env = dict(os.environ, FAKE_BOOKING=os.path.join(T, 'booking.md'), FAKE_DIR=T, FAKE_RUN_MODE=mode, FAKE_LINT=lint, FAKE_EDIT_TEST=edit_test)
    args = ['powershell', '-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-File', WRAP,
            '-Window', 'KINTEST', '-PromptFile', os.path.join(T, 'brief.txt'), '-WorkDir', T, '-Label', 'job-x',
            '-Model', 'qwen4-32k', '-MaxTurns', '12', '-MaxMinutes', '9', '-TestCmd', 'python -B test_y.py',
            '-RunnerScript', os.path.join(T, 'fake_runner.ps1'), '-AfterRunScript', os.path.join(T, 'fake_after.ps1'),
            '-BookingFile', os.path.join(T, 'booking.md'), '-LintScript', os.path.join(T, 'fake_lint.py')]
    if not studio: args.append('-NoStudio')
    if check: args += ['-CheckCmd', check]
    args += list(extra)
    r = subprocess.run(args, capture_output=True, text=True, env=env, timeout=120)
    return r.returncode, r.stdout + r.stderr

def released_ok(tag):
    b = booking_bytes()
    if not b.startswith(BOM): fail(tag + ' booking file lost its BOM')
    if b'KINTEST' in b: fail(tag + ' booking line not released')
    if HEADER.encode('utf-8') not in b: fail(tag + ' booking header damaged')
    if b'\n' in b.replace(b'\r\n', b''): fail(tag + ' booking file not CRLF')

PART = sys.argv[1] if len(sys.argv) > 1 else 'all'
def on(n):
    return PART == 'all' or (PART == 'part1' and n in (1, 5, 7))

if on(1):
    # 1. -DryRun changes nothing and runs nothing
    setup(); before = booking_bytes()
    code, out = run(check='python -B ok.py', extra=['-DryRun'])
    if code != 0 or 'DRY ' not in out: fail('1 dry run: exit %s, no DRY lines' % code)
    if booking_bytes() != before or read('runner_called.txt') or read('afterrun_called.txt'): fail('1 dry run changed or ran something')
    print('OK 1 dry run')


if on(2):
    # 2. normal job: booked during the run, params passed, check PASS, after-run called, booking released with BOM + CRLF
    setup()
    code, out = run(check='python -B ok.py')
    r = read('runner_called.txt') or ''
    if 'label=job-x|model=qwen4-32k|turns=12|max=9|test=python -B test_y.py|booked=yes' != r: fail('2 runner saw: ' + r)
    a = read('afterrun_called.txt') or ''
    if not a.startswith('label=job-x|release=KINTEST|') or 'check PASS' not in a: fail('2 after-run saw: ' + a)
    if code != 0 or 'CHECK PASS' not in out or 'JOB job-x DONE exit 0' not in out: fail('2 normal job: exit %s' % code)
    released_ok('2')
    print('OK 2 normal job')


if on(3):
    # 3. runner exit 1 + failing check -> exit 1, still released, note says FAIL
    setup()
    code, out = run(mode='fail', check='python -B bad.py')
    a = read('afterrun_called.txt') or ''
    if code != 1 or 'CHECK FAIL' not in out or 'check FAIL' not in a: fail('3 failing job: exit %s, after-run %s' % (code, a))
    released_ok('3')
    print('OK 3 failing job')


if on(4):
    # 4. runner throws -> booking still released, after-run still called, exit not 0
    setup()
    code, out = run(mode='throw', check='python -B ok.py')
    if code == 0 or not read('afterrun_called.txt'): fail('4 throw: exit %s or after-run skipped' % code)
    released_ok('4')
    print('OK 4 runner crash still cleans up')


if on(5):
    # 5. another window holds the GPU -> exit 3, nothing touched, nothing run
    setup(['BOT | gpt-oss-64k | 12/10 9:00 PM | ~11:00 PM | review']); before = booking_bytes()
    code, out = run(check='python -B ok.py')
    if code != 3 or 'BUSY' not in out: fail('5 busy: exit %s' % code)
    if booking_bytes() != before or read('runner_called.txt'): fail('5 busy: booking changed or runner ran')
    print('OK 5 busy GPU refused')


if on(6):
    # 6. our OWN stale line does not block; no duplicate; released after
    setup(['KINTEST | old-model | 12/10 1:00 PM | ~2:00 PM | stale'])
    code, out = run(check='python -B ok.py')
    if code != 0 or 'booked=yes' not in (read('runner_called.txt') or ''): fail('6 own stale line: exit %s' % code)
    released_ok('6')
    print('OK 6 own stale line ok')


if on(7):
    # 7. Studio not reachable -> exit 4 before booking, nothing run
    setup(); before = booking_bytes()
    code, out = run(check='python -B ok.py', studio=True, extra=['-StudioUrl', 'http://127.0.0.1:9'])
    if code != 4 or 'STUDIO DOWN' not in out: fail('7 studio down: exit %s' % code)
    if booking_bytes() != before or read('runner_called.txt'): fail('7 studio down: booking changed or runner ran')
    print('OK 7 studio down refused')


if on(8):
    # 8. no -CheckCmd -> CHECK none; own -Note kept and check result appended
    setup()
    code, out = run(extra=['-Note', 'my words here'])
    a = read('afterrun_called.txt') or ''
    if code != 0 or 'CHECK none' not in out or 'my words here' not in a or 'check none' not in a: fail('8 note/no check: exit %s, %s' % (code, a))
    released_ok('8')
    print('OK 8 note + no check')

# 9. the brief is linted FIRST (brief, model, workdir, test command passed); a lint error -> exit 5, nothing booked or run
if on(9):
    setup(); before = booking_bytes()
    code, out = run(check='python -B ok.py', lint='fail')
    l = read('lint_called.txt') or ''
    if code != 5 or 'LINT ERROR size' not in out or 'JOB job-x DONE exit 5' not in out: fail('9 lint fail: exit %s' % code)
    if booking_bytes() != before or read('runner_called.txt'): fail('9 lint fail: booking changed or runner ran')
    if 'brief.txt' not in l or '--model qwen4-32k' not in l or '--testcmd python -B test_y.py' not in l or '--workdir' not in l:
        fail('9 lint args: ' + l)
    setup()
    code, out = run(check='python -B ok.py', extra=['-SkipLint'], lint='fail')
    if code != 0 or read('lint_called.txt'): fail('9 -SkipLint: exit %s or linter still ran' % code)
    released_ok('9')
    print('OK 9 lint first')

# 10. -FreezeTest: copied before the run, passed to after-run; a worker that edits it -> exit 1; a missing one -> exit 5
if on(10):
    FT_BODY = 'print(1)' + chr(10)
    setup()
    ft = os.path.join(T, 'fixed_test.py')
    with open(ft, 'w') as f: f.write(FT_BODY)
    code, out = run(check='python -B ok.py', extra=['-FreezeTest', ft, '-FreezeDir', T])
    frozen = os.path.join(T, 'job-x.frozen.py')
    a = read('afterrun_called.txt') or ''
    if code != 0 or 'FREEZE ' not in out or read('job-x.frozen.py') != FT_BODY: fail('10 freeze: exit %s' % code)
    if ('test=' + ft) not in a or ('approved=' + frozen) not in a: fail('10 freeze after-run args: ' + a)
    setup()
    with open(ft, 'w') as f: f.write(FT_BODY)
    code, out = run(check='python -B ok.py', extra=['-FreezeTest', ft, '-FreezeDir', T], edit_test=ft)
    if code != 1 or 'FREEZE CHANGED' not in out or read('job-x.frozen.py') != FT_BODY: fail('10 tampered: exit %s' % code)
    released_ok('10')
    setup(); before = booking_bytes()
    code, out = run(check='python -B ok.py', extra=['-FreezeTest', os.path.join(T, 'nope.py'), '-FreezeDir', T])
    if code != 5 or 'FREEZE MISSING' not in out or booking_bytes() != before or read('runner_called.txt'):
        fail('10 missing: exit %s' % code)
    print('OK 10 freeze test')

if os.path.isdir(T): shutil.rmtree(T)
print('RUN-JOB PART1 OK' if PART == 'part1' else 'RUN-JOB OK')
