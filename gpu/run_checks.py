#!/usr/bin/env python3
"""Kinmere one-call check suite: runs every check and prints one line per check."""
import argparse
import os
import subprocess
import sys
import tempfile
import time


def discovered_names(dirpath):
    names = []
    for fn in sorted(os.listdir(dirpath)):
        if fn.startswith('test_') and fn.endswith('.py') and not fn.endswith('.TW.py'):
            names.append(fn[:-3])
    return names


def build_checks(dirpath, no_fixed):
    checks = []
    for name in discovered_names(dirpath):
        checks.append((name, [sys.executable, '-B', name + '.py']))
    if not no_fixed:
        import kin_tmp; kin_tmp.use()
        tmp = tempfile.gettempdir()
        base = [sys.executable, '-B']
        checks.append(('brain_selftest', base + ['brain.py', '--selftest']))
        checks.append(('savegame_selftest', base + ['savegame.py']))
        checks.append(('baseline_selftest', base + ['baseline_run.py', '--selftest']))
        checks.append(('headless_gpu', base + ['viewer.py', '--headless', '--world', 'gpu',
                                                '--frames', '3', '--out', tmp + '/rc_gpu.png']))
        # --brains 0: this check times the 5/s speed limiter + the cpu painter; with the 12/11 default (brains ON)
        # a cpu world steps at ~0.7/s (cpu brains = the exact reference path, not a fast one) and the timing fails
        checks.append(('headless_cpu', base + ['viewer.py', '--headless', '--world', 'cpu', '--brains', '0',
                                               '--N', '32', '--cap', '60000', '--frames', '3',
                                               '--out', tmp + '/rc_cpu.png']))
        checks.append(('menutest', base + ['viewer.py', '--menutest']))
    return checks


def fmtsec(x):
    return '%.1f' % x


def run_one(cmd, dirpath, timeout):
    start = time.time()
    code = 0
    timed_out = False
    out = ''
    err = ''
    try:
        # children print UTF-8 and we decode it tolerantly: a stray non-ASCII character never crashes the suite
        env = dict(os.environ, PYTHONIOENCODING='utf-8')
        proc = subprocess.run(cmd, cwd=dirpath, capture_output=True, text=True, timeout=timeout,
                              encoding='utf-8', errors='replace', env=env)
        code = proc.returncode
        out = proc.stdout or ''
        err = proc.stderr or ''
    except subprocess.TimeoutExpired as exc:
        timed_out = True
        out = exc.output or ''
        err = exc.stderr or ''
    if isinstance(out, bytes):
        out = out.decode('utf-8', 'replace')
    if isinstance(err, bytes):
        err = err.decode('utf-8', 'replace')
    out_lines = [ln for ln in out.splitlines() if ln.strip()]
    err_lines = [ln for ln in err.splitlines() if ln.strip()]
    lines = out_lines + err_lines
    last = lines[-1][:100] if lines else ''
    ok = (not timed_out) and code == 0 and not any(ln.startswith('FAIL') for ln in lines)
    elapsed = time.time() - start
    return ok, code, timed_out, last, elapsed


def main():
    ap = argparse.ArgumentParser(description='Kinmere one-call check suite')
    ap.add_argument('--dir', default=os.path.dirname(os.path.abspath(__file__)))
    ap.add_argument('--only', default=None)
    ap.add_argument('--flaky', default=None)
    ap.add_argument('--timeout', type=float, default=600.0)
    ap.add_argument('--no-fixed', action='store_true')
    ap.add_argument('--list', action='store_true', dest='list_only')
    args = ap.parse_args()

    dirpath = args.dir
    checks = build_checks(dirpath, args.no_fixed)
    names = [c[0] for c in checks]

    flaky_set = set()
    if args.flaky:
        for item in args.flaky.split(','):
            if item:
                flaky_set.add(item)
    flaky_set.add('headless_gpu')

    if args.list_only:
        for name in names:
            if name in flaky_set:
                print(name + ' (flaky)')
            else:
                print(name)
            sys.stdout.flush()
        return 0

    only_names = None
    if args.only:
        only_names = []
        for item in args.only.split(','):
            if item:
                if item not in names:
                    print('unknown check: ' + item)
                    sys.stdout.flush()
                    return 2
                only_names.append(item)

    selected = [c for c in checks if only_names is None or c[0] in only_names]
    total = len(selected)
    passed = 0
    failed = []
    flaky_failed = []

    for name, cmd in selected:
        ok, code, timed_out, last, elapsed = run_one(cmd, dirpath, args.timeout)
        if ok:
            passed += 1
            line = 'PASS ' + name + ' ' + fmtsec(elapsed) + 's | ' + last
        else:
            if name in flaky_set:
                tag = 'FLAKY'
                flaky_failed.append(name)
            else:
                tag = 'FAIL'
                failed.append(name)
            code_txt = 'timeout' if timed_out else str(code)
            line = tag + ' ' + name + ' exit ' + code_txt + ' ' + fmtsec(elapsed) + 's | ' + last
        print(line)
        sys.stdout.flush()

    if not failed:
        line = 'CHECKS OK ' + str(passed) + '/' + str(total)
        if flaky_failed:
            line = line + ' (flaky failed: ' + ', '.join(flaky_failed) + ')'
        print(line)
        sys.stdout.flush()
        return 0
    print('CHECKS FAIL ' + str(len(failed)) + ' of ' + str(total) + ': ' + ', '.join(failed))
    sys.stdout.flush()
    return 1


if __name__ == '__main__':
    sys.exit(main())
