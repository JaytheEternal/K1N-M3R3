#!/usr/bin/env python3
"""AGY inbox watcher: wait for a new *.md brief in PROJECTS/agy/inbox that has stopped growing.

CPU-only (Python standard library only, no GPU, no network/Google service calls).

Usage:
  python -B tools/agy/watch_inbox.py
  python -B tools/agy/watch_inbox.py --new-only --timeout 3600
  python -B tools/agy/watch_inbox.py --print-plan

A *.md file directly inside the inbox directory (subdirectories such as done/ are ignored) counts as FOUND when:
  - it is a regular file ending in .md (case-insensitive) of at least --min-bytes bytes,
  - with --new-only: it did not exist at startup, or its size / mtime changed since startup,
  - its (size, mtime_ns) has remained unchanged across polls for at least --stable seconds (default 10 s).

Prints one line on exit:  FOUND <abspath> <bytes>  |  TIMEOUT <seconds>
Exit codes: 0 found, 2 timeout, 64 usage or missing inbox directory.
"""
import argparse
import os
import subprocess
import sys
import time

EXIT_FOUND, EXIT_TIMEOUT, EXIT_USAGE = 0, 2, 64
MIN_INTERVAL = 30.0
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))


def default_inbox():
    """Resolve PROJECTS/agy/inbox in the main Kinmere checkout."""
    main = None
    try:
        out = subprocess.run(
            ['git', 'rev-parse', '--path-format=absolute', '--git-common-dir'],
            cwd=REPO,
            capture_output=True,
            text=True,
            timeout=20,
        ).stdout.strip()
        if out.endswith('.git'):
            main = os.path.dirname(out)
    except (OSError, subprocess.TimeoutExpired):
        main = None
    if not main:
        main = os.path.join(os.path.dirname(REPO), 'Kinmere')
    return os.path.join(main, 'PROJECTS', 'agy', 'inbox')


def stat_of(path):
    """Return (st_size, st_mtime_ns) for path, or None if unavailable."""
    try:
        st = os.stat(path)
    except OSError:
        return None
    return (st.st_size, st.st_mtime_ns)


def list_md_files(inbox_dir):
    """Return sorted absolute paths of *.md regular files directly inside inbox_dir."""
    found = []
    try:
        with os.scandir(inbox_dir) as it:
            for entry in it:
                if entry.name.lower().endswith('.md') and entry.is_file():
                    found.append(os.path.abspath(entry.path))
    except OSError:
        return []
    found.sort()
    return found


def watch(inbox_dir, stable, interval, timeout, new_only, min_bytes):
    """Poll inbox_dir every interval seconds until a *.md settles for stable seconds, or timeout."""
    start_stat = {p: stat_of(p) for p in list_md_files(inbox_dir)} if new_only else {}
    last = {}  # path -> (stat, monotonic time that stat was first observed)
    t0 = time.monotonic()
    while True:
        now = time.monotonic()
        current = list_md_files(inbox_dir)
        current_set = set(current)
        for dead in [p for p in last if p not in current_set]:
            del last[dead]

        for p in current:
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

        if timeout > 0:
            elapsed = now - t0
            if elapsed >= timeout:
                return None
            time.sleep(min(interval, timeout - elapsed))
        else:
            time.sleep(interval)


def parse(argv):
    """Parse CLI arguments and validate constraints."""
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--inbox', default=default_inbox(), help='inbox directory to watch')
    ap.add_argument('--stable', type=float, default=10.0, help='seconds unchanged before a file counts (10)')
    ap.add_argument('--interval', type=float, default=30.0, help='seconds between polls (>= 30, default 30)')
    ap.add_argument('--timeout', type=float, default=0.0, help='seconds before giving up (0 = wait forever)')
    ap.add_argument('--min-bytes', type=int, default=1, help='ignore files smaller than this many bytes (1)')
    ap.add_argument('--new-only', action='store_true', help='ignore files unchanged since watcher start')
    ap.add_argument('--allow-fast', action='store_true', help='allow --interval < 30 (for tests only)')
    ap.add_argument('--print-plan', action='store_true', help='print watch target and settings, then exit')
    a = ap.parse_args(argv)
    if a.stable < 0 or a.timeout < 0 or a.interval <= 0 or a.min_bytes < 0:
        ap.error('--stable >= 0, --timeout >= 0, --interval > 0, --min-bytes >= 0')
    if not a.allow_fast and a.interval < MIN_INTERVAL:
        ap.error('--interval must be >= %g seconds (use --allow-fast only in tests)' % MIN_INTERVAL)
    a.inbox = os.path.abspath(a.inbox)
    return a


def main(argv=None):
    """Entry point for the AGY inbox watcher."""
    try:
        a = parse(argv)
    except SystemExit as e:
        return EXIT_USAGE if e.code else 0
    if not os.path.isdir(a.inbox):
        print('ERROR inbox directory does not exist: %s' % a.inbox, file=sys.stderr)
        return EXIT_USAGE
    if a.print_plan:
        print('WATCH %s' % a.inbox)
        print('SETTINGS stable=%g interval=%g timeout=%g new_only=%s min_bytes=%d'
              % (a.stable, a.interval, a.timeout, a.new_only, a.min_bytes))
        return 0
    hit = watch(a.inbox, a.stable, a.interval, a.timeout, a.new_only, a.min_bytes)
    if hit is None:
        print('TIMEOUT %g' % a.timeout, flush=True)
        return EXIT_TIMEOUT
    path, size = hit
    print('FOUND %s %d' % (path, size), flush=True)
    return EXIT_FOUND


if __name__ == '__main__':
    sys.exit(main())
