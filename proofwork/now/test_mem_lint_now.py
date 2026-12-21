import os
import shutil
import subprocess
import sys
import tempfile

NL = chr(10)
HERE = os.path.dirname(os.path.abspath(__file__))
MEM_LINT = os.path.join(HERE, 'mem_lint.py')
FOLDERS = []
R = tempfile.mkdtemp()
FOLDERS.append(R)

def cleanup():
    for folder in FOLDERS:
        shutil.rmtree(folder, ignore_errors=True)

def die(msg):
    cleanup()
    print('FAIL: ' + msg)
    sys.exit(1)

def git(*args):
    return subprocess.run(['git', '-C', R] + list(args), capture_output=True, text=True)

git('init', '-q')
git('config', 'user.name', 't')
git('config', 'user.email', 't@t')
git('config', 'core.autocrlf', 'false')

def commit():
    git('add', '-A')
    git('commit', '-q', '-m', 'm')
    return git('rev-parse', '--short=7', 'HEAD').stdout.strip()

def put(rel, text):
    path = os.path.join(R, rel)
    folder = os.path.dirname(path)
    if not os.path.isdir(folder):
        os.makedirs(folder)
    with open(path, 'w') as f:
        f.write(text)

def summary(s1, s2):
    put('COMPACT-SUMMARY.md', '# t' + NL + '## 1. NOW' + NL + s1 + NL + '## 2. RULES' + NL + s2 + NL)

def run_lint(root, now, extra):
    cmd = [sys.executable, '-B', MEM_LINT, '--root', root]
    if now:
        cmd = cmd + ['--now-check']
    return subprocess.run(cmd + list(extra), capture_output=True, text=True)

def nowlines(root, extra, n):
    p = run_lint(root, True, extra)
    if p.returncode != 0:
        die('check%d now-check exit code %d out=%s err=%s' % (n, p.returncode, p.stdout, p.stderr))
    return [ln for ln in p.stdout.splitlines() if ln.startswith('NOW ')]

def check(n, name, got, want):
    if got == want:
        print('OK: check%d %s' % (n, name))
        return
    die('check%d %s got=%r want=%r' % (n, name, got, want))

# check 1
summary('- nothing yet', '- rule')
put('gpu/a.py', 'x = 1' + NL)
put('NK-NOTES.md', 'log' + NL)
C1 = commit()
check(1, 'names no commit', nowlines(R, [], 1),
      ['NOW COMPACT-SUMMARY.md names no commit of HEAD history'])
p = run_lint(R, False, [])
check(1, 'flag off has no NOW line',
      [ln for ln in p.stdout.splitlines() if ln.startswith('NOW ')], [])

# check 2
summary('- pushed ' + C1, '- rule')
check(2, 'fresh summary', nowlines(R, [], 2), [])
p = run_lint(R, True, [])
lines2 = p.stdout.splitlines()
check(2, 'last line zero findings',
      lines2[-1] if lines2 else '', 'MEMORY LINT: 0 findings')

# check 3
put('gpu/a.py', 'x = 2' + NL)
put('gpu/b.py', 'y = 1' + NL)
C2 = commit()
check(3, 'stale two files', nowlines(R, [], 3),
      ['NOW COMPACT-SUMMARY.md stale: 2 files changed since ' + C1 +
       ' outside memory, first gpu/a.py'])

# check 4
summary('- pushed ' + C2, '- rule')
put('NK-NOTES.md', 'log 2' + NL)
put('archive/old.md', 'x' + NL)
C3 = commit()
check(4, 'memory only commit', nowlines(R, [], 4), [])

# check 5
put('docs/x.md', 'x' + NL)
C4 = commit()
check(5, 'md inside folder is not memory', nowlines(R, [], 5),
      ['NOW COMPACT-SUMMARY.md stale: 1 files changed since ' + C2 +
       ' outside memory, first docs/x.md'])

# check 6
summary('- old ' + C1 + ' new ' + C4, '- rule')
check(6, 'newest wins old first', nowlines(R, [], 6), [])
summary('- new ' + C4 + ' old ' + C1, '- rule')
check(6, 'newest wins new first', nowlines(R, [], 6), [])

# check 7
summary('- none', '- ' + C4)
check(7, 'only section 2 names it', nowlines(R, [], 7),
      ['NOW COMPACT-SUMMARY.md names no commit of HEAD history'])

# check 8
summary('- abcdef1', '- rule')
check(8, 'unknown hash names no commit', nowlines(R, [], 8),
      ['NOW COMPACT-SUMMARY.md names no commit of HEAD history'])
summary('- x' + C4, '- rule')
check(8, 'letter before hash names no commit', nowlines(R, [], 8),
      ['NOW COMPACT-SUMMARY.md names no commit of HEAD history'])

# check 9
put('COMPACT-SUMMARY.md', '# t' + NL + '## 2. RULES' + NL)
check(9, 'no section 1', nowlines(R, [], 9),
      ['NOW COMPACT-SUMMARY.md has no section 1'])
os.remove(os.path.join(R, 'COMPACT-SUMMARY.md'))
check(9, 'file missing', nowlines(R, [], 9), ['NOW COMPACT-SUMMARY.md missing'])
check(9, 'live list first name',
      nowlines(R, ['--live', 'X.md,COMPACT-SUMMARY.md'], 9), ['NOW X.md missing'])

# check 10
N = tempfile.mkdtemp()
FOLDERS.append(N)
with open(os.path.join(N, 'COMPACT-SUMMARY.md'), 'w') as f:
    f.write('# t' + NL + '## 1. NOW' + NL + '- pushed ' + C4 + NL + '## 2. RULES' + NL + '- rule' + NL)
check(10, 'no git HEAD in root', nowlines(N, [], 10),
      ['NOW COMPACT-SUMMARY.md no git HEAD in root'])

# check 11
gp = os.path.join(R, 'gpu')
with open(os.path.join(gp, 'COMPACT-SUMMARY.md'), 'w') as f:
    f.write('# t' + NL + '## 1. NOW' + NL + '- pushed ' + C3 + NL + '## 2. RULES' + NL + '- rule' + NL)
check(11, 'subfolder root relative diff', nowlines(gp, [], 11), [])

cleanup()
print('MEM LINT NOW PROOF OK')
