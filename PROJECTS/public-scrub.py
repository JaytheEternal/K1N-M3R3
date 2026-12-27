# PROJECTS helper (Claude, 12/21): replace machine-specific paths, PC name, account ids and AI-plan usage
# readings with the neutral labels listed in README.md ("Neutral labels in the notes"). Science text is untouched.
# Dry run:  python -B PROJECTS/public-scrub.py            (scans every tracked file; prints counts per rule)
# Apply:    python -B PROJECTS/public-scrub.py --apply
# Check:    python -B PROJECTS/public-scrub.py --check   (exit 1 on any hit; used by git-hooks/pre-push)
# Or pass a file holding one path per line as the first argument. Run it before every public release.
import re, sys, collections, os
apply = '--apply' in sys.argv
args = [a for a in sys.argv[1:] if not a.startswith('--')]
if args:
    files = [l.strip() for l in open(args[0], encoding='utf-8') if l.strip()]
else:
    import subprocess
    files = subprocess.run(['git', 'ls-files'], capture_output=True, text=True).stdout.splitlines()
P = r'[\\/]+'
# Machine-specific rules (paths, user and PC names, ids) live in the gitignored PROJECTS/public-scrub.local.py
# (RULES = [(name, compiled regex, replacement), ...]) so this public script names none of them.
import importlib.util
_lp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "public-scrub.local.py")
LOCAL = []
if os.path.isfile(_lp):
    _s = importlib.util.spec_from_file_location("scrub_local", _lp); _m = importlib.util.module_from_spec(_s)
    _s.loader.exec_module(_m); LOCAL = _m.RULES
else:
    print("NOTE: no public-scrub.local.py; generic rules only")
# Two fixed interface numbers of Windows (IDXGIFactory1, IDXGIAdapter3), the same on every PC; gpu/memory_need.py needs
# them to read the free graphics memory. Allowed by the Owner on 12/27. Every other ID is still caught.
WINDOWS_IDS = r'(?:770aae78-f26f-4dba-a829-253c83d1b387|645967a4-1392-4310-a798-8053ce3e93fd)\b'
rules = LOCAL + [
 ('repo-dots', re.compile(r'D:/\.\.\./Kinmere'), '<KINMERE>'),
 ('d-new',     re.compile(r'\bD:/NEW'), '<DRIVE>/NEW'),
 ('lan-ip',    re.compile(r'\b192\.168\.\d{1,3}\.\d{1,3}\b'), '<LAN-IP>'),
 ('claude-url',re.compile(r'claude\.ai/(chat|code|project|share)/[^\s)<>\]"\']+'), r'claude.ai/\1/<ID>'),
 ('uuid',      re.compile(r'\b(?!' + WINDOWS_IDS + r')[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b'), '<ID>'),
 ('trunc-id',  re.compile(r'\bc5fefdd7\.\.\.'), '<ID>'),
 ('claude-ids',re.compile(r'\b(cmsg|chan|session|user)_[0-9A-Za-z]{16,}'), r'\1_<ID>'),
 ('usage-a',   re.compile(r'(?i)((?:5-hour|five-hour|\b5h|weekly)\b[^%\n]{0,28}?)\d+(?:\.\d+)? ?%'), r'\1<n>%'),
 ('usage-b',   re.compile(r'(?i)\b\d+(?:\.\d+)? ?%(\s+(?:of\s+)?(?:a\s+|the\s+)?(?:weekly|5-hour|five-hour)\b)'), r'<n>%\1'),
]
cnt = collections.Counter(); touched = 0; hit_files = []
for f in files:
    if not os.path.isfile(f): continue
    b = open(f,'rb').read()
    if b'\x00' in b[:8000]: continue
    try: t = b.decode('utf-8'); enc = 'utf-8'
    except UnicodeDecodeError: t = b.decode('latin-1'); enc = 'latin-1'
    o = t
    for name, r, rep in rules:
        for _ in range(4):  # usage rules may need repeats on one line
            t, n = r.subn(rep, t); cnt[name]+=n
            if n == 0 or not name.startswith('usage'): break
    if t != o:
        touched += 1; hit_files.append(f)
        if apply: open(f,'wb').write(t.encode(enc))
for k,v in cnt.items():
    if v: print(f'{k:14s}{v}')
print('files touched', touched, 'APPLIED' if apply else 'DRY RUN')
if '--check' in sys.argv and touched and not apply:
    print('PUBLIC SCRUB CHECK FAILED - run: python -B PROJECTS/public-scrub.py --apply, commit, push again:')
    for f in hit_files: print('  ', f)
    sys.exit(1)
