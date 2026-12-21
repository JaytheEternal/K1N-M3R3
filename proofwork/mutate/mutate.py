# mutate.py - generic planted-bug runner.
# python mutate.py --dir DIR --test "CMD" --ok "TEXT" --mutants FILE [--timeout SECONDS]
import argparse
import os
import shlex
import shutil
import subprocess
import sys
import tempfile

NL = chr(10)


def parse_header(line):
    rest = line[11:]
    sp = rest.rfind(' (')
    if sp >= 0:
        name = rest[:sp]
    else:
        name = rest.strip()
    lp = line.rfind('(')
    rp = line.rfind(')')
    if lp >= 0 and rp > lp:
        fname = line[lp + 1:rp]
    else:
        fname = ''
    return name, fname


def parse_mutants(text):
    muts = []
    cur = None
    section = None
    for line in text.splitlines():
        if line.startswith('=== MUTANT '):
            if cur is not None:
                muts.append(cur)
            name, fname = parse_header(line)
            cur = dict(name=name, file=fname, old=[], new=[])
            section = None
        elif line == 'OLD:':
            section = 'old'
        elif line == 'NEW:':
            section = 'new'
        elif cur is not None and section is not None:
            if section == 'old':
                cur['old'].append(line)
            else:
                cur['new'].append(line)
    if cur is not None:
        muts.append(cur)
    return muts


def finish(m):
    old = NL.join(m['old'])
    new = list(m['new'])
    while new and new[-1] == '':
        new.pop()
    m['old'] = old
    m['new'] = NL.join(new)
    return m


def read_norm(path):
    with open(path, encoding='utf-8', newline='') as f:
        data = f.read()
    return data.replace(chr(13) + chr(10), chr(10))


def copy_project(src, dst):
    # top-level FILES only (spec): a project's runs/ or saves/ folders can hold gigabytes
    for fn in os.listdir(src):
        p = os.path.join(src, fn)
        if os.path.isfile(p):
            shutil.copy2(p, os.path.join(dst, fn))


def run_test(cmd, cwd, timeout):
    args = shlex.split(cmd)
    try:
        r = subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=timeout)
        return r.returncode, r.stdout + r.stderr, False
    except subprocess.TimeoutExpired:
        return None, '', True


def passed(rc, out, ok):
    return rc == 0 and ok in out


def last_line(out):
    lines = out.splitlines()
    if lines:
        return lines[-1]
    return ''


def why(out, timed_out):
    if timed_out:
        return 'timeout'
    for line in out.splitlines():
        if line.startswith('FAIL'):
            return line
    return last_line(out)


def run_in_copy(src, work, cmd, ok, timeout, mutate=None):
    copy_project(src, work)
    if mutate is not None:
        rel, old, new = mutate
        path = os.path.join(work, rel)
        content = read_norm(path)          # same line endings as the count check, so the bug is really planted
        if content.count(old) != 1:
            raise RuntimeError('OLD text not found once in the copy of ' + rel)
        content = content.replace(old, new, 1)
        with open(path, 'w', encoding='utf-8', newline='') as f:
            f.write(content)
    rc, out, timed_out = run_test(cmd, work, timeout)
    shutil.rmtree(work, ignore_errors=True)
    return passed(rc, out, ok), out, timed_out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dir', required=True)
    ap.add_argument('--test', required=True)
    ap.add_argument('--ok', required=True)
    ap.add_argument('--mutants', required=True)
    ap.add_argument('--timeout', type=int, default=900)
    a = ap.parse_args()
    src = a.dir
    with open(a.mutants, encoding='utf-8') as f:
        text = f.read()
    muts = [finish(m) for m in parse_mutants(text)]

    # 1. reference run: unmutated copy must pass before any mutant runs
    work = tempfile.mkdtemp(prefix='mutate_ref_')
    good, out, timed_out = run_in_copy(src, work, a.test, a.ok, a.timeout)
    if not good:
        print('REFERENCE FAIL | ' + last_line(out))
        sys.exit(2)
    print('REFERENCE PASS | ' + last_line(out))

    # 2. each mutant in its own fresh copy
    caught = 0
    for m in muts:
        orig_path = os.path.join(src, m['file'])
        count = 0
        if os.path.isfile(orig_path):
            try:
                orig = read_norm(orig_path)
                count = orig.count(m['old'])
            except OSError:
                count = 0
        if count != 1:
            print('SKIP ' + m['name'] + ': OLD found ' + str(count) + ' times')
            continue
        work = tempfile.mkdtemp(prefix='mutate_mut_')
        good, out, timed_out = run_in_copy(src, work, a.test, a.ok, a.timeout,
                                           mutate=(m['file'], m['old'], m['new']))
        if good:
            print('MISSED ' + m['name'] + ' | ' + last_line(out))
        else:
            caught += 1
            print('CAUGHT ' + m['name'] + ' | ' + why(out, timed_out))
        shutil.rmtree(work, ignore_errors=True)

    total = len(muts)
    print('MUTANTS ' + str(caught) + '/' + str(total) + ' CAUGHT')
    sys.exit(0 if caught == total else 1)


if __name__ == '__main__':
    main()
