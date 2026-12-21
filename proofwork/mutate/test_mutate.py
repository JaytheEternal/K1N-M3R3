# test_mutate.py - proof for mutate.py (the generic planted-bug runner). Uses a tiny fake project: fast, no GPU.
# Run: python -B test_mutate.py   -> prints MUTATE OK when every check passes.
import os, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
T = os.path.join(HERE, '_mt')
MUT = os.path.join(HERE, 'mutate.py')
NL = chr(10)

CALC = ('def add(a, b):' + NL + '    return a + b' + NL + NL +
        'def scale(x):' + NL + '    y = x * 2' + NL + '    return y' + NL)
TEST_CALC = ('import calc, sys' + NL +
             'ok = calc.add(2, 3) == 5 and calc.scale(4) == 8' + NL +
             'print("CALC OK" if ok else "FAIL calc wrong")' + NL +
             'sys.exit(0 if ok else 1)' + NL)


def fail(msg):
    print('FAIL ' + msg)
    sys.exit(1)


def fresh():
    if os.path.isdir(T):
        shutil.rmtree(T)
    os.makedirs(os.path.join(T, 'proj'))
    with open(os.path.join(T, 'proj', 'calc.py'), 'w', encoding='utf-8', newline=NL) as f:
        f.write(CALC)
    with open(os.path.join(T, 'proj', 'test_calc.py'), 'w', encoding='utf-8', newline=NL) as f:
        f.write(TEST_CALC)


def mutants(text):
    p = os.path.join(T, 'mutants.txt')
    with open(p, 'w', encoding='utf-8', newline=NL) as f:
        f.write(text)
    return p


def run(mfile, timeout_s=None):
    args = [sys.executable, '-B', MUT, '--dir', os.path.join(T, 'proj'), '--test', 'python -B test_calc.py',
            '--ok', 'CALC OK', '--mutants', mfile]
    if timeout_s:
        args += ['--timeout', str(timeout_s)]
    r = subprocess.run(args, capture_output=True, text=True, timeout=120)
    return r.returncode, r.stdout + r.stderr


def has(out, start, name):
    return any(l.startswith(start + ' ' + name) for l in out.splitlines())


def block(name, old, new, f='calc.py'):
    return '=== MUTANT ' + name + ' (' + f + ') ===' + NL + 'OLD:' + NL + old + NL + 'NEW:' + NL + new + NL + NL


# 1. two real bugs (one is a 2-line OLD) -> both CAUGHT, REFERENCE PASS first, summary 2/2, exit 0
fresh()
m = mutants(block('minus', '    return a + b', '    return a - b') +
            block('triple', '    y = x * 2' + NL + '    return y', '    y = x * 3' + NL + '    return y'))
code, out = run(m)
first = out.splitlines()[0] if out else ''
if not first.startswith('REFERENCE PASS'):
    fail('1: first line must be REFERENCE PASS, got: ' + first)
if code != 0 or not has(out, 'CAUGHT', 'minus') or not has(out, 'CAUGHT', 'triple') or 'MUTANTS 2/2 CAUGHT' not in out:
    fail('1 caught: exit %s:%s%s' % (code, NL, out))
print('OK 1 caught')

# 2. an equivalent change (a + b -> b + a) is MISSED -> summary 1/2, exit 1
fresh()
m = mutants(block('minus', '    return a + b', '    return a - b') + block('swap', '    return a + b', '    return b + a'))
code, out = run(m)
if code != 1 or not has(out, 'MISSED', 'swap') or 'MUTANTS 1/2 CAUGHT' not in out:
    fail('2 missed: exit %s:%s%s' % (code, NL, out))
print('OK 2 missed')

# 3. OLD text not found / found twice -> SKIP lines (count found), exit 1; the other mutant still runs
fresh()
m = mutants(block('ghost', '    return a * b', '    return 0') + block('both', '    return ', '    return 0 + ') +
            block('minus', '    return a + b', '    return a - b'))
code, out = run(m)
if not has(out, 'SKIP', 'ghost') or not has(out, 'SKIP', 'both') or not has(out, 'CAUGHT', 'minus') or code != 1:
    fail('3 skip: exit %s:%s%s' % (code, NL, out))
skip_both = [l for l in out.splitlines() if l.startswith('SKIP both')][0]
if '2 times' not in skip_both:
    fail('3 skip: want "2 times" in: ' + skip_both)
print('OK 3 skip')

# 4. a mutant that hangs -> CAUGHT (timeout) with --timeout 3
fresh()
m = mutants(block('hang', '    return a + b', '    while True:' + NL + '        pass'))
code, out = run(m, timeout_s=3)
line = [l for l in out.splitlines() if l.startswith('CAUGHT hang')]
if code != 0 or not line or 'timeout' not in line[0]:
    fail('4 timeout: exit %s:%s%s' % (code, NL, out))
print('OK 4 timeout caught')

# 5. the unmutated test fails -> REFERENCE FAIL, exit 2, no mutant runs
fresh()
with open(os.path.join(T, 'proj', 'calc.py'), 'w', encoding='utf-8', newline=NL) as f:
    f.write(CALC.replace('a + b', 'a + b + 1'))
code, out = run(mutants(block('minus', '    return a + b + 1', '    return a - b')))
if code != 2 or 'REFERENCE FAIL' not in out or 'CAUGHT' in out or 'MISSED' in out:
    fail('5 reference: exit %s:%s%s' % (code, NL, out))
print('OK 5 reference must pass first')

# 6. the real project folder is never changed, and no temp copies are left in it
fresh()
run(mutants(block('minus', '    return a + b', '    return a - b')))
with open(os.path.join(T, 'proj', 'calc.py'), encoding='utf-8') as f:
    if f.read() != CALC:
        fail('6: mutate.py CHANGED the real calc.py')
if sorted(os.listdir(os.path.join(T, 'proj'))) not in (['calc.py', 'test_calc.py'],
                                                       ['__pycache__', 'calc.py', 'test_calc.py']):
    fail('6: extra files left in the project: %s' % os.listdir(os.path.join(T, 'proj')))
print('OK 6 project untouched')

# 7. Windows line endings (CRLF) still get the bug planted; sub-folders are NOT copied (runs/ saves/ can be GB)
fresh()
with open(os.path.join(T, 'proj', 'calc.py'), 'wb') as f:
    f.write(CALC.replace(NL, chr(13) + NL).encode('utf-8'))
os.makedirs(os.path.join(T, 'proj', 'runs'))
code, out = run(mutants(block('minus', '    return a + b', '    return a - b') +
                        block('peek', '    y = x * 2', '    import os' + NL + '    y = x * (3 if os.path.isdir("runs") else 2)')))
if code != 1 or not has(out, 'CAUGHT', 'minus') or not has(out, 'MISSED', 'peek'):
    fail('7 crlf/folders: want minus CAUGHT (CRLF) and peek MISSED (no runs/ copied), exit %s:%s%s' % (code, NL, out))
print('OK 7 CRLF + no sub-folders')

shutil.rmtree(T)
print('MUTATE OK')
