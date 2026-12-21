# test_brief_lint.py - proof for brief_lint.py (lints a local-agent brief BEFORE the GPU is booked).
# Run: python -B test_brief_lint.py [part1]   -> prints BRIEF-LINT OK (or BRIEF-LINT PART1 OK) when every check passes.
# part1 = the plain-text rules (checks 1-6). Full = + edit blocks, heredoc and path rules (checks 7-10).
import os, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
T = os.path.join(HERE, '_t')
LINT = os.path.join(HERE, 'brief_lint.py')
PART = sys.argv[1] if len(sys.argv) > 1 else 'all'
TEST = 'python -B test_x.py'
SP = 'If a spec rule cannot be true, stop after 3 tries and reply SPEC PROBLEM: one line.\n'
GOOD_END = 'Run exactly: ' + TEST + '\n' + SP + 'Reply AS SOON AS it prints X OK: one line.\n'


def fail(msg):
    print('FAIL ' + msg)
    sys.exit(1)


def on(n):
    return PART == 'all' or (PART == 'part1' and n <= 6)


def put(name, text):
    p = os.path.join(T, name)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)
    return p


def lint(brief_text, model='qwen4-64k', testcmd=TEST, workdir=None):
    p = put('brief.txt', brief_text)
    args = [sys.executable, '-B', LINT, p, '--model', model]
    if testcmd:
        args += ['--testcmd', testcmd]
    if workdir:
        args += ['--workdir', workdir]
    r = subprocess.run(args, capture_output=True, text=True, timeout=60)
    return r.returncode, r.stdout + r.stderr


def lines_with(out, start):
    return [l for l in out.splitlines() if l.startswith(start)]


def expect_ok(tag, code, out, warns=0):
    if code != 0 or ('BRIEF LINT OK (%d warnings)' % warns) not in out or lines_with(out, 'ERROR'):
        fail(tag + ': expected OK with %d warnings, got exit %s:\n%s' % (warns, code, out))


def expect_error(tag, code, out, rule):
    errs = lines_with(out, 'ERROR ' + rule)
    if code != 1 or not errs or 'BRIEF LINT FAIL' not in out:
        fail(tag + ': expected ERROR %s + exit 1, got exit %s:\n%s' % (rule, code, out))
    return errs


def words(n):
    return ' '.join(['word'] * n) + '\n'


if os.path.isdir(T):
    shutil.rmtree(T)
os.makedirs(T)

# 1. a clean small brief passes with 0 warnings
if on(1):
    code, out = lint('JOB: do a small thing.\n' + GOOD_END)
    expect_ok('1 clean', code, out)
    print('OK 1 clean brief')

# 2. the two characters { and " next to each other -> ERROR braces (with the line number)
if on(2):
    code, out = lint('JOB: x\nwrite d = {"a": 1}\n' + GOOD_END)
    errs = expect_error('2 braces', code, out, 'braces')
    if 'line 2' not in errs[0]:
        fail('2 braces: no "line 2" in: ' + errs[0])
    code, out = lint('JOB: x\nwrite d = { "a": 1 }\n' + GOOD_END)
    expect_ok('2 braces spaced', code, out)
    print('OK 2 braces')

# 3. non-ASCII -> ERROR nonascii with line + column
if on(3):
    code, out = lint('JOB: x\nuse the \u2014 dash\n' + GOOD_END)
    errs = expect_error('3 nonascii', code, out, 'nonascii')
    if 'line 2' not in errs[0] or 'col 9' not in errs[0]:
        fail('3 nonascii: want line 2 col 9 in: ' + errs[0])
    print('OK 3 non-ASCII')

# 4. size vs the model's context (words): 32k warn > 600, error > 1000; 64k warn > 1200, error > 2000
if on(4):
    code, out = lint(words(700) + GOOD_END, model='qwen4-32k')
    expect_ok('4 700w@32k', code, out, warns=1)
    if not lines_with(out, 'WARN size'):
        fail('4 700w@32k: no WARN size:\n' + out)
    code, out = lint(words(1100) + GOOD_END, model='qwen3.8-27b-32k')
    expect_error('4 1100w@32k', code, out, 'size')
    code, out = lint(words(1100) + GOOD_END, model='qwen4-64k')
    expect_ok('4 1100w@64k', code, out)
    code, out = lint(words(2100) + GOOD_END, model='qwen4-64k')
    expect_error('4 2100w@64k', code, out, 'size')
    print('OK 4 size vs context')

# 5. --testcmd given but not in the brief -> ERROR testcmd; no 'Reply AS SOON AS' -> WARN ending
if on(5):
    code, out = lint('JOB: x\nRun exactly: python -B other.py\n' + SP + 'Reply AS SOON AS done.\n')
    expect_error('5 testcmd', code, out, 'testcmd')
    code, out = lint('JOB: x\nRun exactly: ' + TEST + '\n' + SP + 'Then stop.\n')
    expect_ok('5 ending', code, out, warns=1)
    if not lines_with(out, 'WARN ending'):
        fail('5 ending: no WARN ending:\n' + out)
    print('OK 5 test command + ending')

# 6. tools lean workers do not have (Write tool, Grep, Glob) -> WARN tools; plain 'write' is fine
if on(6):
    code, out = lint('JOB: x\nUse the Write tool, then Grep for it.\n' + GOOD_END)
    expect_ok('6 tools', code, out, warns=1)
    if not lines_with(out, 'WARN tools'):
        fail('6 tools: no WARN tools:\n' + out)
    code, out = lint('JOB: x\nwrite the file in parts, never write with Bash.\n' + GOOD_END)
    expect_ok('6 plain write', code, out)
    print('OK 6 tool names')

# 7. EDIT blocks: OLD text must occur exactly once in its file, simulated IN ORDER (edit 2 may use edit 1's NEW text)
if on(7):
    wd = os.path.join(T, 'wd')
    os.makedirs(wd)
    put(os.path.join('wd', 'a.py'), 'import os\nX = 1\nY = 1\n\ndef f():\n    return X\n')
    good = ('JOB: x\n=== EDIT 1 (a.py) ===\nOLD:\nX = 1\nNEW:\nX = 2\nZ = 3\n\n'
            '=== EDIT 2 (a.py) ===\nOLD:\nZ = 3\nNEW:\nZ = 4\n\n' + GOOD_END)
    code, out = lint(good, workdir=wd)
    expect_ok('7 good edits', code, out)
    missing = good.replace('OLD:\nZ = 3', 'OLD:\nQ = 9')
    code, out = lint(missing, workdir=wd)
    errs = expect_error('7 missing', code, out, 'edit')
    if 'EDIT 2' not in errs[0] or 'not found' not in errs[0]:
        fail('7 missing: want "EDIT 2 ... not found" in: ' + errs[0])
    twice = 'JOB: x\n=== EDIT 1 (a.py) ===\nOLD:\n = 1\nNEW:\n = 5\n\n' + GOOD_END
    code, out = lint(twice, workdir=wd)
    errs = expect_error('7 twice', code, out, 'edit')
    if '2 times' not in errs[0]:
        fail('7 twice: want "2 times" in: ' + errs[0])
    nofile = 'JOB: x\n=== EDIT 1 (b.py) ===\nOLD:\nX = 1\nNEW:\nX = 2\n\n' + GOOD_END
    code, out = lint(nofile, workdir=wd)
    expect_error('7 no file', code, out, 'edit')
    with open(os.path.join(wd, 'a.py'), encoding='utf-8') as f:
        if 'X = 1' not in f.read():
            fail('7: the linter CHANGED the target file')
    print('OK 7 edit blocks')

# 8. PowerShell to be written through a bash heredoc -> ERROR heredoc; through the Edit tool is fine
if on(8):
    code, out = lint('JOB: write run.ps1\nWrite it with cat > run.ps1 <<EOF in parts.\n' + GOOD_END)
    expect_error('8 heredoc', code, out, 'heredoc')
    code, out = lint('JOB: write tool.py\nWrite it with cat > tool.py <<EOF in parts.\n' + GOOD_END)
    expect_ok('8 py heredoc', code, out)
    code, out = lint('JOB: finish run.ps1\nAdd code with the Edit tool at the marker line.\n' + GOOD_END)
    expect_ok('8 ps1 edit', code, out)
    print('OK 8 heredoc rule')

# 9. absolute paths in the brief must exist (paths with ... or <...> are placeholders and skipped)
if on(9):
    real = os.path.join(T, 'brief.txt').replace('\\', '/')
    code, out = lint('JOB: x\nRead ' + real + ' first.\nNever use <KINMERE>/gpu/ here.\n' + GOOD_END)
    expect_ok('9 real path', code, out)
    code, out = lint('JOB: x\nRead <DEV-ROOT>/no_such_dir_xyz/file.py first.\n' + GOOD_END)
    errs = expect_error('9 bad path', code, out, 'path')
    if 'no_such_dir_xyz' not in errs[0]:
        fail('9 bad path: path not named in: ' + errs[0])
    print('OK 9 paths')

# 10. several problems are ALL reported (no stop at the first); counts in the last line
if on(10):
    code, out = lint('JOB: x\nd = {"a"}\nthe \u00e9 char\nRun exactly: python -B nope.py\n' + SP, model='qwen4-32k')
    for rule in ('braces', 'nonascii', 'testcmd'):
        if not lines_with(out, 'ERROR ' + rule):
            fail('10 all reported: missing ERROR %s:\n%s' % (rule, out))
    if code != 1 or 'BRIEF LINT FAIL (3 errors, 1 warnings)' not in out:
        fail('10 counts: want "BRIEF LINT FAIL (3 errors, 1 warnings)" + exit 1, got exit %s:\n%s' % (code, out))
    print('OK 10 all problems reported')

# 11. FALSE POSITIVES seen on real briefs 12/10-11 must stay gone: a brief that only NAMES risky things is clean
if on(11):
    fp = ('JOB: x\nStudio runs at http://127.0.0.1:8888/api (a URL, not a drive path).\n'
          'Use gc.GlobeParams(N=16) for the world.\n'
          'Rule: a brief that contains .ps1 AND cat > is flagged (this line only describes the rule).\n' + GOOD_END)
    code, out = lint(fp)
    expect_ok('11 false positives', code, out)
    print('OK 11 no false positives')

# 12. every brief must carry the SPEC PROBLEM exit line (runbook sec 6 item 8): missing -> ERROR specproblem.
#     Exact upper case 'SPEC PROBLEM' only; the rule is an ERROR (exit 1), not a warning.
if on(12):
    body = 'JOB: x\nRun exactly: ' + TEST + '\nReply AS SOON AS it prints X OK: one line.\n'
    code, out = lint(body)
    expect_error('12 missing', code, out, 'specproblem')
    code, out = lint(body.replace('JOB: x\n', 'JOB: x\nIf stuck reply spec problem: one line.\n'))
    expect_error('12 lower case', code, out, 'specproblem')
    code, out = lint(body.replace('JOB: x\n', 'JOB: x\n' + SP))
    expect_ok('12 present', code, out)
    print('OK 12 SPEC PROBLEM line required')

shutil.rmtree(T)
print('BRIEF-LINT PART1 OK' if PART == 'part1' else 'BRIEF-LINT OK')
