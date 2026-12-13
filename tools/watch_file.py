#!/usr/bin/env python3
"""Kinmere file watcher (Claude-Project only, Owner 12/13): wait until a file matching a pattern appears and stops growing.

Built for AFK workflows: waiting on Claude Science answer files, run outputs, logs. Cheaper than polling a chat page.

  python -B tools/watch_file.py --consult 03                 # Claude Science answer to inbox consult 03
  python -B tools/watch_file.py "runs/gate_*/days.csv" --new-only --timeout 7200
  python -B tools/watch_file.py --consult 03 --print-plan    # show what it would watch, then exit

A file counts as FOUND when
  - it matches a pattern (glob, ** allowed),
  - it is at least --min-bytes long,
  - with --new-only: it did not exist at start, or its size / modified time changed since start,
  - its size and modified time have not changed for --stable seconds (a writer that is still appending is not done).
--consult NN = patterns reviews/NN-*answer*.md in BOTH this checkout and the main checkout, --new-only, and
--move-to this checkout's reviews/ (HARD RULE: answer files that land in the main checkout must move into the worktree
before any ff-merge). A move never overwrites: if the target exists, nothing moves and the exit code is 3.

Prints one line per event:  FOUND <path> <bytes>  |  MOVED <src> -> <dst>  |  TIMEOUT <seconds>  |  MOVE-REFUSED ...
Exit codes: 0 found, 2 timeout, 3 move refused, 64 usage error.
"""
import argparse
import glob
import os
import shutil
import subprocess
import sys
import time

EXIT_FOUND, EXIT_TIMEOUT, EXIT_MOVE, EXIT_USAGE = 0, 2, 3, 64
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)


def main_checkout():
    """Root of the main checkout (parent of the shared .git), or None if git cannot tell."""
    try:
        out = subprocess.run(['git', 'rev-parse', '--path-format=absolute', '--git-common-dir'], cwd=REPO,
                             capture_output=True, text=True, timeout=20).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return None
    return os.path.dirname(out) if out.endswith('.git') else None


def consult_plan(nn):
    pats = [os.path.join(REPO, 'reviews', nn + '-*answer*.md')]
    main = main_checkout()
    if main and os.path.normcase(os.path.abspath(main)) != os.path.normcase(REPO):
        pats.append(os.path.join(main, 'reviews', nn + '-*answer*.md'))
    return pats, os.path.join(REPO, 'reviews')


def stat_of(path):
    try:
        st = os.stat(path)
    except OSError:
        return None
    return (st.st_size, st.st_mtime_ns)


def matches(patterns):
    seen = set()
    for pat in patterns:
        for p in glob.glob(pat, recursive=True):
            if os.path.isfile(p):
                seen.add(os.path.abspath(p))
    return sorted(seen)


def move_into(src, dest_dir):
    """Move src into dest_dir unless it is already there. Returns (ok, message)."""
    dest_dir = os.path.abspath(dest_dir)
    if os.path.normcase(os.path.dirname(os.path.abspath(src))) == os.path.normcase(dest_dir):
        return True, None
    dst = os.path.join(dest_dir, os.path.basename(src))
    if os.path.exists(dst):
        return False, 'MOVE-REFUSED %s -> %s (target exists; nothing moved)' % (src, dst)
    os.makedirs(dest_dir, exist_ok=True)
    shutil.move(src, dst)
    return True, 'MOVED %s -> %s' % (src, dst)


def watch(patterns, stable, timeout, interval, new_only, min_bytes):
    """Returns (path, bytes) of the first file that settles, or None on timeout."""
    start_stat = {p: stat_of(p) for p in matches(patterns)} if new_only else {}
    last = {}            # path -> (stat, time that stat was first seen)
    t0 = time.monotonic()
    while True:
        now = time.monotonic()
        for p in matches(patterns):
            st = stat_of(p)
            if st is None or st[0] < min_bytes:
                last.pop(p, None)
                continue
            if new_only and start_stat.get(p) == st:
                continue
            prev = last.get(p)
            if prev is None or prev[0] != st:
                last[p] = (st, now)
            elif now - prev[1] >= stable:
                return p, st[0]
        if now - t0 >= timeout:
            return None
        time.sleep(interval)


def parse(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('patterns', nargs='*', help='glob patterns (quote them)')
    ap.add_argument('--consult', help='inbox consult number, e.g. 03')
    ap.add_argument('--stable', type=float, default=20.0, help='seconds without change before a file counts (20)')
    ap.add_argument('--timeout', type=float, default=3600.0, help='give up after this many seconds (3600)')
    ap.add_argument('--interval', type=float, default=5.0, help='seconds between looks (5)')
    ap.add_argument('--new-only', action='store_true', help='ignore files unchanged since the watcher started')
    ap.add_argument('--min-bytes', type=int, default=1, help='ignore files shorter than this (1 = skip empty files)')
    ap.add_argument('--move-to', help='move the found file into this folder (never overwrites)')
    ap.add_argument('--print-plan', action='store_true', help='print patterns and settings, then exit')
    a = ap.parse_args(argv)
    pats, move_to, new_only = list(a.patterns), a.move_to, a.new_only
    if a.consult:
        if not a.consult.isdigit():
            ap.error('--consult takes the consult number, e.g. 03')
        cp, cdest = consult_plan(a.consult.zfill(2))
        pats += cp
        move_to = move_to or cdest
        new_only = True
    if not pats:
        ap.error('give at least one pattern or --consult NN')
    if a.stable < 0 or a.timeout <= 0 or a.interval <= 0 or a.min_bytes < 0:
        ap.error('--stable >= 0, --timeout > 0, --interval > 0, --min-bytes >= 0')
    return a, pats, move_to, new_only


def main(argv=None):
    try:
        a, pats, move_to, new_only = parse(argv)
    except SystemExit as e:
        return EXIT_USAGE if e.code else 0
    if a.print_plan:
        for p in pats:
            print('WATCH', p)
        print('SETTINGS stable=%g timeout=%g interval=%g new_only=%s min_bytes=%d move_to=%s'
              % (a.stable, a.timeout, a.interval, new_only, a.min_bytes, move_to))
        return 0
    hit = watch(pats, a.stable, a.timeout, a.interval, new_only, a.min_bytes)
    if hit is None:
        print('TIMEOUT %g' % a.timeout, flush=True)
        return EXIT_TIMEOUT
    path, size = hit
    print('FOUND %s %d' % (path, size), flush=True)
    if move_to:
        ok, msg = move_into(path, move_to)
        if msg:
            print(msg, flush=True)
        if not ok:
            return EXIT_MOVE
    return EXIT_FOUND


if __name__ == '__main__':
    sys.exit(main())
