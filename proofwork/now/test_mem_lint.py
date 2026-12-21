import os
import shutil
import subprocess
import sys
import tempfile

NL = chr(10)
LINT = 'mem_lint.py'
DIRS = []


def run_lint(*args):
    cmd = [sys.executable, '-B', LINT]
    cmd = cmd + list(args)
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    return p


def body_lines(p):
    lines = p.stdout.split(NL)
    while lines and lines[-1] == '':
        lines.pop()
    return lines


def base(p):
    lines = body_lines(p)
    if p.returncode != 0:
        return False, lines, 'exit code %d; out=%r err=%r' % (p.returncode, p.stdout[:600], p.stderr[:1600])
    if not lines:
        return False, lines, 'empty output'
    last = lines[-1]
    prefix = 'MEMORY LINT: '
    suffix = ' findings'
    if not last.startswith(prefix) or not last.endswith(suffix):
        return False, lines, 'bad last line ' + repr(last)
    core = last[len(prefix):len(last) - len(suffix)]
    if not core.isdigit():
        return False, lines, 'bad count in ' + repr(last)
    body = lines[:-1]
    if body != sorted(body):
        return False, body, 'finding lines not in plain sorted order'
    if int(core) != len(body):
        return False, body, 'count %s but %d finding lines' % (core, len(body))
    return True, body, ''


def ok(n, name):
    print('OK: check%d %s' % (n, name))


def fail(n, reason):
    print('FAIL: check%d %s' % (n, reason))
    sys.exit(1)


def make_dir():
    d = tempfile.mkdtemp()
    DIRS.append(d)
    return d


def wfile(path, content):
    f = open(path, 'w')
    f.write(content)
    f.close()


def expect_body(n, p, want):
    good, body, why = base(p)
    if not good:
        fail(n, why)
    if body != want:
        fail(n, 'got %r want %r' % (body, want))


def expect_has(n, p, wanted, absent_prefixes=()):
    good, body, why = base(p)
    if not good:
        fail(n, why)
    for w in wanted:
        if w not in body:
            fail(n, 'missing line ' + repr(w))
    for pref in absent_prefixes:
        for line in body:
            if line.startswith(pref):
                fail(n, 'unexpected line ' + repr(line))


def check1():
    d = make_dir()
    wfile(os.path.join(d, 'big.md'), 'x' * (41 * 1024))
    wfile(os.path.join(d, 'small.md'), 'y' * 100)
    p = run_lint('--root', d)
    expect_body(1, p, ['SIZE big.md 41.0 KB > 40 KB'])
    p2 = run_lint('--root', d, '--kb-max', '50')
    expect_body(1, p2, [])
    ok(1, 'size')


def check2():
    d = make_dir()
    content = NL.join(['- STATUS a', '- STATUS b', '- STATUS c', '- STATUS d', '  - STATUS e']) + NL
    wfile(os.path.join(d, 'COMPACT-SUMMARY.md'), content)
    p = run_lint('--root', d)
    expect_body(2, p, ['STATUS COMPACT-SUMMARY.md 4 STATUS lines > 3'])
    p2 = run_lint('--root', d, '--status-max', '4')
    expect_body(2, p2, [])
    ok(2, 'status')


def check3():
    d = make_dir()
    gpu = os.path.join(d, 'gpu')
    os.mkdir(gpu)
    wfile(os.path.join(gpu, 'real.py'), 'x')
    x = make_dir()
    xt = os.path.join(x, 'tools')
    os.mkdir(xt)
    wfile(os.path.join(xt, 'extra.py'), 'x')
    three = NL.join(['see gpu/real.py', 'see gpu/gone.py', 'see tools/extra.py']) + NL
    wfile(os.path.join(d, 'COMPACT-SUMMARY.md'), three)
    wfile(os.path.join(d, 'NOTES.md'), 'see gpu/gone.py' + NL)
    p = run_lint('--root', d, '--also', x)
    expect_body(3, p, ['POINTER COMPACT-SUMMARY.md:2 missing gpu/gone.py'])
    p2 = run_lint('--root', d)
    want2 = ['POINTER COMPACT-SUMMARY.md:2 missing gpu/gone.py', 'POINTER COMPACT-SUMMARY.md:3 missing tools/extra.py']
    expect_body(3, p2, want2)
    abs_real = os.path.join(gpu, 'real.py').replace(chr(92), '/')
    gpu_slash = gpu.replace(chr(92), '/')
    if gpu_slash.endswith('/'):
        gpu_slash = gpu_slash[:-1]
    abs_nothere = gpu_slash + '/nothere.py'
    five = three + 'see ' + abs_real + NL + 'see ' + abs_nothere + NL
    wfile(os.path.join(d, 'COMPACT-SUMMARY.md'), five)
    p3 = run_lint('--root', d, '--also', x)
    want3 = ['POINTER COMPACT-SUMMARY.md:2 missing gpu/gone.py', 'POINTER COMPACT-SUMMARY.md:5 missing ' + abs_nothere]
    expect_body(3, p3, want3)
    ok(3, 'pointers')


def check4():
    mem = make_dir()
    wfile(os.path.join(mem, 'MEMORY.md'), NL.join(['- [A](a.md) x', '- [G](gone.md) y']) + NL)
    full_a = NL.join(['---', 'name: a', 'description: d', 'metadata:', '  type: user', '---']) + NL
    full_b = NL.join(['---', 'name: b', 'description: d', 'metadata:', '  type: user', '---']) + NL
    short_b = NL.join(['---', 'name: b', 'metadata:', '  type: user', '---']) + NL
    wfile(os.path.join(mem, 'a.md'), full_a)
    wfile(os.path.join(mem, 'b.md'), full_b)
    p = run_lint('--root', mem, '--memory', mem)
    expect_has(4, p, ['INDEX missing gone.md', 'INDEX unlisted b.md'], ('FRONT a.md', 'FRONT b.md'))
    wfile(os.path.join(mem, 'b.md'), short_b)
    p2 = run_lint('--root', mem, '--memory', mem)
    expect_has(4, p2, ['INDEX missing gone.md', 'INDEX unlisted b.md', 'FRONT b.md missing description'], ('FRONT a.md',))
    mem2 = make_dir()
    p3 = run_lint('--root', mem2, '--memory', mem2)
    expect_has(4, p3, ['INDEX missing MEMORY.md'])
    ok(4, 'memory')


def check5():
    p = run_lint()
    blob = p.stdout + p.stderr
    if p.returncode != 1:
        fail(5, 'no --root gave exit %d, want 1' % p.returncode)
    if 'MEMORY LINT FAIL' not in blob:
        fail(5, 'no --root output lacks MEMORY LINT FAIL')
    d = make_dir()
    missing = os.path.join(d, 'no_such_folder')
    p2 = run_lint('--root', missing)
    blob2 = p2.stdout + p2.stderr
    if p2.returncode != 1:
        fail(5, 'missing root gave exit %d, want 1' % p2.returncode)
    if 'MEMORY LINT FAIL' not in blob2:
        fail(5, 'missing root output lacks MEMORY LINT FAIL')
    ok(5, 'cli')


def main():
    try:
        check1()
        check2()
        check3()
        check4()
        check5()
    finally:
        for d in list(DIRS):
            shutil.rmtree(d, ignore_errors=True)
    print('MEMORY LINT PROOF OK')


if __name__ == '__main__':
    main()
