# brief_make.py - writes a brief with ALL the boilerplate; Claude writes only the task part.
#
# WHAT TO CHANGE FOR YOUR PROJECT
# - PREFIX: your project's job prefix, used in every header line (e.g. 'BOT' for DeadLeagueBot).
# - The header, footer and tail lines below are the exact SPEC T1.1 lines; do not change
#   their wording without the Owner. Placeholders <PREFIX> <NAME> <FILES> <FILE> <CMD> <OK>
#   are filled from the command line at run time.
# Copy this file into your project folder and adapt only the constants above.
# Plain ASCII files. Python 3, standard library only. No network.

import argparse
import os
import re
import subprocess
import sys

PREFIX = 'SIM'

# ---8<--- code header (exact SPEC T1.1 lines; each list item is ONE output line)
CODE_HEADER = [
    '<PREFIX> code job <NAME>. Edit ONLY these files in this folder: <FILES>. Do not edit any other file.',
    'They work today. Make exactly the CHANGES below; change nothing else. Read the parts you change first. The SPEC wins over anything else.',
]

# ---8<--- proof header
PROOF_HEADER = [
    '<PREFIX> proof job <NAME>. Write ONE new file, <FILE>, in this folder. Do not edit any other file.',
    'If the code disagrees with the SPEC, the SPEC wins: keep the check, report the mismatch. Never weaken a check.',
    'Do not open ANY code file: everything you need is in this brief. Plan and write ONE part at a time, starting with part 1 right away.',
]

# ---8<--- code footer
CODE_FOOTER = [
    'HOW TO WORK: change the files with the Edit tool, one small edit per change. Never write '
    + chr(123) + ' and ' + chr(34) + ' next to each other.',
]

# ---8<--- proof footer
PROOF_FOOTER = [
    'HOW TO WORK: write the file in parts: NEVER more than 150 lines in one command. First part '
    "cat > <FILE> <<'EOF' , next parts cat >> <FILE> <<'EOF' . Never write "
    + chr(123) + ' and ' + chr(34) + ' together. No backslashes in the file.',
]

# ---8<--- both, after the code or proof footer
TAIL = [
    'The ONLY command you may run is exactly:  <CMD>',
    'Done = it prints <OK>. Rerunning an unchanged test is not a try.',
    'If a spec rule cannot be true, stop after 3 tries and reply SPEC PROBLEM: one line.',
    'Reply AS SOON AS it prints <OK>: one line.',
]


def parse_args():
    parser = argparse.ArgumentParser(
        description='Write a brief with ALL the boilerplate; Claude writes only the task part.')
    parser.add_argument('--job', required=True, help='job name, fills <NAME>')
    parser.add_argument('--kind', required=True, choices=['code', 'proof'])
    parser.add_argument('--files', required=True, nargs='+',
                        help='file names to edit (code) or the one new file (proof)')
    parser.add_argument('--test-cmd', dest='test_cmd', required=True, help='the exact test command')
    parser.add_argument('--ok', required=True, help='the exact OK line the test prints')
    parser.add_argument('--task', required=True, help='file with the task text')
    parser.add_argument('--out', required=True, help='brief file to write')
    parser.add_argument('--freeze', nargs='*', default=[],
                        help='test files that are FROZEN (do not edit them)')
    parser.add_argument('--interface', default=None, help='interface table file to include')
    parser.add_argument('--model', default=None, help='model alias passed on to brief_fix')
    parser.add_argument('--workdir', default=None, help='work dir passed on to brief_fix')
    return parser.parse_args()


def fail(text):
    """T1.0: one ERROR line, exit 2, --out NOT written."""
    print('ERROR ' + text)
    sys.exit(2)


# B2: proof task lines that say edit/change/fix/replace (whole words) without a
# negator on the line get a warning. T16: any negator on the line suppresses it.
EDIT_WORDS = ('edit', 'change', 'fix', 'replace')
NEGATORS = ("don't", 'not', 'never', 'no', 'do not')


def check_words_task(task_lines):
    """B2/T16: print one WARN line per offending proof task line; count them."""
    k = 0
    for i, line in enumerate(task_lines):
        low = line.lower()
        hit = re.search(r'\b(edit|change|fix|replace)\b', low)
        negated = re.search(r"\b(not|never|no|don't|do not)\b", low)
        if hit and not negated:
            k += 1
            print('WARN kind proof but task line ' + str(i + 1) + ' says: '
                  + line[:100])
    if k > 0:
        print('WARN ' + str(k) + ' edit words in a proof task')


def check_args(args):
    """T1.0 argument checks; each problem -> one ERROR line, exit 2."""
    if not os.path.exists(args.task):
        fail('TASKFILE not found: ' + args.task)
    if args.kind == 'proof' and len(args.files) > 1:
        fail('proof job takes exactly one file, got ' + str(len(args.files))
             + ': ' + ', '.join(args.files))
    if args.kind == 'proof' and not args.files[0].endswith('.py'):
        fail('proof file name must end with .py: ' + args.files[0])
    # B1/T19: a proof writes ONE NEW file; refuse if it already exists.
    # T19: missing --workdir is not an error; look in the current folder then.
    if args.kind == 'proof':
        folder = args.workdir if args.workdir is not None else '.'
        target = os.path.join(folder, args.files[0])
        if os.path.exists(target):
            fail('--kind proof writes ONE NEW file, but ' + args.files[0]
                 + ' already exists in ' + folder
                 + '. To change an existing proof use --kind code --files '
                 + args.files[0] + ' and a task line: open ONLY '
                 + args.files[0] + '.')
    for path in args.freeze:
        if not os.path.exists(path):
            fail('--freeze path does not exist: ' + path)
    if args.interface is not None and not os.path.exists(args.interface):
        fail('--interface file does not exist: ' + args.interface)


def read_lines(path):
    """Read a text file and return its lines (newline normalized to LF)."""
    with open(path, 'r', encoding='utf-8', newline=None) as f:
        text = f.read()
    return text.split('\n')


def strip_trailing_blank(lines):
    """Remove trailing lines that hold nothing but whitespace."""
    out = list(lines)
    while out and out[-1].strip() == '':
        out.pop()
    return out


def fill(line, mapping):
    """Replace <PREFIX> <NAME> <FILES> <FILE> <CMD> <OK> in one boilerplate line."""
    for key, value in mapping.items():
        line = line.replace('<' + key + '>', value)
    return line


def build_brief(args, task_lines):
    """T1.1: the whole brief as text; lines joined with newline, ends with one newline."""
    mapping = dict([
        ('PREFIX', PREFIX),
        ('NAME', args.job),
        ('FILES', ', '.join(args.files)),
        ('FILE', args.files[0]),
        ('CMD', args.test_cmd),
        ('OK', args.ok),
    ])
    header = CODE_HEADER if args.kind == 'code' else PROOF_HEADER
    lines = [fill(line, mapping) for line in header]
    lines.append('')
    lines.extend(task_lines)
    lines.append('')
    if args.interface is not None:
        lines.append('INTERFACE TABLE:')
        lines.extend(strip_trailing_blank(read_lines(args.interface)))
        lines.append('')
    if args.freeze:
        frozen = ', '.join(path.replace(chr(92), '/') for path in args.freeze)
        lines.append('These test files are FROZEN (do not edit them): ' + frozen)
    footer = CODE_FOOTER if args.kind == 'code' else PROOF_FOOTER
    for line in footer:
        lines.append(fill(line, mapping))
    for line in TAIL:
        lines.append(fill(line, mapping))
    return '\n'.join(lines) + '\n'


def run_brief_fix(args):
    """T1.2: run brief_fix.py on the brief; print its output; exit with its exit code."""
    fix_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'brief_fix.py')
    cmd = [sys.executable, '-B', fix_path, args.out, '--testcmd', args.test_cmd]
    if args.model is not None:
        cmd += ['--model', args.model]
    if args.workdir is not None:
        cmd += ['--workdir', args.workdir]
    r = subprocess.run(cmd, capture_output=True)
    sys.stdout.write(r.stdout.decode('utf-8', 'replace'))
    sys.stdout.flush()
    sys.exit(r.returncode)


def main():
    args = parse_args()
    check_args(args)
    task_lines = strip_trailing_blank(read_lines(args.task))
    if not task_lines:
        fail('TASKFILE is empty after removing trailing whitespace: ' + args.task)
    text = build_brief(args, task_lines)
    out_dir = os.path.dirname(os.path.abspath(args.out))
    if out_dir and not os.path.isdir(out_dir):
        os.makedirs(out_dir)
    with open(args.out, 'w', encoding='utf-8', newline='') as f:
        f.write(text)
    if args.kind == 'proof':
        check_words_task(task_lines)
    run_brief_fix(args)


if __name__ == '__main__':
    main()
