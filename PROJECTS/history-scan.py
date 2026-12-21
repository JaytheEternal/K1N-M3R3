# PROJECTS helper (Claude, 12/21): scan EVERY blob in git history (all refs) for secrets, emails, personal
# paths, the PC name, chat/session ids and usage readings. Read-only. Use: python -B PROJECTS/history-scan.py .
import subprocess, re, sys, collections, os
repo = sys.argv[1]
objs = subprocess.run(['git','-C',repo,'rev-list','--all','--objects'],capture_output=True,text=True).stdout.splitlines()
paths = {}
for l in objs:
    p = l.split(' ',1)
    if len(p)==2: paths.setdefault(p[0],p[1])
pats = {
 'aws_key': r'AKIA[0-9A-Z]{16}',
 'gh_token': r'gh[pousr]_[A-Za-z0-9]{30,}',
 'openai/anthropic key': r'sk-(ant-)?[A-Za-z0-9_\-]{20,}',
 'google_api': r'AIza[0-9A-Za-z_\-]{35}',
 'private_key': r'-----BEGIN [A-Z ]*PRIVATE KEY',
 'slack': r'xox[baprs]-[A-Za-z0-9-]{10,}',
 'hf_token': r'hf_[A-Za-z0-9]{30,}',
 'generic_secret': r'(?i)(api[_-]?key|secret|token|password)\s*[:=]\s*["\'][^"\'\s]{12,}',
 'email': r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}',
 'win_home': r'(?i)C:[\\/]+Users[\\/]+[A-Za-z0-9_.-]+',
 'd_drive': r'(?i)\bD:[\\/]+[A-Za-z]',
 'pc_name': os.environ.get('KINMERE_PC_NAME', r'(?!x)x'),
 'claude_ids': r'(cmsg_|chan_|session_|user_)[0-9A-Za-z]{16,}',
 'claude_url': r'claude\.ai/[^\s)]*',
 'usage': r'(?i)(5-hour|five-hour|weekly) (usage|limit)|\b\d{1,3}% (of )?(weekly|5h|5-hour)',
}
pats = {k:re.compile(v) for k,v in pats.items()}
hits = collections.defaultdict(lambda: collections.Counter())
files = collections.defaultdict(set)
p = subprocess.Popen(['git','-C',repo,'cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
for sha,path in paths.items():
    p.stdin.write((sha+'\n').encode()); p.stdin.flush()
    hdr = p.stdout.readline().split()
    if len(hdr)<3: continue
    typ,size = hdr[1].decode(), int(hdr[2])
    data = p.stdout.read(size); p.stdout.read(1)
    if typ!='blob' or b'\x00' in data[:8000]: continue
    t = data.decode('utf-8','replace')
    for k,r in pats.items():
        for m in r.findall(t) if r.groups==0 else [x.group(0) for x in r.finditer(t)]:
            hits[k][m]+=1; files[k].add(path)
for k in pats:
    if hits[k]:
        print(f'== {k}: {sum(hits[k].values())} hits in {len(files[k])} files')
        for m,c in hits[k].most_common(12): print('   ',c, m[:90])
        print('    files e.g.:', sorted(files[k])[:8])
