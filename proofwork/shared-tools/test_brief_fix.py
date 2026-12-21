import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
FIX = os.path.join(HERE, 'brief_fix.py')
FAILS = []


def note(case, ok, got, want):
    if ok:
        print('OK: ' + case)
    else:
        print('FAIL: ' + case + ' got ' + str(got) + ' want ' + str(want))
        FAILS.append(case)


def write_bytes(path, data):
    fh = open(path, 'wb')
    fh.write(data)
    fh.close()


def read_bytes(path):
    fh = open(path, 'rb')
    data = fh.read()
    fh.close()
    return data


def mktemp():
    return tempfile.mkdtemp(prefix='bfix_')


def run_tool(script, path, args):
    cmd = [sys.executable, '-B', script, path]
    cmd.extend(list(args))
    proc = subprocess.run(cmd, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, universal_newlines=True, cwd=HERE)
    return proc.returncode, proc.stdout


def run_fix(path, args):
    return run_tool(FIX, path, args)


def has(out, needle):
    return out.replace('\r\n', '\n').count(needle) > 0


def body(path):
    return read_bytes(path).decode('utf-8')


def line_at(path, number):
    return body(path).split('\n')[number - 1]


CODES = [(183, '.'), (8216, "'"), (8217, "'"), (8220, '"'), (8221, '"'),
         (8211, '-'), (8212, '-'), (8722, '-'), (8594, '->'), (8592, '<-'),
         (8804, '<='), (8805, '>='), (215, 'x'), (8230, '...'),
         (160, ' '), (8776, '~')]
MAP = [(chr(code), rep) for code, rep in CODES]
OB = chr(123)


def expected_nonascii(text):
    for ch, rep in MAP:
        text = text.replace(ch, rep)
    return text


def mk(folder, lines, crlf=False, brk=True):
    text = '\n'.join(lines)
    if brk:
        text = text + '\n'
    body_text = text
    if crlf:
        body_text = body_text.replace('\n', '\r\n')
    path = os.path.join(folder, 'brief.txt')
    write_bytes(path, body_text.encode('utf-8'))
    return path


def case_table():
    chars = ''.join([ch for ch, rep in MAP])
    src = 'chars ' + chars + ' done'
    folder = mktemp()
    path = mk(folder, ['start', src, 'end'])
    rc, out = run_fix(path, ['--no-lint'])
    note('16 table chars fixed', line_at(path, 2) == 'chars ' + expected_nonascii(src[6:-5]) + ' done',
         line_at(path, 2), 'chars ' + expected_nonascii(src[6:-5]) + ' done')
    note('16 table chars count', has(out, 'FIX nonascii: 16'), out, 'FIX nonascii: 16')
    note('16 table chars no LEFT', not has(out, 'LEFT'), out, 'no LEFT line')
    note('16 table chars exit 0', rc == 0, rc, 0)


def case_eacute():
    src = 'path caf' + chr(233) + '.txt'
    folder = mktemp()
    path = mk(folder, ['start', src])
    rc, out = run_fix(path, ['--model', 'm1'])
    col = src.index(chr(233)) + 1
    found = None
    for one in out.replace('\r\n', '\n').split('\n'):
        if one.startswith('LEFT nonascii:'):
            found = one
    want = 'LEFT nonascii: line 2 col ' + str(col) + ' U+00E9'
    note('U+00E9 LEFT line', found == want, found, want)
    note('U+00E9 lint exit 1', rc == 1, rc, 1)


def case_braces():
    src = 'd = ' + OB + '"key": 1'
    folder = mktemp()
    path = mk(folder, ['start', src])
    rc, out = run_fix(path, ['--no-lint'])
    want = 'd = ' + OB + ' "key": 1'
    note('braces fixed', line_at(path, 2) == want, line_at(path, 2), want)
    note('braces count', has(out, 'FIX braces: 1'), out, 'FIX braces: 1')


def case_order_quote():
    src = OB + chr(8220) + 'a'
    folder = mktemp()
    path = mk(folder, ['start', src])
    rc, out = run_fix(path, ['--no-lint'])
    want = OB + ' "a'
    note('ORDER quote after nonascii', line_at(path, 2) == want, line_at(path, 2), want)


CLEAN = [
    'SIM proof job T2PROOF. Write ONE new file, test_brief_fix.py, in this folder.',
    'The SPEC is spec-T2.txt in this folder.',
    'Every case prints OK or FAIL; the last line is BRIEF FIX OK.',
    '',
    'HOW TO WORK: write the file in parts: NEVER more than 150 lines.',
    '',
    'The ONLY command you may run is exactly:  python -B test_brief_fix.py',
    'Done = it prints BRIEF FIX OK. Rerunning an unchanged test is not a try.',
    'If a spec rule cannot be true, stop after 3 tries and reply SPEC PROBLEM: one line.',
    'Reply AS SOON AS it prints BRIEF FIX OK: one line.',
]

END1 = 'If a spec rule cannot be true, stop after 3 tries and reply SPEC PROBLEM: one line.'
END2 = 'Reply AS SOON AS the test command passes: one line.'


def case_tools_words():
    src = 'use the Grep tool here'
    folder = mktemp()
    path = mk(folder, ['start', src])
    rc, out = run_fix(path, ['--no-lint'])
    want = 'use grep -n in Bash here'
    note('the Grep tool fixed', line_at(path, 2) == want, line_at(path, 2), want)


def case_tools_words2():
    src = 'GlobeParams Glob Write tool grep -n'
    want = 'GlobeParams ls in Bash cat > in Bash grep -n'
    folder = mktemp()
    path = mk(folder, ['start', src])
    rc, out = run_fix(path, ['--no-lint'])
    note('GlobeParams untouched', want.split(' ')[0] == 'GlobeParams', line_at(path, 2), want)
    note('Glob and Write tool fixed', line_at(path, 2) == want, line_at(path, 2), want)
    note('tools count', has(out, 'FIX tools: 2'), out, 'FIX tools: 2')


def case_endlines_both():
    lines = [line for line in CLEAN if 'SPEC PROBLEM' not in line and 'Reply AS SOON AS' not in line]
    folder = mktemp()
    path = mk(folder, lines)
    rc, out = run_fix(path, ['--no-lint'])
    got = body(path).split('\n')
    want = lines + [END1, END2, '']
    note('END_LINES both in order', got == want, got, want)
    note('END_LINES count', has(out, 'FIX endlines: 2'), out, 'FIX endlines: 2')


def case_endlines_one():
    lines = [line for line in CLEAN if 'Reply AS SOON AS' not in line]
    folder = mktemp()
    path = mk(folder, lines)
    rc, out = run_fix(path, ['--no-lint'])
    got = body(path).split('\n')
    want = lines + [END2, '']
    note('END_LINES only missing one', got == want, got[-2:], want[-2:])
    note('END_LINES one count', has(out, 'FIX endlines: 1'), out, 'FIX endlines: 1')


def case_endlines_none():
    folder = mktemp()
    path = mk(folder, CLEAN)
    rc, out = run_fix(path, ['--no-lint'])
    note('END_LINES nothing when present', not has(out, 'FIX endlines'), out, 'no endlines fix')


def case_testcmd_line():
    lines = [line for line in CLEAN if not line.startswith('The ONLY command')]
    folder = mktemp()
    path = mk(folder, lines)
    rc, out = run_fix(path, ['--no-lint', '--testcmd', 'python -B test_probe.py'])
    want = END1 + '\n' + END2 + '\n' + 'The ONLY command you may run is exactly:  python -B test_probe.py\n'
    got = body(path).split('\n')
    want = lines + ['The ONLY command you may run is exactly:  python -B test_probe.py', '']
    note('testcmd line appended', got == want, got[-2:], want[-2:])
    note('testcmd count', has(out, 'FIX endlines: 1'), out, 'FIX endlines: 1')


def case_testcmd_present():
    folder = mktemp()
    path = mk(folder, CLEAN)
    rc, out = run_fix(path, ['--no-lint', '--testcmd', 'python -B test_brief_fix.py'])
    note('testcmd not duplicated', not has(out, 'FIX endlines'), out, 'no endlines fix')


def no_lone_lf(data):
    return data.count('\n') == data.count('\r\n')


def case_crlf():
    lines = ['start', 'use the Write tool here']
    folder = mktemp()
    path = mk(folder, lines, crlf=True)
    rc, out = run_fix(path, ['--no-lint'])
    data = read_bytes(path).decode('utf-8')
    note('CRLF kept', no_lone_lf(data), data.count('\n'), data.count('\r\n'))
    note('CRLF change applied', 'use cat > in Bash here' in data.replace('\r\n', '\n'), data, 'fixed line')
    note('CRLF ends with break', data.endswith('\r\n'), data[-4:], '\r\n')
    note('CRLF appended line CRLF', END1 + '\r\n' in data, data[-60:], END1)
    got = data.replace('\r\n', '\n').split('\n')
    want = ['start', 'use cat > in Bash here', END1, END2, '']
    note('CRLF lines', got == want, got, want)


def case_lf():
    lines = ['start', 'use the Write tool here']
    folder = mktemp()
    path = mk(folder, lines, crlf=False)
    rc, out = run_fix(path, ['--no-lint'])
    data = read_bytes(path).decode('utf-8')
    note('LF kept', '\r' not in data, data.count('\r'), 0)
    got = data.split('\n')
    want = ['start', 'use cat > in Bash here', END1, END2, '']
    note('LF lines', got == want, got, want)


def case_no_final_break():
    text = 'start\nuse the Write tool here'
    folder = mktemp()
    path = os.path.join(folder, 'brief.txt')
    write_bytes(path, text.encode('utf-8'))
    rc, out = run_fix(path, ['--no-lint'])
    data = read_bytes(path).decode('utf-8')
    want = 'start\nuse cat > in Bash here\n' + END1 + '\n' + END2 + '\n'
    note('no final break gets break', data == want, data, want)


def case_protected():
    cmd = 'The ONLY command you may run is exactly:  python -B test.py Grep params'
    lines = ['start',
             '=== EDIT 1 (src/a.py) ===',
             OB + '"old": 1}',
             'use the Grep tool here',
             '=== END ===',
             'note Write tool outside',
             cmd,
             END1,
             END2]
    folder = mktemp()
    path = mk(folder, lines)
    rc, out = run_fix(path, ['--no-lint'])
    got = body(path).split('\n')
    note('EDIT block unchanged', got[2] == OB + '"old": 1}' and got[3] == 'use the Grep tool here',
         [got[2], got[3]], [OB + '"old": 1}', 'use the Grep tool here'])
    note('CMD line unchanged', got[6] == cmd, got[6], cmd)
    note('SKIP edit blocks 1', has(out, 'SKIP edit blocks: 1'), out, 'SKIP edit blocks: 1')
    note('SKIP is first line', out.replace('\r\n', '\n').split('\n')[0] == 'SKIP edit blocks: 1',
         out.replace('\r\n', '\n').split('\n')[0], 'SKIP edit blocks: 1')
    note('outside line fixed', got[5] == 'note cat > in Bash outside', got[5], 'note cat > in Bash outside')
    note('protected no tools double', 'SKIP edit blocks: 1' in out and has(out, 'FIX tools: 1'), out, 'FIX tools: 1')


def case_second_run():
    lines = [CLEAN[0], 'use the ' + chr(8220) + 'Write tool' + chr(8221) + ' here', CLEAN[-2], CLEAN[-1]]
    folder = mktemp()
    path = mk(folder, lines)
    rc1, out1 = run_fix(path, ['--no-lint'])
    first = read_bytes(path)
    rc2, out2 = run_fix(path, ['--no-lint'])
    second = read_bytes(path)
    note('second run NO FIXES', 'NO FIXES' in out2.replace('\r\n', '\n'), out2, 'NO FIXES')
    note('second run bytes same', second == first, len(second), len(first))
    note('first run fixed', 'FIXED' in out1.replace('\r\n', '\n'), out1, 'FIXED')


def case_dry_run():
    lines = ['start', 'use the Write tool here', END1, END2]
    folder = mktemp()
    path = mk(folder, lines)
    before = read_bytes(path)
    rc, out = run_fix(path, ['--no-lint', '--dry-run'])
    note('dry-run bytes same', read_bytes(path) == before, read_bytes(path), before)
    note('dry-run prints FIX', has(out, 'FIX tools: 1'), out, 'FIX tools: 1')
    note('dry-run prints FIXED', has(out, 'FIXED 1 changes'), out, 'FIXED 1 changes')


def case_lint_ok():
    folder = mktemp()
    path = mk(folder, CLEAN)
    rc, out = run_fix(path, [])
    note('lint exit 0', rc == 0, rc, 0)
    note('BRIEF LINT OK', has(out, 'BRIEF LINT OK'), out, 'BRIEF LINT OK')


def case_exit_code():
    src = 'path caf' + chr(233) + '.txt'
    folder = mktemp()
    one = mk(folder, ['start', src])
    lintrc, lintout = run_tool(os.path.join(HERE, 'brief_lint.py'), one, [])
    two = mk(folder, ['start', src])
    rc, out = run_fix(two, [])
    note('exit code follows lint', rc == lintrc, rc, lintrc)
    note('lint output shown', lintout.strip() != '' and has(out, lintout.strip().split('\n')[0]), out, lintout)
    three = mk(folder, CLEAN)
    rc3, out3 = run_fix(three, [])
    note('clean exit 0', rc3 == 0, rc3, 0)


def main():
    case_table()
    case_eacute()
    case_braces()
    case_order_quote()
    case_tools_words()
    case_tools_words2()
    case_endlines_both()
    case_endlines_one()
    case_endlines_none()
    case_testcmd_line()
    case_testcmd_present()
    case_crlf()
    case_lf()
    case_no_final_break()
    case_protected()
    case_second_run()
    case_dry_run()
    case_lint_ok()
    case_exit_code()
    print('cases run: ' + str(19))
    if FAILS:
        print('failed: ' + str(len(FAILS)))
        sys.exit(1)
    print('BRIEF FIX OK')


if __name__ == '__main__':
    main()
