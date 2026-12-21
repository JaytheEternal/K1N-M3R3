# smoke_t2.py - Claude's quick smoke check for the T2 code job (the real proof is test_brief_fix.py).
import os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, 'brief_fix.py')


def run(path, *extra):
    r = subprocess.run([sys.executable, '-B', TOOL, path] + list(extra), capture_output=True, text=True)
    print(r.stdout.strip())
    return r


d = tempfile.mkdtemp()
p = os.path.join(d, 'b.txt')
open(p, 'w', encoding='utf-8', newline='\n').write('Use the Grep tool on {"a": 1} “q”.\n')
r = run(p, '--no-lint')
t = open(p, encoding='utf-8').read()
problems = []
if r.returncode != 0:
    problems.append('exit %d' % r.returncode)
for want in ('FIX nonascii: 2', 'FIX braces: 1', 'FIX tools: 1', 'FIX endlines: 2', 'FIXED 6 changes'):
    if want not in r.stdout:
        problems.append('missing output: ' + want)
if not t.startswith('Use grep -n in Bash on { "a": 1} "q".\n'):
    problems.append('first line wrong: ' + repr(t.split('\n')[0]))
if 'SPEC PROBLEM' not in t:
    problems.append('SPEC PROBLEM line not appended')
before = open(p, 'rb').read()
r2 = run(p, '--no-lint')
if 'NO FIXES' not in r2.stdout or open(p, 'rb').read() != before:
    problems.append('second run not NO FIXES / bytes changed')
for pr in problems:
    print('FAIL: ' + pr)
print('SMOKE T2 OK' if not problems else 'SMOKE T2 FAIL')
sys.exit(0 if not problems else 1)
