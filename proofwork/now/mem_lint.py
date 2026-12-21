import argparse
import os
import re
import subprocess
import sys
import tempfile

REL_RE = re.compile(r'(?<![\w/.:-])((?:[A-Za-z0-9_-]+/)+[A-Za-z0-9_.-]+\.(?:py|md|txt|csv|ps1|wgsl|json|mp4|png))')
ABS_RE = re.compile(r"""(?<!\w)([A-Za-z]:[\/][^\s"'`<>|,;()*]+?\.(?:py|md|txt|csv|ps1|wgsl|json|mp4|png))(?!\w)""")
LINK_RE = re.compile(r'\]\(([^)]+\.md)\)')
TOKEN_RE = re.compile(r'(?<![0-9A-Za-z])[0-9a-f]{7,40}(?![0-9A-Za-z])')
KEYS = ('name', 'description', 'type')


def read_text(path):
    with open(path, 'rb') as fh:
        data = fh.read()
    text = data.decode('utf-8', errors='replace')
    if text.startswith(chr(0xFEFF)):
        text = text[1:]
    return text


def write_file(path, text):
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write(text)


def check_pointers(name, text, root, also, findings):
    for i, line in enumerate(text.splitlines()):
        for m in REL_RE.finditer(line):
            ok = False
            for d in [root] + list(also):
                if os.path.exists(os.path.join(d, m.group(1))):
                    ok = True
                    break
            if not ok:
                findings.append('POINTER ' + name + ':' + str(i + 1) + ' missing ' + m.group(1))
        for m in ABS_RE.finditer(line):
            if not os.path.exists(m.group(1)):
                findings.append('POINTER ' + name + ':' + str(i + 1) + ' missing ' + m.group(1))


def check_size(name, path, kb_max, findings):
    size = os.path.getsize(path)
    kb = size / 1024.0
    if kb > kb_max:
        findings.append('SIZE ' + name + ' ' + format(kb, '.1f') + ' KB > ' + str(kb_max) + ' KB')


def check_status(name, text, status_max, findings):
    count = 0
    for line in text.splitlines():
        if line.startswith('- STATUS '):
            count += 1
    if count > status_max:
        findings.append('STATUS ' + name + ' ' + str(count) + ' STATUS lines > ' + str(status_max))


def check_memory(memfolder, findings):
    if not os.path.isdir(memfolder):
        return
    index = os.path.join(memfolder, 'MEMORY.md')
    if not os.path.isfile(index):
        findings.append('INDEX missing MEMORY.md')
        return
    text = read_text(index)
    targets = []
    for m in re.finditer(r'\]\(([^)]+\.md)\)', text):
        targets.append(m.group(1))
    for target in targets:
        if not os.path.exists(os.path.join(memfolder, target)):
            findings.append('INDEX missing ' + target)
    listed = set(targets)
    entries = []
    for entry in os.listdir(memfolder):
        if entry.endswith('.md') and entry != 'MEMORY.md' and os.path.isfile(os.path.join(memfolder, entry)):
            entries.append(entry)
    entries.sort()
    for entry in entries:
        if entry not in listed:
            findings.append('INDEX unlisted ' + entry)
        body = read_text(os.path.join(memfolder, entry))
        lines = body.splitlines()
        block = None
        if lines and lines[0].strip() == '---':
            for j in range(1, len(lines)):
                if lines[j].strip() == '---':
                    block = lines[1:j]
                    break
        keys = list(KEYS)
        if block is None:
            for key in keys:
                findings.append('FRONT ' + entry + ' missing ' + key)
        else:
            for key in keys:
                found = False
                for line in block:
                    stripped = line.strip()
                    if stripped.startswith(key + ':'):
                        found = True
                        break
                if not found:
                    findings.append('FRONT ' + entry + ' missing ' + key)


def git_run(folder, args):
    try:
        proc = subprocess.run(['git', '-C', folder] + args,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except OSError:
        return '', 1
    out = proc.stdout.decode('utf-8', errors='replace')
    return out, proc.returncode


def now_check(root, name):
    path = os.path.join(root, name)
    if not os.path.exists(path):
        return ['NOW ' + name + ' missing']
    lines = read_text(path).splitlines()
    start = None
    for i, line in enumerate(lines):
        if line.startswith('## 1.'):
            start = i + 1
            break
    if start is None:
        return ['NOW ' + name + ' has no section 1']
    out, code = git_run(root, ['rev-parse', '--verify', 'HEAD'])
    if code != 0:
        return ['NOW ' + name + ' no git HEAD in root']
    section = []
    for line in lines[start:]:
        if line.startswith('## '):
            break
        section.append(line)
    body = chr(10).join(section)
    tokens = []
    seen = set()
    for m in TOKEN_RE.finditer(body):
        tok = m.group(0)
        if tok not in seen:
            seen.add(tok)
            tokens.append(tok)
    best = None
    bestdist = None
    for tok in tokens:
        out, code = git_run(root, ['merge-base', '--is-ancestor', tok, 'HEAD'])
        if code != 0:
            continue
        out2, code2 = git_run(root, ['rev-list', '--count', tok + '..HEAD'])
        if code2 != 0:
            continue
        try:
            dist = int(out2.strip())
        except ValueError:
            continue
        if bestdist is None or dist < bestdist:
            bestdist = dist
            best = tok
    if best is None:
        return ['NOW ' + name + ' names no commit of HEAD history']
    out3, code3 = git_run(root, ['diff', '--name-only', '--relative', best, 'HEAD'])
    if code3 != 0:
        out3 = ''
    others = []
    for line in out3.splitlines():
        if not line:
            continue
        if ('/' not in line and line.endswith('.md')) or line.startswith('archive/'):
            continue
        others.append(line)
    if not others:
        return []
    return ['NOW ' + name + ' stale: ' + str(len(others)) + ' files changed since ' + best +
            ' outside memory, first ' + others[0]]


def lint(root, memfolder, also, live, kb_max, status_max, now=False):
    findings = []
    names = []
    for entry in os.listdir(root):
        full = os.path.join(root, entry)
        if entry.endswith('.md') and os.path.isfile(full):
            names.append(entry)
    names.sort()
    for name in names:
        path = os.path.join(root, name)
        check_size(name, path, kb_max, findings)
        text = read_text(path)
        check_status(name, text, status_max, findings)
        if name in live:
            check_pointers(name, text, root, also, findings)
    if memfolder is not None:
        check_memory(memfolder, findings)
    if now and live:
        findings.extend(now_check(root, live[0]))
    return findings


NL = chr(10)


def selftest():
    root1 = tempfile.mkdtemp()
    os.mkdir(os.path.join(root1, 'notes'))
    write_file(os.path.join(root1, 'notes', 'guide.md'), '# guide' + NL)
    write_file(os.path.join(root1, 'big.md'), 'x' * 50000)
    write_file(os.path.join(root1, 'status.md'), '- STATUS a' + NL + '- STATUS b' + NL + '- STATUS c' + NL + '- STATUS d' + NL)
    write_file(os.path.join(root1, 'COMPACT-SUMMARY.md'), 'see notes/guide.md and deep/missing/file.py' + NL + 'run C:/tmp/none.py now' + NL)

    membad = tempfile.mkdtemp()
    write_file(os.path.join(membad, 'MEMORY.md'), '# Index' + NL + '- [ok](ok.md)' + NL + '- [gone](gone.md)' + NL + '- [mk](missing-key.md)' + NL)
    fm = '---' + NL + 'name: n' + NL + 'description: d' + NL + 'type: t' + NL + '---' + NL + 'body' + NL
    write_file(os.path.join(membad, 'ok.md'), fm)
    write_file(os.path.join(membad, 'extra.md'), fm)
    write_file(os.path.join(membad, 'missing-key.md'), '---' + NL + 'name: mk' + NL + 'description: mk' + NL + '---' + NL + 'body' + NL)

    memmiss = tempfile.mkdtemp()
    memgood = tempfile.mkdtemp()
    write_file(os.path.join(memgood, 'MEMORY.md'), '# I' + NL + '- [n](n.md)' + NL)
    write_file(os.path.join(memgood, 'n.md'), fm)

    root2 = tempfile.mkdtemp()
    write_file(os.path.join(root2, 'small.md'), 'hi' + NL)

    got = []
    got.extend(lint(root1, membad, [], ['COMPACT-SUMMARY.md'], 40, 3))
    got.extend(lint(root2, memmiss, [], [], 40, 3))
    got.extend(lint(root2, memgood, [], [], 40, 3))
    got.sort()
    expected = [
        'FRONT missing-key.md missing type',
        'INDEX missing MEMORY.md',
        'INDEX missing gone.md',
        'INDEX unlisted extra.md',
        'POINTER COMPACT-SUMMARY.md:1 missing deep/missing/file.py',
        'POINTER COMPACT-SUMMARY.md:2 missing C:/tmp/none.py',
        'SIZE big.md 48.8 KB > 40 KB',
        'STATUS status.md 4 STATUS lines > 3',
    ]
    if got != expected:
        print('MEMORY LINT SELFTEST FAIL ' + repr(got) + ' != ' + repr(expected))
        return 1
    print('MEMORY LINT SELFTEST OK')
    return 0


def main(argv):
    parser = argparse.ArgumentParser()
    parser.add_argument('--root')
    parser.add_argument('--memory')
    parser.add_argument('--also', action='append')
    parser.add_argument('--live', default='COMPACT-SUMMARY.md')
    parser.add_argument('--kb-max', type=int, default=40)
    parser.add_argument('--status-max', type=int, default=3)
    parser.add_argument('--now-check', action='store_true')
    parser.add_argument('--selftest', action='store_true')
    args = parser.parse_args(argv)
    if args.selftest:
        return selftest()
    if not args.root:
        print('MEMORY LINT FAIL no root given')
        return 1
    if not os.path.isdir(args.root):
        print('MEMORY LINT FAIL root does not exist')
        return 1
    if args.memory is not None and not os.path.isdir(args.memory):
        print('MEMORY LINT FAIL memory folder does not exist')
        return 1
    if args.also is None:
        args.also = []
    live = []
    for item in args.live.split(','):
        item = item.strip()
        if item:
            live.append(item)
    findings = lint(args.root, args.memory, args.also, live, args.kb_max, args.status_max, args.now_check)
    findings.sort()
    for line in findings:
        print(line)
    print('MEMORY LINT: ' + str(len(findings)) + ' findings')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
