#!/usr/bin/env python3
"""CPU-only self-test for tools/agy/watch_inbox.py. Every check can fail."""
import os
import subprocess
import sys
import tempfile
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "gpu"))
import kin_tmp; kin_tmp.use()
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, 'watch_inbox.py')
FAST = ['--allow-fast', '--interval', '0.1', '--stable', '0.6']
fails = []


def run(args, timeout=20):
    t = time.monotonic()
    p = subprocess.run([sys.executable, '-B', SCRIPT] + args, capture_output=True, text=True, timeout=timeout)
    return p.returncode, p.stdout + p.stderr, time.monotonic() - t


def check(name, ok, detail=''):
    tag = 'PASS' if ok else 'FAIL'
    info = ('  [' + detail.strip().replace('\n', ' | ') + ']') if not ok else ''
    print('%s %s%s' % (tag, name, info))
    if not ok:
        fails.append(name)


def later(delay, fn):
    th = threading.Thread(target=lambda: (time.sleep(delay), fn()))
    th.start()
    return th


def write(path, text, mode='w'):
    with open(path, mode, encoding='utf-8') as f:
        f.write(text)


# 1. Default plan resolves mail/inbox with >= 30s interval and >= 10s stable
code, out, _ = run(['--print-plan'])
expected_suffix = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'mail', 'inbox')
check(
    '1 default plan',
    code == 0 and expected_suffix in out and 'stable=10 ' in out and 'interval=30 ' in out,
    out,
)

# 2. Enforces interval >= 30 without --allow-fast
code, out, _ = run(['--interval', '5', '--print-plan'])
check('2 rejects interval < 30 without --allow-fast', code == 64, out)

with tempfile.TemporaryDirectory() as d:
    done_dir = os.path.join(d, 'done')
    os.makedirs(done_dir)

    # 3. Missing inbox fails cleanly with exit 64
    code, out, _ = run(['--inbox', os.path.join(d, 'missing')] + FAST)
    check('3 missing inbox exit 64', code == 64, out)

    # 3b. Missing inbox with --print-plan exits 0 and prints WATCH plan
    code, out, _ = run(['--inbox', os.path.join(d, 'missing'), '--print-plan'])
    check('3b missing inbox --print-plan exit 0', code == 0 and 'WATCH ' in out, out)

    # 4. Ignores non-.md files, empty .md files, and files inside done/
    write(os.path.join(d, 'notes.txt'), 'not a brief\n')
    write(os.path.join(d, '001-empty.md'), '')
    write(os.path.join(done_dir, '000-old.md'), 'already done\n')
    code, out, dt = run(['--inbox', d, '--timeout', '1.0'] + FAST)
    check('4 ignores txt, empty md, and done/; times out exit 2', code == 2 and 'TIMEOUT' in out and dt >= 0.9, out)
    os.remove(os.path.join(d, '001-empty.md'))

    # 5. Detects new *.md only after it stops growing
    brief = os.path.join(d, '001-brief.md')

    def grow():
        for _ in range(5):
            write(brief, 'line\n', 'a')
            time.sleep(0.25)

    th = threading.Thread(target=grow)
    th.start()
    code, out, dt = run(['--inbox', d, '--timeout', '10'] + FAST)
    th.join()
    expected = 'FOUND %s %d' % (os.path.abspath(brief), os.path.getsize(brief))
    check('5 waits until growing file settles', code == 0 and expected in out and dt >= 1.5, out)

    # 6. --new-only ignores pre-existing unchanged brief, catches a new one
    code, out, _ = run(['--inbox', d, '--new-only', '--timeout', '1.0'] + FAST)
    check('6 new-only ignores existing file', code == 2 and 'TIMEOUT' in out, out)

    brief2 = os.path.join(d, '002-brief.md')
    th = later(0.3, lambda: write(brief2, 'second brief\n'))
    code, out, _ = run(['--inbox', d, '--new-only', '--timeout', '10'] + FAST)
    th.join()
    expected2 = 'FOUND %s %d' % (os.path.abspath(brief2), os.path.getsize(brief2))
    check('6b new-only catches newly added brief', code == 0 and expected2 in out, out)

print('WATCH_INBOX TEST: %s (%d failed)' % ('OK' if not fails else 'FAILED', len(fails)))
sys.exit(1 if fails else 0)
