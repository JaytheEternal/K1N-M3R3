"""Planted bugs for tools/watch_file.py: each mutant must make tools/test_watch_file.py fail."""
import os, subprocess, sys
src = open('tools/watch_file.py', encoding='utf-8').read()
M = [
 ('stable time ignored', 'elif now - prev[1] >= stable:', 'elif now - prev[1] >= 0:'),
 ('new-only ignored', 'if new_only and start_stat.get(p) == st:', 'if False and start_stat.get(p) == st:'),
 ('move overwrites', 'if os.path.exists(dst):', 'if False:'),
 ('timeout exits 0', 'return EXIT_TIMEOUT', 'return EXIT_FOUND'),
 ('empty files count', 'st[0] < min_bytes', 'st[0] < 0'),
 ('main checkout dropped', "pats.append(os.path.join(main, 'reviews'", "pats.append(os.path.join(REPO, 'reviews'"),
 ('consult not new-only', '        new_only = True', '        new_only = new_only'),
 ('same-folder move refused', 'if os.path.normcase(os.path.dirname(os.path.abspath(src))) == os.path.normcase(dest_dir):', 'if False:'),
 ('usage error exits 0', 'return EXIT_USAGE if e.code else 0', 'return 0'),
 ('growth not reset', 'if prev is None or prev[0] != st:', 'if prev is None:'),
]
mut = 'tools/_watch_mut.py'
caught = 0
try:
    for name, old, new in M:
        assert src.count(old) == 1, name
        open(mut, 'w', encoding='utf-8', newline='\n').write(src.replace(old, new))
        r = subprocess.run([sys.executable, '-B', 'tools/test_watch_file.py'], capture_output=True, text=True,
                           env=dict(os.environ, WATCH_SCRIPT=os.path.abspath(mut)), timeout=120)
        failed = [l for l in r.stdout.splitlines() if l.startswith('FAIL')]
        ok = r.returncode != 0 and failed
        caught += bool(ok)
        print('%s %-26s %s' % ('CAUGHT' if ok else 'MISSED', name, failed[0][:70] if failed else ''))
finally:
    if os.path.exists(mut): os.remove(mut)
print('PLANTED: %d/%d caught' % (caught, len(M)))
