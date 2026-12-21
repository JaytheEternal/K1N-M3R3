"""code_lint: report clutter in a Python project. Read-only: it never edits."""
import ast
import os
import re
import sys
import tempfile

SKIP_DIRS = ('__pycache__', '.git', 'saves', 'proofwork', 'archive')
COPY_RE = re.compile(r'^(.+)\.([A-Z][A-Z0-9]*)\.py$')


def scan_files(root):
    rows = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in sorted(dirnames) if d not in SKIP_DIRS]
        for name in sorted(filenames):
            if name.endswith('.py'):
                full = os.path.join(dirpath, name)
                rel = os.path.relpath(full, root).replace(os.sep, '/')
                rows.append((full, rel))
    rows.sort()
    return rows


def load(root):
    entries = []
    for full, rel in scan_files(root):
        with open(full, 'r', encoding='utf-8', errors='replace') as handle:
            text = handle.read()
        entries.append((full, rel, text))
    return entries


def parse_all(entries):
    trees = []
    for entry in entries:
        tree = None
        error = None
        try:
            tree = ast.parse(entry[2])
        except SyntaxError as err:
            error = str(err.msg).splitlines()[0]
        trees.append((tree, error))
    return trees


def all_names(tree):
    names = []
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        if not isinstance(node.value, ast.List):
            continue
        for target in node.targets:
            if isinstance(target, ast.Name) and target.id == '__all__':
                for item in node.value.elts:
                    if isinstance(item, ast.Constant) and isinstance(item.value, str):
                        names.append(item.value)
    return names


def names_used(tree):
    used = set(all_names(tree))
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            used.add(node.id)
    return used


def import_bindings(tree):
    rows = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name == '*':
                    continue
                if alias.asname:
                    name = alias.asname
                else:
                    name = alias.name.split('.')[0]
                rows.append((node.lineno, name))
        elif isinstance(node, ast.ImportFrom):
            for alias in node.names:
                if alias.name == '*':
                    continue
                if alias.asname:
                    name = alias.asname
                else:
                    name = alias.name
                rows.append((node.lineno, name))
    return rows


def dead_rows(tree):
    rows = []
    for node in tree.body:
        kinds = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
        if isinstance(node, kinds) and node.name != 'main':
            label = 'class' if isinstance(node, ast.ClassDef) else 'def'
            rows.append((node.lineno, node.name, label))
    return rows


def word_count(name, texts):
    pattern = re.compile(r'\b' + re.escape(name) + r'\b')
    total = 0
    for text in texts:
        total += len(pattern.findall(text))
    return total


def run_checks(root):
    entries = load(root)
    texts = [entry[2] for entry in entries]
    rows = []
    for entry in entries:
        rel = entry[1]
        match = COPY_RE.match(rel.split('/')[-1])
        if match:
            folder = rel.split('/')[:-1]
            base = match.group(1) + '.py'
            target = '/'.join(folder + [base]) if folder else base
            note = ' (of ' + target + ')' if os.path.exists(os.path.join(root, *folder, base)) else ' (no base)'
            rows.append(('COPY', rel, 0, 'COPY ' + rel + note))
    for entry, pair in zip(entries, parse_all(entries)):
        rel = entry[1]
        tree = pair[0]
        if pair[1] is not None:
            rows.append(('PARSE', rel, 0, 'PARSE ' + rel + ' ' + pair[1]))
            continue
        if rel.split('/')[-1] != '__init__.py':
            used = names_used(tree)
            for line, name in import_bindings(tree):
                if name not in used:
                    rows.append(('IMPORT', rel, line, 'IMPORT ' + rel + ':' + str(line) + ' unused ' + name))
        for line, name, label in dead_rows(tree):
            if word_count(name, texts) == 1:
                rows.append(('DEAD', rel, line, 'DEAD ' + rel + ':' + str(line) + ' ' + label + ' ' + name))
    rows.sort(key=lambda row: (row[0], row[1], row[2]))
    return [row[3] for row in rows]


def report(lines):
    for line in lines:
        print(line)
    print('CODE LINT: ' + str(len(lines)) + ' findings')


def write(folder, name, text):
    full = os.path.join(folder, name)
    parent = os.path.dirname(full)
    if parent and not os.path.isdir(parent):
        os.makedirs(parent)
    with open(full, 'w', encoding='utf-8', errors='replace') as handle:
        handle.write(text)


A_SOURCE = '''import os
import json
import sys


def used_fn():
    return os.getcwd()
'''

B_SOURCE = '''def dead_fn():
    return 0


class DeadClass:
    pass
'''

C_SOURCE = '''import a
a.used_fn()
'''

W_SOURCE = '''# base file
'''

CC1_SOURCE = '''import re
'''

TG_SOURCE = '''# leftover copy without a base
'''

LOWER_SOURCE = '''# lowercase tag is not a copy
'''

BROKEN_SOURCE = '''def f(:
'''

SAVES_SOURCE = '''import os


def gone_fn():
    pass
'''

JUNK_SOURCE = '''import sys


def junk_fn():
    pass
'''


EXPECTED = '''COPY test_globe.TW.py (no base)
COPY world_cpu.CC1.py (of world_cpu.py)
DEAD b.py:1 def dead_fn
DEAD b.py:5 class DeadClass
IMPORT a.py:2 unused json
IMPORT a.py:3 unused sys
IMPORT world_cpu.CC1.py:1 unused re
PARSE broken.py invalid syntax'''.splitlines()


def build_selftest():
    root = tempfile.mkdtemp()
    write(root, 'a.py', A_SOURCE)
    write(root, 'b.py', B_SOURCE)
    write(root, 'c.py', C_SOURCE)
    write(root, 'world_cpu.py', W_SOURCE)
    write(root, 'world_cpu.CC1.py', CC1_SOURCE)
    write(root, 'test_globe.TW.py', TG_SOURCE)
    write(root, 'x.v2.py', LOWER_SOURCE)
    write(root, 'broken.py', BROKEN_SOURCE)
    write(root, 'saves/old.py', SAVES_SOURCE)
    write(root, '__pycache__/junk.py', JUNK_SOURCE)
    return root


def diff_message(got, want):
    for index in range(max(len(got), len(want))):
        left = got[index] if index < len(got) else '<none>'
        right = want[index] if index < len(want) else '<none>'
        if left != right:
            return 'line ' + str(index + 1) + ' got ' + left + ' want ' + right
    return 'line count ' + str(len(got)) + ' want ' + str(len(want))


def selftest():
    got = run_checks(build_selftest())
    if got == EXPECTED:
        return True, ''
    return False, diff_message(got, EXPECTED)


def main(argv):
    if len(argv) > 1 and argv[1] == '--selftest':
        ok, message = selftest()
        if ok:
            print('CODE LINT SELFTEST OK')
            return 0
        print('CODE LINT SELFTEST FAIL ' + message)
        return 1
    if len(argv) < 2 or argv[1] != '--root' or len(argv) < 3:
        print('CODE LINT FAIL usage: --root FOLDER or --selftest')
        return 1
    root = argv[2]
    if not os.path.isdir(root):
        print('CODE LINT FAIL not a folder: ' + root)
        return 1
    report(run_checks(root))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
