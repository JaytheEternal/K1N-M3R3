#!/usr/bin/env python3
"""Proof for tools/watch_file.py. Every check can fail. Runs in ~20 s.

  python -B tools/test_watch_file.py              # tests tools/watch_file.py
  WATCH_SCRIPT=path python -B tools/test_watch_file.py   # tests another copy (planted-bug runs)
"""
import os
import subprocess
import sys
import tempfile
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gpu"))
import kin_tmp; kin_tmp.use()
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.environ.get('WATCH_SCRIPT') or os.path.join(HERE, 'watch_file.py')
FAST = ['--interval', '0.1', '--stable', '0.8']
fails = []


def run(args, timeout=30):
    t = time.monotonic()
    p = subprocess.run([sys.executable, '-B', SCRIPT] + args, capture_output=True, text=True, timeout=timeout)
    return p.returncode, p.stdout + p.stderr, time.monotonic() - t


def check(name, ok, detail=''):
    print('%s %s%s' % ('PASS' if ok else 'FAIL', name, ('  [' + detail.strip().replace('\n', ' | ') + ']') if not ok else ''))
    if not ok:
        fails.append(name)


def later(delay, fn):
    th = threading.Thread(target=lambda: (time.sleep(delay), fn()))
    th.start()
    return th


def write(path, text, mode='w'):
    with open(path, mode, encoding='utf-8') as f:
        f.write(text)


with tempfile.TemporaryDirectory() as d:
    pat = os.path.join(d, 'ans_*.md')

    # 1 nothing appears -> TIMEOUT, exit 2, and it really waited
    code, out, dt = run([pat, '--timeout', '1.5'] + FAST)
    check('1 timeout exit 2', code == 2 and 'TIMEOUT' in out and dt >= 1.4, out)

    # 2 an empty file is not an answer (min-bytes 1)
    write(os.path.join(d, 'ans_empty.md'), '')
    code, out, _ = run([pat, '--timeout', '1.5'] + FAST)
    check('2 empty file ignored', code == 2 and 'FOUND' not in out, out)
    os.remove(os.path.join(d, 'ans_empty.md'))

    # 3 a file created mid-watch is found, by full path, with its size
    f3 = os.path.join(d, 'ans_03.md')
    th = later(0.5, lambda: write(f3, 'hello\n'))
    code, out, dt = run([pat, '--timeout', '10'] + FAST)
    th.join()
    check('3 new file found', code == 0 and ('FOUND %s %d' % (os.path.abspath(f3), os.path.getsize(f3))) in out, out)
    check('3b waited for stable time', dt >= 1.2, 'dt=%.2f' % dt)

    # 4 --new-only ignores a file that was already there and unchanged
    code, out, _ = run([pat, '--timeout', '1.5', '--new-only'] + FAST)
    check('4 old file ignored with --new-only', code == 2 and 'FOUND' not in out, out)

    # 5 ...but without --new-only the old file counts
    code, out, _ = run([pat, '--timeout', '5'] + FAST)
    check('5 old file found without --new-only', code == 0 and 'FOUND' in out, out)

    # 6 --new-only notices a CHANGED old file
    th = later(0.5, lambda: write(f3, 'more\n', 'a'))
    code, out, _ = run([pat, '--timeout', '10', '--new-only'] + FAST)
    th.join()
    check('6 changed old file found with --new-only', code == 0 and 'FOUND' in out, out)
    os.remove(f3)

    # 7 a file still being written is NOT reported until it stops growing
    f7 = os.path.join(d, 'ans_07.md')
    done = {}

    def grow():
        for _ in range(8):
            write(f7, 'x' * 100 + '\n', 'a')
            time.sleep(0.3)
        done['t'] = time.monotonic()
    th = threading.Thread(target=grow)
    t_start = time.monotonic()
    th.start()
    code, out, _ = run([pat, '--timeout', '15'] + FAST)
    t_end = time.monotonic()
    th.join()
    final = os.path.getsize(f7)
    check('7 growing file reported only when complete', code == 0 and ('FOUND %s %d' % (os.path.abspath(f7), final)) in out
          and t_end >= done['t'], out + ' final=%d' % final)
    os.remove(f7)

    # 8 --move-to moves the file, content intact
    src_dir, dst_dir = os.path.join(d, 'main'), os.path.join(d, 'wt')
    os.makedirs(src_dir)
    f8 = os.path.join(src_dir, 'ans_08.md')
    write(f8, 'answer eight\n')
    code, out, _ = run([os.path.join(src_dir, '*.md'), '--timeout', '5', '--move-to', dst_dir] + FAST)
    moved = os.path.join(dst_dir, 'ans_08.md')
    ok8 = code == 0 and 'MOVED' in out and not os.path.exists(f8) and os.path.exists(moved)
    check('8 moved into target folder', ok8 and open(moved, encoding='utf-8').read() == 'answer eight\n', out)

    # 9 --move-to never overwrites: target exists -> exit 3, both files untouched
    write(f8, 'new text\n')
    code, out, _ = run([os.path.join(src_dir, '*.md'), '--timeout', '5', '--move-to', dst_dir] + FAST)
    check('9 move refused when target exists', code == 3 and 'MOVE-REFUSED' in out and os.path.exists(f8)
          and open(moved, encoding='utf-8').read() == 'answer eight\n' and open(f8, encoding='utf-8').read() == 'new text\n', out)

    # 10 a file already inside the target folder is found and left in place
    code, out, _ = run([os.path.join(dst_dir, '*.md'), '--timeout', '5', '--move-to', dst_dir] + FAST)
    check('10 file already in target stays', code == 0 and 'MOVED' not in out and os.path.exists(moved), out)

    # 11 usage errors -> exit 64
    code, out, _ = run([])
    check('11 no pattern -> 64', code == 64, out)
    code, out, _ = run([pat, '--interval', '0'])
    check('11b bad interval -> 64', code == 64, out)
    code, out, _ = run(['--consult', 'x3'])
    check('11c bad consult -> 64', code == 64, out)

# 12 --consult watches BOTH checkouts' reviews/, new-only, moves into this checkout
code, out, _ = run(['--consult', '3', '--print-plan'])
repo = os.path.dirname(os.path.dirname(os.path.abspath(SCRIPT)))
wt_pat = os.path.join(repo, 'reviews', '03-*answer*.md')
lines = out.splitlines()
check('12 consult watches this checkout', ('WATCH ' + wt_pat) in lines, out)
main_root = subprocess.run(['git', 'rev-parse', '--path-format=absolute', '--git-common-dir'], cwd=repo,
                           capture_output=True, text=True).stdout.strip()
main_root = os.path.dirname(main_root)
if os.path.normcase(os.path.abspath(main_root)) != os.path.normcase(repo):
    check('12b consult watches the main checkout', ('WATCH ' + os.path.join(main_root, 'reviews', '03-*answer*.md')) in lines, out)
check('12c consult = new-only + move into this checkout', 'new_only=True' in out
      and ('move_to=' + os.path.join(repo, 'reviews')) in out, out)

print('WATCH_FILE TEST: %s (%d failed)' % ('OK' if not fails else 'FAILED', len(fails)))
sys.exit(1 if fails else 0)
