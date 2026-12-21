import os
import shutil
import subprocess
import sys
import tempfile

NL = chr(10)
HERE = os.path.dirname(os.path.abspath(__file__))
LINT = os.path.join(HERE, 'code_lint.py')


def run(*args):
    p = subprocess.run([sys.executable, '-B', LINT] + list(args),
                       stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE)
    out = p.stdout.decode('utf-8').splitlines()
    return p.returncode, out


def ok(n, name):
    print('OK: check' + str(n) + ' ' + name)


def fail(n, reason):
    print('FAIL: check' + str(n) + ' ' + reason)
    sys.exit(1)


def main():
    dirs = []
    try:
        R = tempfile.mkdtemp()
        dirs.append(R)
        Kdir = tempfile.mkdtemp()
        dirs.append(Kdir)
        a = os.path.join(R, 'a.py')
        b = os.path.join(R, 'b.py')
        bTW = os.path.join(R, 'b.TW.py')
        c = os.path.join(R, 'c.py')
        K = os.path.join(Kdir, 'keep.txt')
        keep = os.path.join(R, 'code_lint_keep.txt')
        open(a, 'w').write('import os' + NL + 'import json' + NL + 'print(os.name)' + NL)
        open(b, 'w').write('print(1)' + NL)
        open(bTW, 'w').write('print(1)' + NL)
        open(c, 'w').write('import json' + NL + ('x = 1' + NL) * 10 + 'import csv' + NL)
        rc, out = run('--root', R)
        expect = ['COPY b.TW.py (of b.py)',
                  'IMPORT a.py:2 unused json',
                  'IMPORT c.py:1 unused json',
                  'IMPORT c.py:12 unused csv',
                  'CODE LINT: 4 findings']
        if rc != 0 or out != expect:
            fail(1, 'no keep file, rc=' + str(rc) + ' out=' + NL.join(out))
        ok(1, 'no keep file')
        open(keep, 'w').write('# kept on purpose' + NL + NL
                              + 'COPY b.TW.py # frozen copy' + NL
                              + 'IMPORT c.py:1 # pair' + NL)
        rc, out = run('--root', R)
        expect = ['IMPORT a.py:2 unused json',
                  'IMPORT c.py:12 unused csv',
                  'CODE LINT: 2 findings (2 kept on purpose)']
        if rc != 0 or out != expect:
            fail(2, 'default keep file, rc=' + str(rc) + ' out=' + NL.join(out))
        ok(2, 'default keep file')
        open(keep, 'w').write('COPY b.TW.py # frozen' + NL
                              + 'IMPORT a.py:2 unused jso # typo' + NL
                              + 'IMPORT c.py:12 unused csv' + NL
                              + '  COPY zz.TW.py # gone   ' + NL)
        rc, out = run('--root', R)
        expect = ['IMPORT a.py:2 unused json',
                  'IMPORT c.py:1 unused json',
                  'IMPORT c.py:12 unused csv',
                  'KEEP-UNUSED 2: IMPORT a.py:2 unused jso',
                  'KEEP-BAD 3: IMPORT c.py:12 unused csv',
                  'KEEP-UNUSED 4: COPY zz.TW.py',
                  'CODE LINT: 6 findings (1 kept on purpose)']
        if rc != 0 or out != expect:
            fail(3, 'stale and bad lines, rc=' + str(rc) + ' out=' + NL.join(out))
        ok(3, 'stale and bad lines')
        open(K, 'w').write('IMPORT a.py:2 unused json # demo' + NL)
        os.remove(keep)
        rc, out = run('--root', R, '--keep', K)
        expect = ['COPY b.TW.py (of b.py)',
                  'IMPORT c.py:1 unused json',
                  'IMPORT c.py:12 unused csv',
                  'CODE LINT: 3 findings (1 kept on purpose)']
        if rc != 0 or out != expect:
            fail(4, '--keep flag, rc=' + str(rc) + ' out=' + NL.join(out))
        ok(4, '--keep flag')
        open(K, 'w', encoding='utf-8-sig').write('IMPORT a.py:2 unused json # demo' + NL)
        rc, out = run('--root', R, '--keep', K)
        if rc != 0 or out != expect:
            fail(5, 'BOM keep file, rc=' + str(rc) + ' out=' + NL.join(out))
        ok(5, 'BOM keep file')
        none_k = os.path.join(Kdir, 'none.txt')
        rc, out = run('--root', R, '--keep', none_k)
        if rc != 1 or not any('CODE LINT FAIL' in line for line in out):
            fail(6, 'missing keep file, rc=' + str(rc) + ' out=' + NL.join(out))
        rc, out = run('--root', R, '--keep')
        if rc != 1 or not any('CODE LINT FAIL' in line for line in out):
            fail(6, 'keep without file, rc=' + str(rc) + ' out=' + NL.join(out))
        rc, out = run('--root', R, '--bogus')
        if rc != 1 or not any('CODE LINT FAIL' in line for line in out):
            fail(6, 'unknown flag, rc=' + str(rc) + ' out=' + NL.join(out))
        rc, out = run('--selftest')
        if rc != 0 or not any('CODE LINT SELFTEST OK' in line for line in out):
            fail(6, 'selftest, rc=' + str(rc) + ' out=' + NL.join(out))
        ok(6, 'CLI shapes')
        open(keep, 'w').write('# only a comment' + NL)
        rc, out = run('--root', R)
        expect = ['COPY b.TW.py (of b.py)',
                  'IMPORT a.py:2 unused json',
                  'IMPORT c.py:1 unused json',
                  'IMPORT c.py:12 unused csv',
                  'CODE LINT: 4 findings (0 kept on purpose)']
        if rc != 0 or out != expect:
            fail(7, 'empty keep file, rc=' + str(rc) + ' out=' + NL.join(out))
        ok(7, 'empty keep file')
        # check 8 (added by Claude 12/11 after planted bugs: spec gap): line numbers count comment and blank
        # lines; one pattern may keep several findings and each one counts as kept.
        open(keep, 'w').write('# head' + NL + NL + 'IMPORT # all imports' + NL + '# mid' + NL
                              + 'COPY zz.TW.py # gone' + NL)
        rc, out = run('--root', R)
        expect = ['COPY b.TW.py (of b.py)',
                  'KEEP-UNUSED 5: COPY zz.TW.py',
                  'CODE LINT: 2 findings (3 kept on purpose)']
        if rc != 0 or out != expect:
            fail(8, 'numbers + multi keep, rc=' + str(rc) + ' out=' + NL.join(out))
        ok(8, 'numbers + multi keep')
        print('CODE LINT KEEP PROOF OK')
        return 0
    finally:
        for d in dirs:
            shutil.rmtree(d, ignore_errors=True)


if __name__ == '__main__':
    sys.exit(main())
