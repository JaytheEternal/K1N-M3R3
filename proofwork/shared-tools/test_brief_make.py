import os
import shutil
import subprocess
import sys
import tempfile

BASE = os.path.dirname(os.path.abspath(__file__))
BRIEF_MAKE = os.path.join(BASE, 'brief_make.py')
PREFIX = 'SIM'
FAILS = []
TEMPDIRS = []

CODE_HEADER = [
    '<PREFIX> code job <NAME>. Edit ONLY these files in this folder: <FILES>. Do not edit any other file.',
    'They work today. Make exactly the CHANGES below; change nothing else. Read the parts you change first. The SPEC wins over anything else.',
]
PROOF_HEADER = [
    '<PREFIX> proof job <NAME>. Write ONE new file, <FILE>, in this folder. Do not edit any other file.',
    'If the code disagrees with the SPEC, the SPEC wins: keep the check, report the mismatch. Never weaken a check.',
    'Do not open ANY code file: everything you need is in this brief. Plan and write ONE part at a time, starting with part 1 right away.',
]
CODE_FOOTER = [
    'HOW TO WORK: change the files with the Edit tool, one small edit per change. Never write { and " next to each other.',
]
PROOF_FOOTER = [
    "HOW TO WORK: write the file in parts: NEVER more than 150 lines in one command. First part cat > <FILE> <<'EOF' , next parts cat >> <FILE> <<'EOF' . Never write { and \" together. No backslashes in the file.",
]
TAIL = [
    'The ONLY command you may run is exactly:  <CMD>',
    'Done = it prints <OK>. Rerunning an unchanged test is not a try.',
    'If a spec rule cannot be true, stop after 3 tries and reply SPEC PROBLEM: one line.',
    'Reply AS SOON AS it prints <OK>: one line.',
]


def fill(line, name, files, cmd, ok):
    first = files[0] if files else ''
    return (line.replace('<PREFIX>', PREFIX)
        .replace('<NAME>', name)
        .replace('<FILES>', ', '.join(files))
        .replace('<FILE>', first)
        .replace('<CMD>', cmd)
        .replace('<OK>', ok))


def strip_trailing_blank(lines):
    out = list(lines)
    while out and out[-1].strip() == '':
        out.pop()
    return out


def expected_brief(kind, name, files, cmd, ok, task, interface=None, freeze=None):
    header = CODE_HEADER if kind == 'code' else PROOF_HEADER
    footer = CODE_FOOTER if kind == 'code' else PROOF_FOOTER
    lines = list(header)
    lines.append('')
    lines.extend(strip_trailing_blank(task.split('\n')))
    lines.append('')
    if interface:
        lines.append('INTERFACE TABLE:')
        with open(interface, 'r', encoding='utf-8') as f:
            lines.extend(strip_trailing_blank(f.read().split('\n')))
        lines.append('')
    if freeze:
        joined = ', '.join(p.replace(chr(92), '/') for p in freeze)
        lines.append('These test files are FROZEN (do not edit them): ' + joined)
    lines.extend(footer)
    lines.extend(TAIL)
    return [fill(line, name, files, cmd, ok) for line in lines]


def read_brief(path):
    with open(path, 'r', encoding='utf-8') as f:
        text = f.read()
    lines = text.split('\n')
    if lines and lines[-1] == '':
        lines.pop()
    return lines


def write_file(path, text):
    with open(path, 'w', encoding='utf-8') as f:
        f.write(text)


def mkdtemp():
    d = tempfile.mkdtemp()
    TEMPDIRS.append(d)
    return d


def run_make(args):
    return subprocess.run([sys.executable, '-B', BRIEF_MAKE] + args, cwd=BASE,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, encoding='utf-8', errors='replace')


def out_text(p):
    return (p.stdout or '') + (p.stderr or '')


def check_lines(case, got, want):
    if got == want:
        print('OK: ' + case)
        return True
    print('FAIL: ' + case)
    print('  got  ' + repr(got))
    print('  want ' + repr(want))
    FAILS.append(case)
    return False


def check_eq(case, got, want):
    if got == want:
        print('OK: ' + case)
        return True
    print('FAIL: ' + case + ' got ' + repr(got) + ' want ' + repr(want))
    FAILS.append(case)
    return False


CMD1 = 'python -B run_tests.py'
OK1 = 'ALL TESTS PASS'
TASK2 = 'Line one of the task.\nLine two of the task.\n'

td = mkdtemp()
task1 = os.path.join(td, 'task1.txt')
write_file(task1, TASK2)
out1 = os.path.join(td, 'brief1.txt')
p = run_make(['--job', 'CODE-JOB', '--kind', 'code',
    '--files', 'alpha.py', 'beta.py',
    '--test-cmd', CMD1, '--ok', OK1,
    '--task', task1, '--out', out1])
want = expected_brief('code', 'CODE-JOB', ['alpha.py', 'beta.py'], CMD1, OK1, TASK2)
got = read_brief(out1) if os.path.exists(out1) else None
check_lines('code-brief-lines', got, want)

td = mkdtemp()
task2 = os.path.join(td, 'task2.txt')
write_file(task2, TASK2)
out2 = os.path.join(td, 'brief2.txt')
p = run_make(['--job', 'PROOF-JOB', '--kind', 'proof',
    '--files', 'test_x.py',
    '--test-cmd', CMD1, '--ok', OK1,
    '--task', task2, '--out', out2])
want = expected_brief('proof', 'PROOF-JOB', ['test_x.py'], CMD1, OK1, TASK2)
got = read_brief(out2) if os.path.exists(out2) else None
check_lines('proof-brief-lines', got, want)

td = mkdtemp()
task3 = os.path.join(td, 'task3.txt')
write_file(task3, TASK2)
out3 = os.path.join(td, 'brief3.txt')
p = run_make(['--job', 'ORDER-JOB', '--kind', 'code',
    '--files', 'zeta.py', 'alpha.py', 'middle.py',
    '--test-cmd', CMD1, '--ok', OK1,
    '--task', task3, '--out', out3])
want = expected_brief('code', 'ORDER-JOB', ['zeta.py', 'alpha.py', 'middle.py'],
    CMD1, OK1, TASK2)
got = read_brief(out3) if os.path.exists(out3) else None
check_lines('files-order', got, want)


td = mkdtemp()
f1 = os.path.join(td, 'frozen one.py')
f2 = os.path.join(td, 'frozen two.py')
write_file(f1, 'x = 1\n')
write_file(f2, 'y = 2\n')
task4 = os.path.join(td, 'task4.txt')
write_file(task4, TASK2)
out4 = os.path.join(td, 'brief4.txt')
p = run_make(['--job', 'FRZ-JOB', '--kind', 'code',
    '--files', 'alpha.py',
    '--test-cmd', CMD1, '--ok', OK1,
    '--task', task4, '--out', out4,
    '--freeze', f1, f2])
want = expected_brief('code', 'FRZ-JOB', ['alpha.py'], CMD1, OK1, TASK2, freeze=[f1, f2])
got = read_brief(out4) if os.path.exists(out4) else None
check_lines('freeze-slashes', got, want)

td = mkdtemp()
task5 = os.path.join(td, 'task5.txt')
write_file(task5, TASK2)
out5 = os.path.join(td, 'brief5.txt')
p = run_make(['--job', 'BADFRZ-JOB', '--kind', 'code',
    '--files', 'alpha.py',
    '--test-cmd', CMD1, '--ok', OK1,
    '--task', task5, '--out', out5,
    '--freeze', os.path.join(td, 'nope.py')])
check_eq('freeze-missing-exit2', p.returncode, 2)
check_eq('freeze-missing-no-out', os.path.exists(out5), False)
check_eq('freeze-missing-error', 'ERROR' in out_text(p), True)

td = mkdtemp()
iface = os.path.join(td, 'iface.txt')
write_file(iface, 'A | B\nrow2 | row3\n\n')
task6 = os.path.join(td, 'task6.txt')
write_file(task6, TASK2)
out6 = os.path.join(td, 'brief6.txt')
p = run_make(['--job', 'IFACE-JOB', '--kind', 'code',
    '--files', 'alpha.py',
    '--test-cmd', CMD1, '--ok', OK1,
    '--task', task6, '--out', out6,
    '--interface', iface])
want = expected_brief('code', 'IFACE-JOB', ['alpha.py'], CMD1, OK1, TASK2, interface=iface)
got = read_brief(out6) if os.path.exists(out6) else None
check_lines('interface-lines', got, want)


td = mkdtemp()
task7 = os.path.join(td, 'task7.txt')
write_file(task7, TASK2)
out7 = os.path.join(td, 'brief7.txt')
p = run_make(['--job', 'TWO-JOB', '--kind', 'proof',
    '--files', 'a.py', 'b.py',
    '--test-cmd', CMD1, '--ok', OK1,
    '--task', task7, '--out', out7])
check_eq('proof-two-files-exit2', p.returncode, 2)
check_eq('proof-two-files-no-out', os.path.exists(out7), False)
check_eq('proof-two-files-error', 'ERROR' in out_text(p), True)

td = mkdtemp()
task8 = os.path.join(td, 'task8.txt')
write_file(task8, TASK2)
out8 = os.path.join(td, 'brief8.txt')
p = run_make(['--job', 'PS1-JOB', '--kind', 'proof',
    '--files', 'x.ps1',
    '--test-cmd', CMD1, '--ok', OK1,
    '--task', task8, '--out', out8])
check_eq('proof-ps1-exit2', p.returncode, 2)
check_eq('proof-ps1-no-out', os.path.exists(out8), False)
check_eq('proof-ps1-error', 'ERROR' in out_text(p), True)

td = mkdtemp()
task9 = os.path.join(td, 'task9.txt')
write_file(task9, '   \n\n  \n')
out9 = os.path.join(td, 'brief9.txt')
p = run_make(['--job', 'EMPTY-JOB', '--kind', 'code',
    '--files', 'alpha.py',
    '--test-cmd', CMD1, '--ok', OK1,
    '--task', task9, '--out', out9])
check_eq('empty-task-exit2', p.returncode, 2)
check_eq('empty-task-no-out', os.path.exists(out9), False)
check_eq('empty-task-error', 'ERROR' in out_text(p), True)


td = mkdtemp()
task10 = os.path.join(td, 'task10.txt')
write_file(task10, 'Fix the {"key": value}.\nHe said “hello”.\n')
out10 = os.path.join(td, 'brief10.txt')
p = run_make(['--job', 'CURLY-JOB', '--kind', 'code',
    '--files', 'alpha.py',
    '--test-cmd', CMD1, '--ok', OK1,
    '--task', task10, '--out', out10])
check_eq('curly-exit0', p.returncode, 0)
check_eq('curly-lint-ok', 'BRIEF LINT OK' in out_text(p), True)
check_eq('curly-out-written', os.path.exists(out10), True)

td = mkdtemp()
task11 = os.path.join(td, 'task11.txt')
write_file(task11, 'Cafeé line.\n')
out11 = os.path.join(td, 'brief11.txt')
p = run_make(['--job', 'E9-JOB', '--kind', 'code',
    '--files', 'alpha.py',
    '--test-cmd', CMD1, '--ok', OK1,
    '--task', task11, '--out', out11])
check_eq('u00e9-exit1', p.returncode, 1)

td = mkdtemp()
task12 = os.path.join(td, 'task12.txt')
write_file(task12, TASK2)
out12 = os.path.join(td, 'brief12.txt')
CMD12 = 'Grep -r . tests'
p = run_make(['--job', 'GREP-JOB', '--kind', 'code',
    '--files', 'alpha.py',
    '--test-cmd', CMD12, '--ok', OK1,
    '--task', task12, '--out', out12])
got = read_brief(out12) if os.path.exists(out12) else None
want_cmd = fill(TAIL[0], 'GREP-JOB', ['alpha.py'], CMD12, OK1)
cmd_ok = got is not None and want_cmd in got
check_eq('grep-cmd-kept', cmd_ok, True)
check_eq('grep-exit0', p.returncode, 0)

td = mkdtemp()
copied_make = os.path.join(td, 'brief_make.py')
shutil.copy(BRIEF_MAKE, copied_make)
shutil.copy(os.path.join(BASE, 'brief_fix.py'), os.path.join(td, 'brief_fix.py'))
shutil.copy('<CODER-BENCH>/tools/brief_lint.py',
    os.path.join(td, 'brief_lint.py'))
with open(copied_make, 'r', encoding='utf-8') as f:
    text = f.read()
check_eq('prefix-copy-one-line', text.count("PREFIX = 'SIM'"), 1)
write_file(copied_make, text.replace("PREFIX = 'SIM'", "PREFIX = 'BOT'"))
taskp = os.path.join(td, 'taskp.txt')
write_file(taskp, TASK2)
outc = os.path.join(td, 'briefc.txt')
outp = os.path.join(td, 'briefp.txt')
pcode = subprocess.run([sys.executable, '-B', copied_make,
    '--job', 'PREFIX-JOB', '--kind', 'code',
    '--files', 'alpha.py',
    '--test-cmd', CMD1, '--ok', OK1,
    '--task', taskp, '--out', outc],
    cwd=td, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    text=True, encoding='utf-8', errors='replace')
pproof = subprocess.run([sys.executable, '-B', copied_make,
    '--job', 'PREFIX-JOB', '--kind', 'proof',
    '--files', 'test_x.py',
    '--test-cmd', CMD1, '--ok', OK1,
    '--task', taskp, '--out', outp],
    cwd=td, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    text=True, encoding='utf-8', errors='replace')
linesc = read_brief(outc) if os.path.exists(outc) else []
linesp = read_brief(outp) if os.path.exists(outp) else []
check_eq('prefix-code-first-line',
    bool(linesc) and linesc[0].startswith('BOT code job '), True)
check_eq('prefix-proof-first-line',
    bool(linesp) and linesp[0].startswith('BOT proof job '), True)
check_eq('prefix-no-sim-lines',
    all(not ln.startswith('SIM ') for ln in linesc + linesp), True)

for d in TEMPDIRS:
    shutil.rmtree(d, ignore_errors=True)

if FAILS:
    print('BRIEF MAKE FAILED: ' + ', '.join(FAILS))
    sys.exit(1)
print('BRIEF MAKE OK')
sys.exit(0)
