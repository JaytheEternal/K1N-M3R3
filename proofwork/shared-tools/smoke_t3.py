# smoke_t3.py - Claude's quick smoke check for the T3 code job (the real proof is test_test_check.py).
import os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, 'test_check.py')
SPEC = """## INTERFACE TABLE
| part | name | signature | returns | notes |
|------|------|-----------|---------|-------|
| P1 | mod.add | add(a, b) | int | new |

## PARTS
P1. add two numbers.

## FILES
"""
RUNNER_OK = """
if __name__ == '__main__':
    bad = 0
    for name, fn in [('test_p1_add', test_p1_add)]:
        try:
            fn()
        except AssertionError:
            print('FAIL: ' + name)
            bad += 1
    print('MOD OK' if not bad else 'MOD FAIL')
    sys.exit(1 if bad else 0)
"""
RUNNER_NO_EXIT = """
if __name__ == '__main__':
    try:
        test_p1_add()
    except AssertionError:
        print('FAIL: test_p1_add')
    print('MOD OK')
"""
TEST_HEAD = "import sys\nimport mod\n\n\ndef test_p1_add():\n    assert mod.add(2, 3) == 5\n"


def case(runner):
    d = tempfile.mkdtemp()
    open(os.path.join(d, 'mod.py'), 'w').write('def add(a, b):\n    return a + b\n')
    open(os.path.join(d, 'spec.txt'), 'w').write(SPEC)
    t = os.path.join(d, 'test_mod.py')
    open(t, 'w').write(TEST_HEAD + runner)
    r = subprocess.run([sys.executable, '-B', TOOL, '--test', t, '--spec', os.path.join(d, 'spec.txt')],
                       capture_output=True, text=True, timeout=300)
    print(r.stdout.strip())
    left = [f for f in os.listdir(d) if f.startswith('_tc_forced_')]
    return r, left


problems = []
r, left = case(RUNNER_OK)
if r.returncode != 0 or 'TEST CHECK OK' not in r.stdout or 'CLAUDE READ: lines 6' not in r.stdout:
    problems.append('good file: exit %d, want 0 + TEST CHECK OK + CLAUDE READ: lines 6' % r.returncode)
if left:
    problems.append('forced copy left behind: %s' % left)
r, left = case(RUNNER_NO_EXIT)
if r.returncode != 1 or 'FLAG failexit' not in r.stdout:
    problems.append('runner without sys.exit: exit %d, want 1 + FLAG failexit' % r.returncode)
for pr in problems:
    print('FAIL: ' + pr)
print('SMOKE T3 OK' if not problems else 'SMOKE T3 FAIL')
sys.exit(0 if not problems else 1)
