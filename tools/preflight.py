#!/usr/bin/env python3
# GUARD-PF-CODE: preflight status block (GUARDS spec part 5).
# Standard library only. Informational: the normal run always exits 0.
# Use: python -B preflight.py [--quiet-hours 3] [--now 'MM/DD h:mm AM']
#                             [--root <dir>] [--booking <file>] [--selftest]

import argparse
import datetime
import glob
import os
import re
import subprocess
import sys
import tempfile

STAMP_RE = re.compile(r'(\d{1,2})/(\d{1,2}) (\d{1,2}):(\d{2}) (AM|PM)')
BARE_STAMP_RE = re.compile(r'^\s*\d{1,2}/\d{1,2} \d{1,2}:\d{2} (AM|PM)\s*$')
MARKER_FWD = '.claude/worktrees/'
MARKER_BWD = '.claude\\worktrees/'
# Shared workspace = the folder two levels above the repo (override: env KINMERE_WORKSPACE).
_WS = os.environ.get("KINMERE_WORKSPACE") or os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
DEFAULT_BOOKING = os.path.join(_WS, "Claude-Handoffs", "GPU-BOOKING.md")


def run_git(args, cwd):
    # Run a git command with cwd=cwd; return (returncode, stripped stdout).
    try:
        proc = subprocess.run(['git'] + list(args), cwd=cwd,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              universal_newlines=True)
        return proc.returncode, (proc.stdout or '').strip()
    except OSError:
        return 1, ''


def last_part(path):
    parts = [p for p in re.split(r'[\\/]+', path) if p]
    return parts[-1] if parts else ''


def fmt_stamp(dt):
    hour12 = dt.hour % 12
    if hour12 == 0:
        hour12 = 12
    ampm = 'AM' if dt.hour < 12 else 'PM'
    return '%d/%d %d:%02d %s' % (dt.month, dt.day, hour12, dt.minute, ampm)


def parse_stamp(text, reference):
    # Parse a yearless 'MM/DD h:mm AM|PM' stamp against reference.
    # Year = reference's year; if that lands in the future, the year before.
    # 12 AM = 00:xx, 12 PM = 12:xx. None when absent or invalid.
    match = STAMP_RE.search(text)
    if match is None:
        return None
    month = int(match.group(1))
    day = int(match.group(2))
    hour = int(match.group(3))
    minute = int(match.group(4))
    ampm = match.group(5)
    if ampm == 'AM' and hour == 12:
        hour = 0
    elif ampm == 'PM' and hour != 12:
        hour += 12
    try:
        dt = datetime.datetime(reference.year, month, day, hour, minute)
    except ValueError:
        return None
    if dt > reference:
        try:
            dt = datetime.datetime(reference.year - 1, month, day, hour, minute)
        except ValueError:
            return None
    return dt


def read_lines(path):
    try:
        with open(path, 'r', encoding='utf-8', errors='replace') as fh:
            return fh.read().splitlines()
    except OSError:
        return []


def where_from_summary(root):
    # Worktree path named by the '- WHERE:' block of COMPACT-SUMMARY.md
    # (first such line plus continuations until the next '- ' or '## '
    # line, whitespace collapsed); None when absent.
    block = []
    started = False
    for line in read_lines(os.path.join(root, 'COMPACT-SUMMARY.md')):
        if not started:
            if line.lstrip().startswith('- WHERE:'):
                block.append(line)
                started = True
        else:
            head = line.lstrip()
            if head.startswith('- ') or head.startswith('## '):
                break
            block.append(line)
    if not block:
        return None
    text = ' '.join(' '.join(b.split()) for b in block)
    cuts = []
    for marker in (MARKER_FWD, MARKER_BWD):
        idx = text.find(marker)
        if idx >= 0:
            cuts.append(idx + len(marker))
    if not cuts:
        return None
    rest = text[min(cuts):]
    named = ''
    for ch in rest:
        if ch == ' ' or ch == '(':
            break
        named += ch
    return named


def gpu_lines(booking_path):
    # Lines after line 1 that are not blank and not a bare stamp.
    booked = []
    for line in read_lines(booking_path)[1:]:
        stripped = line.strip()
        if not stripped or BARE_STAMP_RE.match(stripped):
            continue
        booked.append('GPU BOOKED: ' + stripped)
    if not booked:
        return ['GPU FREE']
    return booked


def parse_table(lines):
    # First pipe row is the header; separator rows skipped; rest are rows.
    header = None
    rows = []
    for line in lines:
        if not line.lstrip().startswith('|'):
            continue
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if header is None:
            header = [c.lower() for c in cells]
            continue
        if cells and all(re.match(r'^:?-+:?$', c) for c in cells):
            continue
        row = {}
        for i, key in enumerate(header):
            row[key] = cells[i] if i < len(cells) else ''
        rows.append(row)
    return header, rows


def track_lines(root, now, quiet_hours):
    header, rows = parse_table(read_lines(os.path.join(root, 'TRACKS.md')))
    if header is None:
        return []
    out = []
    for row in rows:
        track = row.get('track', '')
        state = row.get('state', '').upper()
        if state == 'PAUSED':
            out.append('PAUSED ' + track + ': ' + row.get('waiting on', '').strip())
        elif state == 'ACTIVE':
            last = row.get('last step', '').strip()
            dt = parse_stamp(last, now)
            if dt is None:
                out.append('TRACK ' + track + ' BAD STAMP ' + last)
                continue
            hours = (now - dt).total_seconds() / 3600.0
            if hours > quiet_hours:
                out.append('QUIET ' + track + ' ' + '%.1f' % hours +
                           ' h: next = ' + row.get('next step', '').strip() +
                           ' | waiting on ' + row.get('waiting on', '').strip())
            else:
                out.append('TRACK ' + track + ' ok')
        # DONE rows are never printed.
    return out


def review_lines(root):
    out = []
    prompt_dir = os.path.join(root, 'reviews')
    prompts = sorted(glob.glob(os.path.join(prompt_dir, '*-review-prompt.txt')))
    for prompt in prompts:
        base, ext = os.path.splitext(prompt)
        if base.endswith('-prompt'):
            review = base[:-len('-prompt')] + ext
        else:
            review = base + ext
        ran = False
        if os.path.exists(review):
            try:
                ran = os.path.getmtime(review) >= os.path.getmtime(prompt)
            except OSError:
                ran = False
        if not ran:
            out.append('REVIEW NOT RUN: ' + os.path.relpath(prompt, root))
    return out


def check(root, now, quiet_hours, booking_path):
    # Build the preflight block; returns list of output lines.
    out = []
    warnings = 0
    rc, top = run_git(['rev-parse', '--show-toplevel'], root)
    is_repo = rc == 0 and bool(top)
    if is_repo:
        brc, branch = run_git(['rev-parse', '--abbrev-ref', 'HEAD'], root)
        if brc != 0 or not branch:
            branch = 'HEAD'
        out.append('WHERE ' + top + ' ' + branch)
        named = where_from_summary(root)
        if named is not None and last_part(named) != last_part(top):
            out.append('WHERE MISMATCH: NOW names ' + last_part(named) +
                       ', you are in ' + last_part(top))
            warnings += 1
    else:
        out.append('WHERE not a git checkout')
    out.extend(gpu_lines(booking_path))
    for line in track_lines(root, now, quiet_hours):
        out.append(line)
        if line.startswith('QUIET ') or 'BAD STAMP' in line:
            warnings += 1
    pending = review_lines(root)
    out.extend(pending)
    warnings += len(pending)
    if is_repo:
        src, status = run_git(['status', '--porcelain'], root)
        if src == 0:
            count = len([ln for ln in status.splitlines() if ln.strip()])
            out.append('UNCOMMITTED ' + str(count) + ' files')
        else:
            out.append('UNCOMMITTED ?')
    else:
        out.append('UNCOMMITTED ?')
    out.append('PREFLIGHT ' + str(warnings) + ' warnings')
    return out


def default_root():
    rc, top = run_git(['rev-parse', '--show-toplevel'], os.getcwd())
    if rc == 0 and top:
        return top
    return os.getcwd()


def selftest():
    # F9: build a real git fixture in a temp folder and verify the checks.
    sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gpu"))
    import kin_tmp; kin_tmp.use(in_repo=True)
    tmp = tempfile.mkdtemp(prefix='pf-selftest-')
    if run_git(['init'], tmp)[0] != 0:
        print('PREFLIGHT SELFTEST FAIL: git init failed')
        return 1
    with open(os.path.join(tmp, 'COMPACT-SUMMARY.md'), 'w',
              encoding='utf-8') as fh:
        fh.write('# Compact summary\n'
                 '- WHERE: in .claude/worktrees/other-tree (branch x)\n'
                 '- WHAT: fixture\n')
    now = datetime.datetime.now() - datetime.timedelta(minutes=2)
    quiet = now - datetime.timedelta(hours=5)
    fresh = now - datetime.timedelta(hours=1)
    with open(os.path.join(tmp, 'TRACKS.md'), 'w', encoding='utf-8') as fh:
        fh.write('| track | state | last step | next step | waiting on |\n'
                 '|---|---|---|---|---|\n'
                 '| alpha | ACTIVE | ' + fmt_stamp(quiet) +
                 ' - old work | do alpha | nobody |\n'
                 '| beta | ACTIVE | ' + fmt_stamp(fresh) +
                 ' - new work | do beta | nobody |\n')
    booking = os.path.join(tmp, 'GPU-BOOKING.md')
    with open(booking, 'w', encoding='utf-8') as fh:
        fh.write('# GPU booking\n' + fmt_stamp(now) + '\none booked line\n')
    os.makedirs(os.path.join(tmp, 'reviews'), exist_ok=True)
    with open(os.path.join(tmp, 'reviews', 'x-review-prompt.txt'), 'w',
              encoding='utf-8') as fh:
        fh.write('Please review x.\n')
    lines = check(tmp, now, 3.0, booking)
    mismatch = len([ln for ln in lines if ln.startswith('WHERE MISMATCH')])
    quiet_n = len([ln for ln in lines if ln.startswith('QUIET ')])
    ok_n = len([ln for ln in lines if ln.startswith('TRACK ') and ln.endswith(' ok')])
    booked = len([ln for ln in lines if ln.startswith('GPU BOOKED')])
    review = len([ln for ln in lines if ln.startswith('REVIEW NOT RUN')])
    last = lines[-1] if lines else ''
    if (mismatch == 1 and quiet_n == 1 and ok_n == 1 and booked == 1 and
            review == 1 and last == 'PREFLIGHT 3 warnings'):
        print('PREFLIGHT SELFTEST OK')
        return 0
    print('PREFLIGHT SELFTEST FAIL: mismatch=%d quiet=%d ok=%d booked=%d '
          'review=%d last=%s' % (mismatch, quiet_n, ok_n, booked, review, last))
    for ln in lines:
        print('  ' + ln)
    return 1


def main(argv=None):
    parser = argparse.ArgumentParser(
        description='Preflight status block (informational; always exits 0).')
    parser.add_argument('--quiet-hours', type=float, default=3.0)
    parser.add_argument('--now', default=None,
                        help='fixed now, format MM/DD h:mm AM')
    parser.add_argument('--root', default=None,
                        help='repo root (default: git toplevel of cwd)')
    parser.add_argument('--booking', default=DEFAULT_BOOKING)
    parser.add_argument('--selftest', action='store_true',
                        help='build a fixture repo and verify the checks')
    args = parser.parse_args(argv)
    if args.selftest:
        return selftest()
    now = datetime.datetime.now()
    if args.now:
        parsed = parse_stamp(args.now, now)
        if parsed is not None:
            now = parsed
    root = args.root if args.root else default_root()
    try:
        lines = check(root, now, args.quiet_hours, args.booking)
    except Exception as exc:
        lines = ['PREFLIGHT ERROR ' + type(exc).__name__ + ': ' + str(exc)]
    for line in lines:
        print(line)
    return 0


if __name__ == '__main__':
    sys.exit(main())