# smoke_t5.py - Claude's quick smoke check for the T5 code job (the real proof is test_run_job_priority.py).
# Temp files only: never the real booking file, runs.csv, Studio or after-run script.
import os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PS = ['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File']
BOM = b'\xef\xbb\xbf'
problems = []


def setup(lines):
    d = tempfile.mkdtemp()
    book = os.path.join(d, 'booking.md')
    open(book, 'wb').write(BOM + ('\r\n'.join(['# GPU booking (test)'] + lines) + '\r\n').encode())
    open(os.path.join(d, 'brief.txt'), 'w').write('x\n')
    open(os.path.join(d, 'fake_runner.ps1'), 'w').write(
        'param($PromptFile,$WorkDir,$Label,$Role,$Model,$MaxTurns,$TestCmd,$StallMinutes,$MaxMinutes)\n'
        'Get-Content -Raw "' + book + '" | Add-Content (Join-Path $WorkDir "seen.txt")\nexit 0\n')
    open(os.path.join(d, 'fake_after.ps1'), 'w').write(
        'param($Label,$Note,$ReleaseBooking,$TestFile,$ApprovedTest)\nexit 0\n')
    return d, book


def job(d, book, label):
    cmd = PS + [os.path.join(HERE, 'run-job-priority.ps1'), '-Window', 'KTEST', '-PromptFile',
                os.path.join(d, 'brief.txt'), '-WorkDir', d, '-Label', label, '-Model', 'fake-model',
                '-RunnerScript', os.path.join(d, 'fake_runner.ps1'), '-AfterRunScript',
                os.path.join(d, 'fake_after.ps1'), '-BookingFile', book, '-PriorityFile',
                os.path.join(d, 'prio.txt'), '-RunsCsv', os.path.join(d, 'runs.csv'), '-NoStudio', '-SkipLint',
                '-PollSeconds', '1', '-GraceSeconds', '2']
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    print(r.stdout.strip())
    return r


d, book = setup([])
start = open(book, 'rb').read()
r = job(d, book, 'smk-free')
if r.returncode != 0 or 'STOP HELP:' not in r.stdout or 'PRIORITY none' not in r.stdout:
    problems.append('free case: exit %d / STOP HELP / PRIORITY none missing' % r.returncode)
if open(book, 'rb').read() != start:
    problems.append('free case: booking bytes changed')
d, book = setup(['BOT | m | x | y | ACTIVE since 3:38 AM'])
r = job(d, book, 'smk-busy')
if r.returncode != 3 or 'BUSY BOT |' not in r.stdout:
    problems.append('busy case: exit %d, want 3 with BUSY BOT' % r.returncode)
d, book = setup(['BOT | m | x | y | IDLE since 4:00 AM'])
r = job(d, book, 'smk-idle')
if r.returncode != 0:
    problems.append('idle case: exit %d, want 0' % r.returncode)
d, book = setup(['KTEST | qwen4-32k | a | b | smk-stop', 'BOT | m | a | b | smk-stop'])
r = subprocess.run(PS + [os.path.join(HERE, 'stop-job.ps1'), '-Window', 'KTEST', '-Label', 'smk-stop',
                         '-BookingFile', book, '-RunsCsv', os.path.join(d, 'none.csv'), '-NoStudio'],
                   capture_output=True, text=True, timeout=120)
print(r.stdout.strip())
want = BOM + b'# GPU booking (test)\r\nBOT | m | a | b | smk-stop\r\n'
if r.returncode != 0 or 'RELEASE KTEST' not in r.stdout or open(book, 'rb').read() != want:
    problems.append('stop-job case: exit %d / RELEASE / file bytes wrong' % r.returncode)
for pr in problems:
    print('FAIL: ' + pr)
print('SMOKE T5 OK' if not problems else 'SMOKE T5 FAIL')
sys.exit(0 if not problems else 1)
