# smoke_t1.py - Claude's quick smoke check for the T1 code job (the real proof is test_brief_make.py).
import os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, 'brief_make.py')
d = tempfile.mkdtemp()
task = os.path.join(d, 'task.txt')
out = os.path.join(d, 'brief.txt')
open(task, 'w', encoding='utf-8', newline='\n').write('CHANGES:\n1. add a line.\n\n\n')
cmd = [sys.executable, '-B', TOOL, '--job', 'SMK', '--kind', 'code', '--files', 'a.py', 'b.py',
       '--test-cmd', 'python -B test_a.py', '--ok', 'A OK', '--task', task, '--out', out]
r = subprocess.run(cmd, capture_output=True, text=True)
print(r.stdout.strip())
problems = []
if r.returncode != 0:
    problems.append('exit %d' % r.returncode)
lines = open(out, encoding='utf-8').read().split('\n') if os.path.isfile(out) else []
want = [
    'SIM code job SMK. Edit ONLY these files in this folder: a.py, b.py. Do not edit any other file.',
    'They work today. Make exactly the CHANGES below; change nothing else. Read the parts you change first. The SPEC wins over anything else.',
    '', 'CHANGES:', '1. add a line.', '',
    'HOW TO WORK: change the files with the Edit tool, one small edit per change. Never write { and " next to each other.',
    'The ONLY command you may run is exactly:  python -B test_a.py',
    'Done = it prints A OK. Rerunning an unchanged test is not a try.',
    'If a spec rule cannot be true, stop after 3 tries and reply SPEC PROBLEM: one line.',
    'Reply AS SOON AS it prints A OK: one line.', '']
if lines != want:
    problems.append('brief lines differ: %r' % lines)
if 'BRIEF LINT OK' not in r.stdout:
    problems.append('no BRIEF LINT OK')
r2 = subprocess.run(cmd[:5] + ['--kind', 'proof'] + cmd[7:], capture_output=True, text=True)
if r2.returncode != 2:
    problems.append('proof with 2 files: exit %d, want 2' % r2.returncode)
for pr in problems:
    print('FAIL: ' + pr)
print('SMOKE T1 OK' if not problems else 'SMOKE T1 FAIL')
sys.exit(0 if not problems else 1)
