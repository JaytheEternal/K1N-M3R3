import argparse
import os
import re
import sys


def check_braces(text):
    problems = []
    lines = text.split('\n')
    for i, line in enumerate(lines, 1):
        if '{"' in line:
            problems.append(('ERROR', 'braces',
                "line %d: '{' followed by '\" (Qwen's tools cannot write it; put a space after the brace)" % i))
    return problems


def check_nonascii(text):
    problems = []
    lines = text.split('\n')
    for i, line in enumerate(lines, 1):
        for j, ch in enumerate(line, 1):
            if ord(ch) > 127:
                problems.append(('ERROR', 'nonascii',
                    'line %d col %d U+%04X' % (i, j, ord(ch))))
    return problems


def check_size(text, model):
    problems = []
    words = len(text.split())
    if '128k' in model:
        warn_limit = 2400
        err_limit = 4000
    elif '64k' in model:
        warn_limit = 1200
        err_limit = 2000
    else:
        warn_limit = 600
        err_limit = 1000
    if words > err_limit:
        problems.append(('ERROR', 'size',
            '%d words is too long for %s (limit %d): split the job into parts' % (words, model, err_limit)))
    elif words > warn_limit:
        problems.append(('WARN', 'size',
            '%d words is near the limit for %s (warn above %d)' % (words, model, warn_limit)))
    return problems


def check_testcmd(text, testcmd):
    problems = []
    if testcmd is not None and testcmd not in text:
        problems.append(('ERROR', 'testcmd',
            "the test command '%s' is not in the brief" % testcmd))
    return problems


def check_ending(text):
    problems = []
    if 'Reply AS SOON AS' not in text:
        problems.append(('WARN', 'ending',
            "no 'Reply AS SOON AS ...' line (workers keep thinking after the test passes)"))
    return problems


def check_specproblem(text):
    problems = []
    if 'SPEC PROBLEM' not in text:
        problems.append(('ERROR', 'specproblem',
            "no 'SPEC PROBLEM' exit line (add: If a spec rule cannot be true, stop after "
            "3 tries and reply SPEC PROBLEM: one line)"))
    return problems


def check_tools(text):
    problems = []
    found = []
    for name in ('Write tool', 'Grep', 'Glob'):
        # whole words only: 'GlobeParams' is not the Glob tool
        if re.search(r'\b' + re.escape(name) + r'\b', text):
            found.append(name)
    if found:
        problems.append(('WARN', 'tools',
            'mentions %s: lean workers have Read, Edit and Bash only' % ', '.join(found)))
    return problems


def check_edit(text, workdir):
    problems = []
    pat = re.compile(r'^=== EDIT (\d+) \((.+?)\) ===\s*$')
    lines = text.split('\n')
    blocks = []
    i = 0
    while i < len(lines):
        m = pat.match(lines[i])
        if not m:
            i += 1
            continue
        num = int(m.group(1))
        name = m.group(2)
        j = i + 1
        old_idx = None
        new_idx = None
        while j < len(lines) and not lines[j].startswith('==='):
            if old_idx is None and lines[j] == 'OLD:':
                old_idx = j
            elif old_idx is not None and new_idx is None and lines[j] == 'NEW:':
                new_idx = j
            j += 1
        blocks.append((num, name, old_idx, new_idx, j))
        i = j
    if not blocks:
        return problems
    if workdir is None:
        problems.append(('WARN', 'edit', 'no --workdir given: EDIT blocks not checked'))
        return problems
    contents = {}
    for num, name, old_idx, new_idx, end in blocks:
        path = os.path.join(workdir, name)
        if name not in contents:
            if not os.path.isfile(path):
                problems.append(('ERROR', 'edit',
                    'EDIT %d: file %s not found in %s' % (num, name, workdir)))
                continue
            with open(path, 'r', encoding='utf-8') as f:
                contents[name] = f.read().replace('\r\n', '\n')
        if old_idx is None or new_idx is None:
            problems.append(('ERROR', 'edit', 'EDIT %d: no OLD:/NEW: lines' % num))
            continue
        old_text = '\n'.join(lines[old_idx + 1:new_idx])
        new_lines = lines[new_idx + 1:end]
        while new_lines and new_lines[-1] == '':
            new_lines.pop()
        new_text = '\n'.join(new_lines)
        if old_text == '':
            count = 0
        else:
            count = contents[name].count(old_text)
        if count == 0:
            problems.append(('ERROR', 'edit',
                'EDIT %d (%s): OLD text not found' % (num, name)))
            continue
        if count > 1:
            problems.append(('ERROR', 'edit',
                'EDIT %d (%s): OLD text found %d times (must be exactly 1)' % (num, name, count)))
            continue
        contents[name] = contents[name].replace(old_text, new_text, 1)
    return problems


def check_heredoc(text):
    problems = []
    # only a real write of a .ps1 file (cat > x.ps1 / cat >> x.ps1), not a brief that merely names both
    if re.search(r'cat >>?\s*\S+\.ps1\b', text):
        problems.append(('ERROR', 'heredoc',
            'PowerShell (.ps1) written with a cat > heredoc: Bash refuses PowerShell braces; add the code with the Edit tool at a marker line'))
    return problems


def check_paths(text):
    problems = []
    seen = set()
    # (?<![A-Za-z]) = a real drive letter, so the 'p:' of 'http://' is not taken for a path
    for match in re.findall(r"(?<![A-Za-z])[A-Za-z]:[\\/][^\s'\"<>|]*", text):
        path = match.rstrip('.,;:)')
        if '...' in path or '<' in path:
            continue
        if path in seen:
            continue
        seen.add(path)
        if not os.path.exists(path):
            problems.append(('ERROR', 'path', '%s does not exist' % path))
    return problems


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('BRIEF')
    parser.add_argument('--model', default='unknown')
    parser.add_argument('--testcmd', default=None)
    parser.add_argument('--workdir', default=None)
    args = parser.parse_args()

    with open(args.BRIEF, 'r', encoding='utf-8') as f:
        text = f.read()

    problems = []
    problems.extend(check_braces(text))
    problems.extend(check_nonascii(text))
    problems.extend(check_size(text, args.model))
    problems.extend(check_testcmd(text, args.testcmd))
    problems.extend(check_ending(text))
    problems.extend(check_specproblem(text))
    problems.extend(check_tools(text))

    problems.extend(check_edit(text, args.workdir))
    problems.extend(check_heredoc(text))
    problems.extend(check_paths(text))

    errors = sum(1 for level, _, _ in problems if level == 'ERROR')
    warnings = sum(1 for level, _, _ in problems if level == 'WARN')

    for level, rule, msg in problems:
        print('%s %s: %s' % (level, rule, msg))

    if errors == 0:
        print('BRIEF LINT OK (%d warnings)' % warnings)
        sys.exit(0)
    else:
        print('BRIEF LINT FAIL (%d errors, %d warnings)' % (errors, warnings))
        sys.exit(1)


if __name__ == '__main__':
    main()
