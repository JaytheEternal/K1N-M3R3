# test_test_check.py - proof of spec-T3.txt (T3 PROOF). Runs test_check.py as a
# program only (no import). Every case prints OK: <case> or FAIL: <case> got/want.
import hashlib
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TC = os.path.join(HERE, 'test_check.py')
RESULTS = []

def ok(name):
    RESULTS.append(1)
    print('OK: ' + name)

def bad(name, got, want):
    RESULTS.append(0)
    print('FAIL: ' + name + ' got=' + repr(got) + ' want=' + repr(want))

def write(path, text):
    with open(path, 'w', encoding='ascii', newline='\n') as f:
        f.write(text)

def read(path):
    with open(path, 'r', encoding='ascii') as f:
        return f.read()

def run_tc(folder, extra):
    testpath = os.path.join(folder, 'test_file.py')
    specpath = os.path.join(folder, 'spec.txt')
    cmd = [sys.executable, '-B', TC, '--test', testpath, '--spec', specpath]
    cmd += list(extra)
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=180, cwd=folder)
    return p.returncode, p.stdout, p.stderr

def run_bare(args):
    cmd = [sys.executable, '-B', TC] + list(args)
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=60, cwd=HERE)
    return p.returncode, p.stdout, p.stderr

def case(name, fn):
    try:
        fn()
    except Exception as e:
        bad(name, 'exception ' + repr(e), 'no exception')

def write_fixture(spec_text, test_text, mod_text=None):
    folder = tempfile.mkdtemp(prefix='t3fix_')
    write(os.path.join(folder, 'spec.txt'), spec_text)
    write(os.path.join(folder, 'test_file.py'), test_text)
    if mod_text is not None:
        write(os.path.join(folder, 'mod.py'), mod_text)
    return folder

def flag_line(out, tag):
    for line in out.splitlines():
        if line.startswith(tag):
            return line
    return ''

def read_line(out, tag):
    for line in out.splitlines():
        if line.startswith(tag):
            return line
    return ''

SPEC = '''SPEC PROOF v1 - proof fixture.

## INTERFACE TABLE
| part | name | signature | returns | notes |
|------|------|-----------|---------|-------|
| P1 | mod.real_name | real_name() | str | returns value |
| P2 | mod.other | other() | int | returns other |

## PARTS
P1. returns the value, in order.
P2. returns other (exists).
'''

MOD = '''def real_name():
    return 'good1'


def other():
    return 7
'''


GOOD_TEST = '''import mod
import sys

def test_p1_value():
    out = mod.real_name()
    assert out == 'good1'

def test_p2_other():
    out = mod.other()
    assert out == 7

def run_all():
    fails = 0
    for fn in (test_p1_value, test_p2_other):
        try:
            fn()
        except Exception as e:
            fails += 1
            print('FAIL: ' + fn.__name__ + ' ' + str(e))
    if fails:
        sys.exit(1)
    print('GOOD OK')

if __name__ == '__main__':
    run_all()
'''

A_NOEXIT_TEST = '''import mod

def test_p1_value():
    assert mod.real_name() == 'good1'

def run_all():
    test_p1_value()
    print('NOEXIT OK')

if __name__ == '__main__':
    run_all()
'''

A_DYNAMIC_TEST = '''import mod
import sys

def test_p1_value():
    assert mod.real_name() == 'good1'

CODE = 0

def run_all():
    try:
        test_p1_value()
    except Exception:
        print('FAIL: test_p1_value caught')
    sys.exit(CODE)

if __name__ == '__main__':
    run_all()
'''

A_HELPER_TEST = '''import mod
import sys

def check(cond, msg):
    if not cond:
        print('FAIL: ' + msg)

def test_p1():
    check(mod.real_name() == 'good1', 'p1 value')

CODE = 0

def run_all():
    try:
        test_p1()
    except Exception:
        pass
    sys.exit(CODE)

if __name__ == '__main__':
    run_all()
'''


def case_good():
    folder = write_fixture(SPEC, GOOD_TEST, MOD)
    rc, so, se = run_tc(folder, [])
    out = so + se
    if rc != 0:
        bad('good', 'exit ' + str(rc) + ' ' + repr(out[:200]), 'exit 0 + TEST CHECK OK')
        return
    if 'TEST CHECK OK' not in out:
        bad('good', 'no TEST CHECK OK in ' + repr(out[:200]), 'TEST CHECK OK')
        return
    crline = read_line(out, 'CLAUDE READ')
    if 'CLAUDE READ:' not in crline:
        bad('good', 'no CLAUDE READ in ' + repr(out[:200]), 'CLAUDE READ line')
        return
    if ('6' not in crline) or ('10' not in crline):
        bad('good', 'CLAUDE READ line ' + repr(crline), 'lines 6 and 10')
        return
    ok('good')


def case_a_noexit():
    folder = write_fixture(SPEC, A_NOEXIT_TEST, MOD)
    rc, so, se = run_tc(folder, [])
    out = so + se
    if rc != 1:
        bad('a_noexit', 'exit ' + str(rc) + ' ' + repr(out[:200]), 'exit 1')
        return
    fl = flag_line(out, 'FLAG failexit')
    if not fl:
        bad('a_noexit', 'no FLAG failexit in ' + repr(out[:200]), 'FLAG failexit')
        return
    if 'no non-zero exit in the file' not in fl:
        bad('a_noexit', 'flag line ' + repr(fl), 'detail: no non-zero exit in the file')
        return
    ok('a_noexit')


def case_a_dynamic():
    folder = write_fixture(SPEC, A_DYNAMIC_TEST, MOD)
    rc, so, se = run_tc(folder, [])
    out = so + se
    if rc != 1:
        bad('a_dynamic', 'exit ' + str(rc) + ' ' + repr(out[:200]), 'exit 1')
        return
    fl = flag_line(out, 'FLAG failexit')
    if not fl:
        bad('a_dynamic', 'no FLAG failexit in ' + repr(out[:200]), 'FLAG failexit')
        return
    if 'a forced failure still exits 0' not in fl:
        bad('a_dynamic', 'flag line ' + repr(fl), 'detail: a forced failure still exits 0')
        return
    ok('a_dynamic')


def case_a_helper():
    folder = write_fixture(SPEC, A_HELPER_TEST, MOD)
    rc, so, se = run_tc(folder, [])
    out = so + se
    if rc != 1:
        bad('a_helper', 'exit ' + str(rc) + ' ' + repr(out[:200]), 'exit 1')
        return
    if not flag_line(out, 'FLAG failexit'):
        bad('a_helper', 'no FLAG failexit in ' + repr(out[:200]), 'FLAG failexit')
        return
    ok('a_helper')

SPEC_MIN = 'SPEC PROOF v1 - minimal proof fixture.\n\n## PARTS\nP1. does one thing.\n'

RUN_BODY = ('fails = 0\n'
            'for fn in (test_p1,):\n'
            '    try:\n'
            '        fn()\n'
            '    except AssertionError:\n'
            '        fails += 1\n'
            "        print('FAIL: ' + fn.__name__)\n"
            'sys.exit(1 if fails else 0)\n')

def case_b_flag():
    test_text = ('import sys\n\ndef p1_cases():\n    assert 1 == 1\n    return \'v\'\n\n'
                 'def test_p1():\n    assert p1_cases() == \'v\'\n\n'
                 'def test_p2():\n    pass\n\n' + RUN_BODY)
    folder = write_fixture(SPEC_MIN, test_text)
    rc, out, err = run_tc(folder, [])
    flag = flag_line(out, 'FLAG asserts')
    if flag and 'test_p2' in flag and 'test_p1' not in flag:
        ok('b_flag')
    else:
        bad('b_flag', out, 'FLAG asserts naming test_p2 only')

def case_b_pass():
    test_text = ('import sys\n\ndef p1_val():\n    return 2\n\ndef p1_cases():\n    assert p1_val() == 2\n\n'
                 'def test_p1():\n    p1_cases()\n\n' + RUN_BODY)
    folder = write_fixture(SPEC_MIN, test_text)
    rc, out, err = run_tc(folder, [])
    if 'FLAG asserts' not in out:
        ok('b_pass')
    else:
        bad('b_pass', flag_line(out, 'FLAG asserts'), 'no FLAG asserts')

def case_c_placeholder():
    test_text = ("import sys\n\ndef f():\n    return 'value'\n\ndef test_p1():\n"
                 "    assert f() == 'K/D/A'\n\n" + RUN_BODY)
    folder = write_fixture(SPEC_MIN, test_text)
    rc, out, err = run_tc(folder, [])
    flag = flag_line(out, 'FLAG placeholders')
    if flag and '7' in flag:
        ok('c_placeholder')
    else:
        bad('c_placeholder', out, 'FLAG placeholders naming line 7')

def case_d_oldpass():
    test_text = ("import sys\n\ndef test_p1():\n    import mod\n"
                 "    assert mod.real_name() == 'expected'\n\n" + RUN_BODY)
    folder = write_fixture(SPEC_MIN, test_text)
    old = os.path.join(folder, 'old')
    os.makedirs(old)
    write(os.path.join(old, 'mod.py'), "def real_name():\n    return 'expected'\n")
    rc, out, err = run_tc(folder, ['--old-dir', old])
    flag = flag_line(out, 'FLAG failbefore')
    if flag and 'test_p1' in flag:
        ok('d_oldpass')
    else:
        bad('d_oldpass', out, 'FLAG failbefore naming test_p1')

def case_e_missing():
    spec = ('SPEC PROOF v1 - minimal proof fixture.\n\n## PARTS\nP1. does one thing.\n'
            'P3. does another thing.\n')
    test_text = 'import sys\n\ndef test_p1():\n    assert 1 == 1\n\n' + RUN_BODY
    folder = write_fixture(spec, test_text)
    rc, out, err = run_tc(folder, [])
    flag = flag_line(out, 'FLAG coverage')
    if flag and 'P3' in flag:
        ok('e_missing')
    else:
        bad('e_missing', flag, 'FLAG coverage naming P3')

def case_f_invented():
    test_text = ('import sys\n\ndef test_p1():\n    import mod\n    obj = mod.make_obj()\n'
                 '    obj.json()\n    assert mod.invented_name() == 1\n'
                 "    assert mod.real_name() == 'x'\n\n" + RUN_BODY)
    mod_text = ("def real_name():\n    return 'x'\n\ndef make_obj():\n    return {}\n")
    folder = write_fixture(SPEC, test_text, mod_text=mod_text)
    rc, out, err = run_tc(folder, [])
    flag = flag_line(out, 'FLAG names')
    if flag and 'invented_name' in flag:
        ok('f_invented')
    else:
        bad('f_invented', flag, 'FLAG names naming invented_name')

def case_f_payload():
    test_text = ("import sys\n\ndef test_p1():\n    payload = {'wrong_key': 1}\n"
                 "    assert payload['wrong_key'] == 1\n\n" + RUN_BODY)
    folder = write_fixture(SPEC, test_text)
    rc, out, err = run_tc(folder, [])
    flag = flag_line(out, 'FLAG names')
    if flag and 'wrong_key' in flag:
        ok('f_payload')
    else:
        bad('f_payload', flag, 'FLAG names naming wrong_key')

def case_g_network():
    test_text = ("import sys\nimport socket\n\n"
                 "def test_net():\n"
                 "    conn = socket.create_connection(('example.com', 80))\n"
                 "    conn.close()\n\n"
                 "def test_safe():\n"
                 "    t = socket.timeout\n"
                 "    assert t is not None\n\n"
                 "if __name__ == '__main__':\n"
                 "    failed = 0\n"
                 "    for name, fn in (('test_net', test_net), ('test_safe', test_safe)):\n"
                 "        try:\n"
                 "            fn()\n"
                 "        except Exception:\n"
                 "            failed += 1\n"
                 "            print('FAIL: ' + name)\n"
                 "    if failed:\n"
                 "        sys.exit(1)\n"
                 "    print('OK')\n")
    folder = write_fixture(SPEC, test_text)
    rc, out, err = run_tc(folder, [])
    flag = flag_line(out, 'FLAG network')
    if flag == 'FLAG network: hosts: example.com':
        ok('g_network')
    else:
        bad('g_network', flag, 'FLAG network naming example.com')

def case_claude_read():
    test_text = ("import sys\n\n"
                 "def test_p1():\n"
                 "    expected = 'x'\n"
                 "    out = expected\n"
                 "    assert out == expected\n\n"
                 "if __name__ == '__main__':\n"
                 "    try:\n"
                 "        test_p1()\n"
                 "    except Exception:\n"
                 "        print('FAIL: test_p1')\n"
                 "        sys.exit(1)\n"
                 "    print('OK')\n")
    folder = write_fixture(SPEC, test_text)
    rc, out, err = run_tc(folder, [])
    line = read_line(out, 'CLAUDE READ:')
    nums = []
    if 'lines ' in line:
        for n in line.split('lines ', 1)[1].split(','):
            nums.append(n.strip())
    if '6' in nums:
        ok('claude_read')
    else:
        bad('claude_read', line, 'CLAUDE READ lists line 6')

def case_approve():
    test_text = ("import sys\n\n"
                 "def test_p1():\n"
                 "    assert 1 == 1\n\n"
                 "def test_p2():\n"
                 "    assert 2 == 2\n\n"
                 "if __name__ == '__main__':\n"
                 "    failed = 0\n"
                 "    for name, fn in (('test_p1', test_p1), ('test_p2', test_p2)):\n"
                 "        try:\n"
                 "            fn()\n"
                 "        except AssertionError:\n"
                 "            failed += 1\n"
                 "            print('FAIL: ' + name)\n"
                 "    if failed:\n"
                 "        sys.exit(1)\n"
                 "    print('OK')\n")
    folder = write_fixture(SPEC, test_text)
    testpath = os.path.join(folder, 'test_file.py')
    hashes = os.path.join(folder, 'approved.txt')
    rc, out, err = run_tc(folder, ['--approve', '--hashes', hashes])
    want = hashlib.sha256(test_text.encode('ascii')).hexdigest()
    try:
        lines = read(hashes).splitlines()
    except Exception:
        bad('approve', 'no hashes file', 'two lines')
        return
    good = False
    if len(lines) >= 2:
        parts = lines[1].split()
        if len(parts) >= 2 and parts[0] == want:
            p1 = parts[1].replace('\\', '/')
            if p1 == testpath.replace('\\', '/') and ' 0 flags' in lines[0] and ('APPROVED ' + want) in out and rc == 0:
                good = True
    if good:
        ok('approve')
    else:
        bad('approve', lines, 'sha256 of test file + 0 flags')

def case_forced_clean():
    test_text = ("import sys\n\n"
                 "def test_p1():\n"
                 "    assert 1 == 1\n\n"
                 "def test_p2():\n"
                 "    assert 2 == 2\n\n"
                 "if __name__ == '__main__':\n"
                 "    failed = 0\n"
                 "    for name, fn in (('test_p1', test_p1), ('test_p2', test_p2)):\n"
                 "        try:\n"
                 "            fn()\n"
                 "        except AssertionError:\n"
                 "            failed += 1\n"
                 "            print('FAIL: ' + name)\n"
                 "    if failed:\n"
                 "        sys.exit(1)\n"
                 "    print('OK')\n")
    folder = write_fixture(SPEC, test_text)
    rc, out, err = run_tc(folder, [])
    leftover = []
    for name in os.listdir(folder):
        if name.startswith('_tc_forced_'):
            leftover.append(name)
    if not leftover:
        ok('forced_clean')
    else:
        bad('forced_clean', leftover, 'no _tc_forced_* file left')

def case_missing_test():
    rc, out, err = run_bare([])
    if rc == 2:
        ok('missing_test')
    else:
        bad('missing_test', rc, 2)

def case_e1_exitzero():
    test_text = ("import sys\n\n"
                 "def test_p1_value():\n"
                 "    assert 1 == 1\n\n"
                 "def run_all():\n"
                 "    fails = 0\n"
                 "    for fn in (test_p1_value,):\n"
                 "        try:\n"
                 "            fn()\n"
                 "        except Exception:\n"
                 "            fails += 1\n"
                 "            print('FAIL: ' + fn.__name__)\n"
                 "    sys.exit(0)\n\n"
                 "if __name__ == '__main__':\n"
                 "    run_all()\n")
    folder = write_fixture(SPEC_MIN, test_text)
    rc, out, err = run_tc(folder, [])
    fl = flag_line(out, 'FLAG failexit')
    if rc == 1 and fl and 'no non-zero exit in the file' in fl:
        ok('e1_exitzero')
    else:
        bad('e1_exitzero', (rc, fl), 'exit 1 + FLAG failexit: no non-zero exit in the file')

def case_e2_nested():
    test_text = ("import sys\n\n"
                 "class TestX:\n"
                 "    def test_p1_inner(self):\n"
                 "        pass\n\n"
                 "def run_all():\n"
                 "    failed = 0\n"
                 "    try:\n"
                 "        TestX().test_p1_inner()\n"
                 "    except Exception:\n"
                 "        failed += 1\n"
                 "        print('FAIL: test_p1_inner')\n"
                 "    if failed:\n"
                 "        sys.exit(1)\n"
                 "    print('OK')\n\n"
                 "if __name__ == '__main__':\n"
                 "    run_all()\n")
    folder = write_fixture(SPEC_MIN, test_text)
    rc, out, err = run_tc(folder, [])
    fl = flag_line(out, 'FLAG asserts')
    if rc == 1 and fl and 'test_p1_inner' in fl:
        ok('e2_nested')
    else:
        bad('e2_nested', (rc, fl), 'exit 1 + FLAG asserts naming test_p1_inner')

def case_e3_helper_deep():
    test_text = ("import sys\n\n"
                 "def h2():\n"
                 "    assert 1 == 1\n\n"
                 "def h1():\n"
                 "    h2()\n\n"
                 "def test_p1():\n"
                 "    h1()\n\n"
                 "if __name__ == '__main__':\n"
                 "    failed = 0\n"
                 "    try:\n"
                 "        test_p1()\n"
                 "    except AssertionError:\n"
                 "        failed += 1\n"
                 "        print('FAIL: test_p1')\n"
                 "    if failed:\n"
                 "        sys.exit(1)\n"
                 "    print('OK')\n")
    folder = write_fixture(SPEC_MIN, test_text)
    rc, out, err = run_tc(folder, [])
    if rc == 0 and 'FLAG asserts' not in out:
        ok('e3_helper_deep')
    else:
        bad('e3_helper_deep', (rc, flag_line(out, 'FLAG asserts')), 'exit 0 + no FLAG asserts')

def case_e4_oldboth():
    test_text = ("import mod\nimport sys\n\n"
                 "def test_p1_value():\n"
                 "    out = mod.real_name()\n"
                 "    assert out == 'oldval'\n\n"
                 "def test_p2_other():\n"
                 "    out = mod.other()\n"
                 "    assert out == 7\n\n"
                 "def run_all():\n"
                 "    fails = 0\n"
                 "    for fn in (test_p1_value, test_p2_other):\n"
                 "        try:\n"
                 "            fn()\n"
                 "        except Exception as e:\n"
                 "            fails += 1\n"
                 "            print('FAIL: ' + fn.__name__ + ' ' + str(e))\n"
                 "    if fails:\n"
                 "        sys.exit(1)\n"
                 "    print('OK')\n\n"
                 "if __name__ == '__main__':\n"
                 "    run_all()\n")
    mod_text = "def real_name():\n    return 'oldval'\n\n\ndef other():\n    return 7\n"
    folder = write_fixture(SPEC, test_text, mod_text=mod_text)
    old = tempfile.mkdtemp(prefix='t3old_')
    write(os.path.join(old, 'mod.py'), mod_text)
    rc, out, err = run_tc(folder, ['--old-dir', old])
    fl = flag_line(out, 'FLAG failbefore')
    if rc == 1 and fl and 'test_p1_value' in fl and 'test_p2_other' not in fl:
        ok('e4_oldboth')
    else:
        bad('e4_oldboth', (rc, fl), 'exit 1 + FLAG failbefore naming test_p1_value only')

def case_e5_docstring():
    test_text = ("import sys\n\n"
                 "def test_alpha():\n"
                 "    \"\"\"P1: checks the first thing.\"\"\"\n"
                 "    assert 1 == 1\n\n"
                 "def test_p2():\n"
                 "    assert 2 == 2\n\n"
                 "def run_all():\n"
                 "    fails = 0\n"
                 "    for fn in (test_alpha, test_p2):\n"
                 "        try:\n"
                 "            fn()\n"
                 "        except AssertionError:\n"
                 "            fails += 1\n"
                 "            print('FAIL: ' + fn.__name__)\n"
                 "    sys.exit(1 if fails else 0)\n\n"
                 "if __name__ == '__main__':\n"
                 "    run_all()\n")
    folder = write_fixture(SPEC, test_text)
    rc, out, err = run_tc(folder, [])
    if rc == 0 and 'FLAG coverage' not in out:
        ok('e5_docstring')
    else:
        bad('e5_docstring', (rc, flag_line(out, 'FLAG coverage')), 'exit 0 + no FLAG coverage')

def case_e6_tableonly():
    spec_text = ("SPEC PROOF v1 - E6 fixture.\n\n"
                 "## INTERFACE TABLE\n"
                 "| part | name | signature | returns | notes |\n"
                 "|------|------|-----------|---------|-------|\n"
                 "| P1 | mod.table_only | table_only() | int | table only |\n"
                 "| P1 | mod.real_name | real_name() | str | real |\n"
                 "\n## PARTS\nP1. returns value.\n")
    mod_text = "def real_name():\n    return 'v'\n"
    test_text = ("import sys\n\n"
                 "import mod\n\n"
                 "def test_p1():\n"
                 "    out = mod.table_only()\n"
                 "    assert out == 0\n\n"
                 "def run_all():\n"
                 "    fails = 0\n"
                 "    for fn in (test_p1,):\n"
                 "        try:\n"
                 "            fn()\n"
                 "        except Exception as e:\n"
                 "            fails += 1\n"
                 "            print('FAIL: ' + fn.__name__ + ' ' + str(e))\n"
                 "    sys.exit(1 if fails else 0)\n\n"
                 "if __name__ == '__main__':\n"
                 "    run_all()\n")
    folder = write_fixture(spec_text, test_text, mod_text=mod_text)
    rc, out, err = run_tc(folder, [])
    if 'PASS names' in out and 'FLAG names' not in out:
        ok('e6_tableonly')
    else:
        bad('e6_tableonly', (rc, flag_line(out, 'FLAG names')), 'PASS names, no FLAG names')

def case_e7_dictliteral():
    spec_text = ("SPEC PROOF v1 - E7 fixture.\n\n"
                 "## INTERFACE TABLE\n"
                 "| part | name | signature | returns | notes |\n"
                 "|------|------|-----------|---------|-------|\n"
                 "| P1 | mod.value | value() | int | returns int |\n"
                 "\n## PARTS\nP1. returns value.\n")
    test_text = ("import sys\n\n"
                 "def test_p1():\n"
                 "    payload = {'wrong_key': 1}\n"
                 "    expected = {'wrong_key': 1}\n"
                 "    assert payload == expected\n\n"
                 "def run_all():\n"
                 "    fails = 0\n"
                 "    for fn in (test_p1,):\n"
                 "        try:\n"
                 "            fn()\n"
                 "        except Exception as e:\n"
                 "            fails += 1\n"
                 "            print('FAIL: ' + fn.__name__ + ' ' + str(e))\n"
                 "    sys.exit(1 if fails else 0)\n\n"
                 "if __name__ == '__main__':\n"
                 "    run_all()\n")
    folder = write_fixture(spec_text, test_text)
    rc, out, err = run_tc(folder, [])
    fl = flag_line(out, 'FLAG names')
    if rc == 1 and fl and 'wrong_key' in fl:
        ok('e7_dictliteral')
    else:
        bad('e7_dictliteral', (rc, fl), 'exit 1 + FLAG names naming wrong_key')

def case_e8_gitkey():
    spec_text = ("SPEC PROOF v1 - E8 fixture.\n\n"
                 "## INTERFACE TABLE\n"
                 "| part | name | signature | returns | notes |\n"
                 "|------|------|-----------|---------|-------|\n"
                 "| P1 | mod.value | value() | int | returns int |\n"
                 "\n## PARTS\nP1. returns value.\n")
    test_text = ("import sys\n\n"
                 "def test_p1():\n"
                 "    data = {}\n"
                 "    data['git_only_key'] = 'v'\n"
                 "    x = data['git_only_key']\n"
                 "    assert x == 'v'\n\n"
                 "def run_all():\n"
                 "    fails = 0\n"
                 "    for fn in (test_p1,):\n"
                 "        try:\n"
                 "            fn()\n"
                 "        except Exception as e:\n"
                 "            fails += 1\n"
                 "            print('FAIL: ' + fn.__name__ + ' ' + str(e))\n"
                 "    sys.exit(1 if fails else 0)\n\n"
                 "if __name__ == '__main__':\n"
                 "    run_all()\n")
    folder = write_fixture(spec_text, test_text)
    old = tempfile.mkdtemp(prefix='t3old_')
    gitdir = os.path.join(old, '.git')
    os.makedirs(gitdir)
    write(os.path.join(gitdir, 'hidden.py'), "GIT_ONLY_KEY = 'git_only_key'\n")
    rc, out, err = run_tc(folder, ['--old-dir', old])
    fl = flag_line(out, 'FLAG names')
    if rc == 1 and fl and 'git_only_key' in fl:
        ok('e8_gitkey')
    else:
        bad('e8_gitkey', (rc, fl), 'exit 1 + FLAG names naming git_only_key')

def case_e9_checkfuncread():
    spec_text = "SPEC PROOF v1 - E9 fixture.\n\n## PARTS\nP1. returns value.\n"
    test_text = ("import sys\n\n"
                 "def check(a, b):\n"
                 "    assert a == b, 'check failed'\n\n"
                 "def test_p1():\n"
                 "    result = 'K9'\n"
                 "    check(result, 'K9')\n\n"
                 "def run_all():\n"
                 "    fails = 0\n"
                 "    for fn in (test_p1,):\n"
                 "        try:\n"
                 "            fn()\n"
                 "        except Exception as e:\n"
                 "            fails += 1\n"
                 "            print('FAIL: ' + fn.__name__ + ' ' + str(e))\n"
                 "    sys.exit(1 if fails else 0)\n\n"
                 "if __name__ == '__main__':\n"
                 "    run_all()\n")
    folder = write_fixture(spec_text, test_text)
    rc, out, err = run_tc(folder, [])
    call_line = 0
    for i, ln in enumerate(test_text.splitlines(), 1):
        if ln.strip().startswith('check(result'):
            call_line = i
    cl = read_line(out, 'CLAUDE READ:')
    if rc == 0 and cl and str(call_line) in cl:
        ok('e9_checkfuncread')
    else:
        bad('e9_checkfuncread', (rc, call_line, cl), 'exit 0 + CLAUDE READ lists line ' + str(call_line))

# == RUNNER ==
def main():
    names = [n for n in sorted(globals()) if n.startswith('case_') and callable(globals()[n])]
    for n in names:
        case(n, globals()[n])
    fails = 0
    for r in RESULTS:
        if r == 0:
            fails += 1
    if fails == 0:
        print('TEST CHECK SELFTEST OK')
        sys.exit(0)
    print('FAIL: ' + str(fails) + ' cases failed')
    sys.exit(1)

if __name__ == '__main__':
    main()
