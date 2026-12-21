# brief_fix.py - fixes the MECHANICAL brief_lint problems in a brief, then
# runs brief_lint.py (next to this file) as the final word.
#
# WHAT TO CHANGE FOR YOUR PROJECT
# - ASCII_MAP: non-ASCII characters that get replaced, with their ASCII
#   equivalents (16 code points).
# - END_LINES: (needle, line) pairs. A line is appended at the end of the
#   brief only when the needle is absent from the whole brief.
# - TOOL_RULES: (pattern, replacement) pairs for tool names a lean worker
#   cannot use. Whole words only, tried in this order, case-sensitive.
# Copy this file into your project folder and adapt the constants above;
# the logic below is generic. Plain ASCII, Python 3, standard library only.

import argparse
import os
import re
import subprocess
import sys
import tempfile

# Non-ASCII character -> ASCII replacement (16 entries).
ASCII_MAP = dict([
    (chr(0x00B7), '.'),
    (chr(0x2018), "'"),
    (chr(0x2019), "'"),
    (chr(0x201C), '"'),
    (chr(0x201D), '"'),
    (chr(0x2013), '-'),
    (chr(0x2014), '-'),
    (chr(0x2212), '-'),
    (chr(0x2192), '->'),
    (chr(0x2190), '<-'),
    (chr(0x2264), '<='),
    (chr(0x2265), '>='),
    (chr(0x00D7), 'x'),
    (chr(0x2026), '...'),
    (chr(0x00A0), ' '),
    (chr(0x2248), '~'),
])

END_LINES = [
    ('SPEC PROBLEM',
     'If a spec rule cannot be true, stop after 3 tries and reply SPEC PROBLEM: one line.'),
    ('Reply AS SOON AS',
     'Reply AS SOON AS the test command passes: one line.'),
]

TOOL_RULES = [
    ('the Write tool', 'cat > in Bash'),
    ('Write tool', 'cat > in Bash'),
    ('the Grep tool', 'grep -n in Bash'),
    ('Grep', 'grep -n in Bash'),
    ('the Glob tool', 'ls in Bash'),
    ('Glob', 'ls in Bash'),
]

EDIT_START = re.compile(r'^=== EDIT \d+ \(.+?\) ===\s*$')
CMD_PREFIX = 'The ONLY command you may run is exactly:'


def read_brief(path):
    """Read as bytes; remember CRLF; return (has_crlf, lines, protected, count)."""
    with open(path, 'rb') as f:
        data = f.read()
    has_crlf = b'\r\n' in data
    text = data.decode('utf-8-sig').replace('\r\n', '\n')
    lines = text.split('\n')
    protected = [False] * len(lines)
    blocks = 0
    in_block = False
    for i, line in enumerate(lines):
        if EDIT_START.match(line):
            blocks += 1
            in_block = True
            protected[i] = True
        elif line.startswith(CMD_PREFIX):
            protected[i] = True
        elif in_block:
            if line.startswith('==='):
                in_block = False
            else:
                protected[i] = True
    return has_crlf, lines, protected, blocks


def fix_nonascii(lines, protected):
    """Rule a: replace mapped characters on unprotected lines; report the rest."""
    n = 0
    left = []
    for i, line in enumerate(lines):
        out = []
        col = 0
        for ch in line:
            col += 1
            if ord(ch) > 127:
                if ch in ASCII_MAP and not protected[i]:
                    out.append(ASCII_MAP[ch])
                    n += 1
                else:
                    out.append(ch)
                    left.append('LEFT nonascii: line %d col %d U+%04X' % (i + 1, col, ord(ch)))
            else:
                out.append(ch)
        lines[i] = ''.join(out)
    return n, left


def fix_braces(lines, protected):
    """Rule b: every left brace directly followed by a double quote gets a space."""
    n = 0
    src = chr(123) + '"'
    dst = chr(123) + ' "'
    for i, line in enumerate(lines):
        if protected[i]:
            continue
        c = line.count(src)
        if c:
            lines[i] = line.replace(src, dst)
            n += c
    return n


def fix_tools(lines, protected):
    """Rule c: whole-word tool names, in order, case-sensitive."""
    n = 0
    for i in range(len(lines)):
        if protected[i]:
            continue
        for pat, rep in TOOL_RULES:
            lines[i], k = re.subn(r'\b' + re.escape(pat) + r'\b', rep, lines[i])
            n += k
    return n


def fix_endlines(text, testcmd):
    """Rule d: append END_LINES (in order), then the test command line."""
    additions = []
    for needle, line in END_LINES:
        if needle not in text:
            additions.append(line)
    if testcmd is not None:
        added_line = 'The ONLY command you may run is exactly:  ' + testcmd
        if testcmd not in text:
            additions.append(added_line)
    added = 0
    for line in additions:
        if not text.endswith('\n'):
            text += '\n'
        text += line + '\n'
        added += 1
    return text, added


def main():
    parser = argparse.ArgumentParser(
        description='Fix mechanical brief_lint problems, then run brief_lint.')
    parser.add_argument('BRIEF')
    parser.add_argument('--model', default='unknown')
    parser.add_argument('--testcmd', default=None)
    parser.add_argument('--workdir', default=None)
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--no-lint', action='store_true')
    args = parser.parse_args()

    has_crlf, lines, protected, blocks = read_brief(args.BRIEF)
    if blocks:
        print('SKIP edit blocks: %d' % blocks)

    n_nonascii, lefts = fix_nonascii(lines, protected)
    n_braces = fix_braces(lines, protected)
    n_tools = fix_tools(lines, protected)
    text = '\n'.join(lines)
    text, n_endlines = fix_endlines(text, args.testcmd)

    for name, n in (('nonascii', n_nonascii), ('braces', n_braces),
                    ('tools', n_tools), ('endlines', n_endlines)):
        if n > 0:
            print('FIX %s: %d' % (name, n))
    for line in lefts:
        print(line)
    total = n_nonascii + n_braces + n_tools + n_endlines
    if total > 0:
        print('FIXED %d changes' % total)
        if not args.dry_run:
            joiner = '\r\n' if has_crlf else '\n'
            with open(args.BRIEF, 'wb') as f:
                f.write(text.replace('\n', joiner).encode('utf-8'))
    else:
        print('NO FIXES')

    if args.no_lint:
        sys.exit(0)
    lint_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'brief_lint.py')
    target = args.BRIEF
    tmp = None
    if args.dry_run:
        fd, tmp = tempfile.mkstemp(suffix='.txt')
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            f.write(text)
        target = tmp
    try:
        cmd = [sys.executable, '-B', lint_path, target, '--model', args.model]
        if args.testcmd is not None:
            cmd += ['--testcmd', args.testcmd]
        if args.workdir is not None:
            cmd += ['--workdir', args.workdir]
        r = subprocess.run(cmd, capture_output=True)
        sys.stdout.write(r.stdout.decode('utf-8', 'replace'))
        sys.stdout.flush()
        sys.exit(r.returncode)
    finally:
        if tmp is not None and os.path.exists(tmp):
            os.remove(tmp)


if __name__ == '__main__':
    main()
