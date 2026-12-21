# test_check.py - narrows Claude's read of a worker-written TEST file before approval
# (SPEC SHARED-TOOLS v2, section T3; design: DeadLeagueBot window 12/12).
# It cannot judge expected VALUES; it lists them so Claude reads only those.
#
# WHAT TO CHANGE FOR YOUR PROJECT
# - RUN_DEFAULT: the command that runs a test file; the test placeholder stands for
#   the test path.
# - CHECK_FUNCS: helper names that count as 'the test checks something'.
# - NET_MODULES: modules whose CALLS are listed as INFO network (bare imports are normal).
# - PLACEHOLDER_RE: string constants matching this are a look-flag (may be a real value,
#   e.g. a K/D/A column title; Claude decides while reading).
# - PART_RE: one PARTS line, e.g. P1. ... , M2. ... , S1a. ...
# - The part-id letters and spec file names below are the ones of this project.
# Plain ASCII files. Python 3, standard library only. No network of its own: check g
# only ADDS a local guard (sitecustomize.py in a temp folder on PYTHONPATH).

import argparse
import ast
import copy
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

RUN_DEFAULT = 'python -B {test}'
CHECK_FUNCS = ('check', 'expect')
NET_MODULES = ('requests', 'urllib', 'http.client', 'socket')
PLACEHOLDER_RE = r'TODO|FIXME|^\.\.\.$|<[A-Za-z_ ]+>|^[A-Z](/[A-Z])+$'
PART_RE = r'^([A-Z][A-Z0-9]*\d[a-z]?)\.\s'

SKIP_DIRS = ('.git', '.claude', '__pycache__', 'node_modules')
FORCED_PREFIX = '_tc_forced_'
NET_CALL_TAILS = ('urlopen', 'create_connection', 'HTTPConnection', 'HTTPSConnection')


class ToolError(Exception):
    pass


def parse_args():
    p = argparse.ArgumentParser(description='Narrow Claude read of a TEST file before approval.')
    p.add_argument('--test', required=True, help='the worker-written test file')
    p.add_argument('--spec', required=True, help='the spec file (SPEC-TEMPLATE.md format)')
    p.add_argument('--old-dir', dest='old_dir', default=None, help='folder with the OLD code')
    p.add_argument('--run', default=RUN_DEFAULT, help='run command; the test placeholder stands for the test path')
    p.add_argument('--timeout', type=float, default=200.0, help='seconds per run')
    p.add_argument('--approve', action='store_true', help='record approval in a hashes file')
    p.add_argument('--hashes', default=None, help='hashes file for --approve (only together)')
    return p.parse_args()


def read_spec(path):
    # Returns (text, parts, names): parts = [(id, is_new)] under '## PARTS' up to the
    # next '## ' line; names = every '.'-piece of column 2 of the '## INTERFACE TABLE'
    # rows (header row and the '|---' row skipped).
    with open(path, 'r', encoding='utf-8') as f:
        text = f.read()
    parts = []
    names = set()
    in_parts = False
    in_table = False
    for raw in text.split('\n'):
        line = raw.strip()
        if line.startswith('## '):
            head = line[3:].strip()
            in_parts = head == 'PARTS'
            in_table = head == 'INTERFACE TABLE'
            continue
        if in_parts and line:
            m = re.match(PART_RE, line)
            if m:
                parts.append((m.group(1), '(exists)' not in line))
        elif in_table and line.startswith('|'):
            cells = [c.strip() for c in line.strip('|').split('|')]
            if cells and all(c and set(c) <= set('-: ') for c in cells):
                continue  # the '|---' separator row
            if len(cells) >= 2 and cells[1] and cells[1] != 'name':
                for piece in cells[1].split('.'):
                    if piece:
                        names.add(piece)
    return text, parts, names


NET_GUARD_SRC = '''import sys
import socket

def _tc_loopback(h):
    h = str(h)
    return h.startswith('127.') or h == '::1' or h == 'localhost'

def _tc_guard(address):
    try:
        host = address[0]
    except Exception:
        return
    if host is None or _tc_loopback(host):
        return
    host = str(host)
    print('TC-NET ' + host, file=sys.stderr)
    raise RuntimeError('test_check: real network to ' + host)

_orig_socket_connect = socket.socket.connect

def _tc_socket_connect(self, address, *args, **kwargs):
    _tc_guard(address)
    return _orig_socket_connect(self, address, *args, **kwargs)

socket.socket.connect = _tc_socket_connect

_orig_create_connection = socket.create_connection

def _tc_create_connection(address, *args, **kwargs):
    _tc_guard(address)
    return _orig_create_connection(address, *args, **kwargs)

socket.create_connection = _tc_create_connection
'''


def make_net_guard_dir():
    d = tempfile.mkdtemp(prefix='tc_net_')
    with open(os.path.join(d, 'sitecustomize.py'), 'w', encoding='utf-8') as f:
        f.write(NET_GUARD_SRC)
    return d


class RunResult:
    def __init__(self, code, out, err):
        self.code = code
        self.out = out
        self.err = err


def run_cmd(cmd_template, test_path, cwd, timeout, guard_dir, net_lines):
    # Runs the command with the test placeholder replaced, cwd, timeout, and (for g)
    # the PYTHONPATH guard folder first. TC-NET lines on any stream are collected.
    env = dict(os.environ)
    if guard_dir:
        old = env.get('PYTHONPATH', '')
        env['PYTHONPATH'] = guard_dir + (os.pathsep + old if old else '')
    cmd = cmd_template.replace('{test}', '"' + test_path + '"')
    try:
        proc = subprocess.run(cmd, shell=True, cwd=cwd, timeout=timeout,
                              env=env, capture_output=True, text=True)
        code, out, err = proc.returncode, proc.stdout, proc.stderr
    except subprocess.TimeoutExpired as exc:
        code = 124
        out = exc.stdout.decode('utf-8', 'replace') if isinstance(exc.stdout, bytes) else (exc.stdout or '')
        err = exc.stderr.decode('utf-8', 'replace') if isinstance(exc.stderr, bytes) else (exc.stderr or '')
        err = err + '\ntest_check: run timed out after ' + str(timeout) + ' s'
    except OSError as exc:
        code = 127
        out, err = '', 'test_check: ' + str(exc)
    for line in (err + '\n' + out).split('\n'):
        if line.startswith('TC-NET'):
            net_lines.append(line.strip())
    return RunResult(code, out or '', err or '')


class Ctx:
    def __init__(self, args, parts, interface_names, spec_text):
        self.args = args
        self.parts = parts
        self.interface_names = interface_names
        self.spec_text = spec_text
        self.test_path = os.path.abspath(args.test)
        self.flags = 0
        self.guard = make_net_guard_dir()
        self.net_lines = []

    def ok(self, check):
        print('PASS ' + check)

    def flag(self, check, detail):
        print('FLAG ' + check + ': ' + detail)
        self.flags += 1

    def skip(self, check, reason):
        print('SKIP ' + check + ': ' + reason)

    def close(self):
        if self.guard:
            shutil.rmtree(self.guard, ignore_errors=True)


def iter_nodes(node):
    # AST nodes in source order (depth first, pre).
    yield node
    for child in ast.iter_child_nodes(node):
        for sub in iter_nodes(child):
            yield sub


def dotted_name(func):
    # 'a.b.c' for func = a.b.c; '' for other shapes.
    parts = []
    node = func
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
        parts.reverse()
        return '.'.join(parts)
    return ''


def static_exit_state(tree):
    # 'other' when the file has a sys.exit(X) or raise SystemExit(X) with X neither
    # the constant 0 nor missing; 'zero' or 'missing' otherwise.
    state = 'missing'
    for node in iter_nodes(tree):
        arg = None
        found = False
        if isinstance(node, ast.Call) and dotted_name(node.func) == 'sys.exit':
            found = True
            arg = node.args[0] if node.args else None
        elif isinstance(node, ast.Raise) and node.exc is not None:
            exc = node.exc
            if isinstance(exc, ast.Call) and dotted_name(exc.func) == 'SystemExit':
                found = True
                arg = exc.args[0] if exc.args else None
        if found:
            if isinstance(arg, ast.Constant) and arg.value == 0:
                state = 'zero'
            else:
                state = 'other'
    return state


def make_forced_copy(tree, test_path):
    # Copies the test next to it as _tc_forced_<name> with 'raise AssertionError'
    # as the FIRST statement (after its docstring, if any) of the first test_*
    # function. Returns the copy path, or None when there is no test_* function.
    tree = copy.deepcopy(tree)
    first = None
    for node in iter_nodes(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith('test_'):
            first = node
            break
    if first is None:
        return None
    stmt = ast.parse("raise AssertionError('test_check forced')").body[0]
    body = first.body
    if (body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant)
            and isinstance(body[0].value.value, str)):
        first.body = body[:1] + [stmt] + body[1:]
    else:
        first.body = [stmt] + body
    folder = os.path.dirname(os.path.abspath(test_path))
    copy_path = os.path.join(folder, FORCED_PREFIX + os.path.basename(test_path))
    with open(copy_path, 'w', encoding='utf-8') as f:
        f.write(ast.unparse(tree))
    return copy_path


def remove_if_exists(path):
    if path and os.path.exists(path):
        try:
            os.remove(path)
        except OSError:
            pass


def test_functions(tree):
    # [(name, lineno, docstring_or_empty)] for every function named test_* (any depth).
    out = []
    for node in iter_nodes(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith('test_'):
            doc = ast.get_docstring(node) or ''
            out.append((node.name, node.lineno, doc))
    return out


def check_failexit(tree, test_path, args, ctx):
    if static_exit_state(tree) != 'other':
        ctx.flag('failexit', 'no non-zero exit in the file')
        return
    if not test_functions(tree):
        ctx.ok('failexit')  # static passed and there is no test function to force
        return
    copy_path = make_forced_copy(tree, test_path)
    try:
        folder = os.path.dirname(os.path.abspath(test_path))
        res = run_cmd(args.run, copy_path, folder, args.timeout, ctx.guard, ctx.net_lines)
        good = res.code != 0
    finally:
        remove_if_exists(copy_path)  # always, also on error
    if good:
        ctx.ok('failexit')
    else:
        ctx.flag('failexit', 'a forced failure still exits 0')


def check_asserts(tree, ctx):
    # Every test_* function CHECKS when it contains an Assert, a Raise, or a call of
    # a name in CHECK_FUNCS, or calls (by plain name) a same-file function that
    # checks, followed up to 3 calls deep.
    defs = {}
    for node in iter_nodes(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            defs.setdefault(node.name, node)
    busy = set()

    def checks(fn, depth):
        if depth > 3:
            return False
        if fn.name in busy:
            return False
        busy.add(fn.name)
        try:
            for node in ast.walk(fn):
                if isinstance(node, (ast.Assert, ast.Raise)):
                    return True
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                    name = node.func.id
                    if name in CHECK_FUNCS:
                        return True
                    callee = defs.get(name)
                    if callee is not None and checks(callee, depth + 1):
                        return True
        finally:
            busy.discard(fn.name)
        return False

    bad = []
    for name, lineno, _doc in test_functions(tree):
        fn = defs.get(name)
        if fn is not None and not checks(fn, 0):
            bad.append(name + ' line ' + str(lineno))
    if bad:
        ctx.flag('asserts', '; '.join(bad))
    else:
        ctx.ok('asserts')


def check_placeholders(tree, ctx):
    # Every string constant (not a docstring) matching PLACEHOLDER_RE is a look-flag.
    doc_ids = set()
    for node in iter_nodes(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            body = node.body
            if (body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant)
                    and isinstance(body[0].value.value, str)):
                doc_ids.add(id(body[0].value))
    hits = []
    for node in iter_nodes(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            if id(node) in doc_ids:
                continue
            if re.search(PLACEHOLDER_RE, node.value):
                hits.append(str(node.lineno))
    if hits:
        ctx.flag('placeholders', 'lines ' + ', '.join(hits))
    else:
        ctx.ok('placeholders')


def skip_names(folder, names):
    # The old-dir skip list: never copied (nor read by f).
    return [n for n in names if n in SKIP_DIRS or n.endswith('.pyc')]


def belongs(pid, name, doc):
    # A test belongs to a part when the part id (lower-cased, '.' removed) appears
    # in its lower-cased name or its docstring contains the id.
    key = pid.lower().replace('.', '')
    return key in name.lower() or key in doc.lower()


def check_failbefore(tree, test_path, args, ctx):
    # Only with --old-dir: copy the old code to a temp folder, put the test in it and
    # run it there. Exit 0 + no FAIL: line = every test passed; exit != 0 + no FAIL:
    # line = the file crashed (every test failed). Otherwise the failed tests are the
    # names after 'FAIL: '. FLAG every test of a NEW part that PASSED on the old code.
    if not args.old_dir:
        ctx.skip('failbefore', 'no --old-dir')
        return
    if not ctx.parts:
        ctx.skip('failbefore', 'no ## PARTS')
        return
    if not os.path.isdir(args.old_dir):
        raise ToolError('--old-dir is not a folder: ' + args.old_dir)
    tmp = tempfile.mkdtemp(prefix='tc_old_')
    try:
        shutil.copytree(args.old_dir, tmp, ignore=skip_names, dirs_exist_ok=True)
        copy = os.path.join(tmp, os.path.basename(test_path))
        shutil.copy2(test_path, copy)
        res = run_cmd(args.run, copy, tmp, args.timeout, ctx.guard, ctx.net_lines)
        fail_names = []
        for line in (res.out + '\n' + res.err).split('\n'):
            s = line.strip()
            if s.startswith('FAIL:'):
                rest = s[5:].strip()
                if rest:
                    fail_names.append(rest.split()[0])
        if res.code != 0 and not fail_names:
            ctx.ok('failbefore')  # crashed = every test failed, nothing passed
            return
        passed = [(name, doc) for name, _l, doc in test_functions(tree) if name not in fail_names]
        bad = []
        for pid, is_new in ctx.parts:
            if not is_new:
                continue
            for name, doc in passed:
                if belongs(pid, name, doc) and name not in bad:
                    bad.append(name)
        if bad:
            ctx.flag('failbefore', 'tests nothing for a new part: ' + ', '.join(bad))
        else:
            ctx.ok('failbefore')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def check_coverage(tree, ctx):
    # Every part id has at least one test that belongs to it (the rule in d).
    if not ctx.parts:
        ctx.skip('coverage', 'no ## PARTS')
        return
    funcs = test_functions(tree)
    missing = []
    for pid, _is_new in ctx.parts:
        key = pid.lower().replace('.', '')
        hit = any(key in name.lower() or key in doc.lower() for name, _l, doc in funcs)
        if not hit:
            missing.append(pid)
    if missing:
        ctx.flag('coverage', 'missing part ids: ' + ', '.join(missing))
    else:
        ctx.ok('coverage')


def module_file(dotted, folders, cache):
    # First existing <dotted>.py in the folders, else None.
    key = (dotted, tuple(folders))
    if key in cache:
        return cache[key]
    for folder in folders:
        path = os.path.join(folder, *dotted.split('.'))
        path = path + '.py'
        if os.path.isfile(path):
            cache[key] = path
            return path
    cache[key] = None
    return None


def module_top_names(path, cache):
    # Top-level def/class/assignment names of that module file (AST), empty on error.
    if path in cache:
        return cache[path]
    known = set()
    try:
        with open(path, 'r', encoding='utf-8') as f:
            tree = ast.parse(f.read())
    except Exception:
        cache[path] = known
        return known
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            known.add(node.name)
        elif isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name):
                    known.add(t.id)
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            known.add(node.target.id)
    cache[path] = known
    return known


def slice_string(node):
    # The string value of a subscript key (ast.Index is gone in newer Pythons).
    sl = node.slice
    index_cls = getattr(ast, 'Index', None)
    if index_cls is not None and isinstance(sl, index_cls):
        sl = sl.value
    if isinstance(sl, ast.Constant) and isinstance(sl.value, str):
        return sl.value
    return None


def check_names(tree, test_path, args, ctx):
    # Only two kinds of names are checked (the real bugs: invented project functions,
    # wrong payload keys). FUNCTIONS: a PROJECT module is one the test imports whose
    # file <name>.py is in the test folder or in --old-dir. KNOWN when the name is an
    # interface name or a top-level def/class/assignment in that module's file.
    # KEYS: subscripts, dict-literal keys, dict(...) keyword names. A key defined in
    # the test itself is still FLAGGED: Claude looks.
    if not ctx.interface_names:
        ctx.skip('names', 'no ## INTERFACE TABLE')
        return
    folders = [os.path.dirname(os.path.abspath(test_path))]
    if args.old_dir and os.path.isdir(args.old_dir):
        folders.append(args.old_dir)
    aliases = {}
    froms = []
    for node in iter_nodes(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                aliases[a.asname or a.name.split('.')[0]] = a.name
        elif isinstance(node, ast.ImportFrom) and node.module:
            froms.append((node, node.module, [a.name for a in node.names if a.name != '*']))
    cache = {}
    unknown = []
    for node, module, names in froms:
        path = module_file(module, folders, cache)
        if path is None:
            continue
        known = set(ctx.interface_names) | module_top_names(path, cache)
        for name in names:
            if name not in known:
                unknown.append(module + '.' + name + ' line ' + str(node.lineno))
    for node in iter_nodes(tree):
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
            alias = node.value.id
            if alias not in aliases:
                continue  # attributes of other objects are never checked
            path = module_file(aliases[alias], folders, cache)
            if path is None:
                continue
            known = set(ctx.interface_names) | module_top_names(path, cache)
            if node.attr not in known:
                unknown.append(alias + '.' + node.attr + ' line ' + str(node.lineno))
    keys = []
    for node in iter_nodes(tree):
        if isinstance(node, ast.Subscript):
            value = slice_string(node)
            if value is not None:
                keys.append((value, node.lineno))
        elif isinstance(node, ast.Dict):
            for k in node.keys:
                if isinstance(k, ast.Constant) and isinstance(k.value, str):
                    keys.append((k.value, k.lineno))
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'dict':
            for kw in node.keywords:
                if kw.arg:
                    keys.append((kw.arg, node.lineno))
    str_consts = set()
    for folder in folders:
        if not os.path.isdir(folder):
            continue
        for root, dirs, files in os.walk(folder):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            for fn in sorted(files):
                if fn.startswith('test_') or not fn.endswith('.py'):
                    continue
                try:
                    with open(os.path.join(root, fn), 'r', encoding='utf-8') as f:
                        mtree = ast.parse(f.read())
                except Exception:
                    continue
                for mnode in iter_nodes(mtree):
                    if isinstance(mnode, ast.Constant) and isinstance(mnode.value, str):
                        str_consts.add(mnode.value)

    def key_known(key):
        # 'a word' alone would make every key known, so the word rule is read with the
        # spec text: the key must appear there as a whole word or quoted; also every
        # string constant of a project module file makes the key known.
        if re.fullmatch(r'\w+', key) and re.search(r'\b' + re.escape(key) + r'\b', ctx.spec_text):
            return True
        for q in ('"', "'"):
            if q + key + q in ctx.spec_text:
                return True
        return key in str_consts

    for key, lineno in keys:
        if not key_known(key):
            unknown.append('key ' + repr(key) + ' line ' + str(lineno))
    if unknown:
        seen = set()
        items = [u for u in unknown if not (u in seen or seen.add(u))]
        ctx.flag('names', '; '.join(items))
    else:
        ctx.ok('names')


def static_net_info(tree):
    # Information only, never a FLAG: CALLS of requests.*, urlopen(, socket.socket(,
    # create_connection(, HTTPConnection( / HTTPSConnection( in the test file.
    hits = []
    for node in iter_nodes(tree):
        if isinstance(node, ast.Call):
            parts = []
            cur = node.func
            while isinstance(cur, ast.Attribute):
                parts.append(cur.attr)
                cur = cur.value
            if isinstance(cur, ast.Name):
                parts.append(cur.id)
                parts.reverse()
            head = parts[0] if parts else ''
            tail = parts[-1] if parts else ''
            full = '.'.join(parts)
            if head == 'requests' or full == 'socket.socket' or tail in NET_CALL_TAILS:
                hits.append('INFO network: line ' + str(node.lineno))
    return hits


def check_network(tree, test_path, args, ctx):
    # DYNAMIC: every run gets the PYTHONPATH guard folder; any TC-NET line anywhere
    # -> FLAG network with the hosts. Then one plain run of the test always.
    for line in static_net_info(tree):
        print(line)
    folder = os.path.dirname(os.path.abspath(test_path))
    run_cmd(args.run, test_path, folder, args.timeout, ctx.guard, ctx.net_lines)
    if ctx.net_lines:
        hosts = []
        for line in ctx.net_lines:
            host = line.split('TC-NET', 1)[1].strip() if 'TC-NET' in line else line
            if host and host not in hosts:
                hosts.append(host)
        ctx.flag('network', 'hosts: ' + ', '.join(hosts))
    else:
        ctx.ok('network')


def qualifies(expr, assigned):
    # Constant, JoinedStr, or a Name assigned a Constant or JoinedStr earlier in the
    # same function.
    if isinstance(expr, ast.Constant):
        return True
    if isinstance(expr, ast.JoinedStr):
        return True
    if isinstance(expr, ast.Name):
        line = assigned.get(expr.id)
        return line is not None and line < expr.lineno
    return False


def scan_read(node, assigned, lines):
    if isinstance(node, ast.Assign) and isinstance(node.value, (ast.Constant, ast.JoinedStr)):
        for t in node.targets:
            if isinstance(t, ast.Name):
                assigned[t.id] = node.lineno
    elif isinstance(node, ast.AnnAssign) and node.value is not None:
        if isinstance(node.value, (ast.Constant, ast.JoinedStr)) and isinstance(node.target, ast.Name):
            assigned[node.target.id] = node.lineno
    elif isinstance(node, ast.Assert):
        test = node.test
        if isinstance(test, ast.Compare) and (qualifies(test.left, assigned)
                or any(qualifies(c, assigned) for c in test.comparators)):
            lines.append(node.lineno)
    elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        if node.func.id in CHECK_FUNCS:
            for arg in list(node.args) + [kw.value for kw in node.keywords]:
                if qualifies(arg, assigned):
                    lines.append(node.lineno)
                    break
    scope = assigned
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        scope = {}
    for child in ast.iter_child_nodes(node):
        scan_read(child, scope, lines)


def claude_read_line(tree):
    lines = []
    scan_read(tree, {}, lines)
    uniq = sorted(set(lines))
    if uniq:
        return 'CLAUDE READ: lines ' + ', '.join(str(n) for n in uniq)
    return 'CLAUDE READ: none'


def approve(args, ctx):
    # T3.3: append two lines to FILE (created when missing): a '# <date time> <flags
    # count> flags' line and '<sha256 hex>  <test path with / >' (sha256sum format).
    with open(ctx.test_path, 'rb') as f:
        digest = hashlib.sha256(f.read()).hexdigest()
    path = ctx.test_path.replace(os.sep, '/')
    stamp = time.strftime('%Y-%m-%d %H:%M:%S')
    with open(args.hashes, 'a', encoding='utf-8') as f:
        f.write('# ' + stamp + ' ' + str(ctx.flags) + ' flags\n')
        f.write(digest + '  ' + path + '\n')
    print('APPROVED ' + digest)


def main():
    args = parse_args()
    if args.approve != bool(args.hashes):
        print('ERROR --approve and --hashes FILE go together')
        return 2
    try:
        if not os.path.isfile(args.test):
            raise ToolError('test file not found: ' + args.test)
        with open(args.test, 'r', encoding='utf-8') as f:
            test_text = f.read()
        tree = ast.parse(test_text)
        spec_text, parts, interface_names = read_spec(args.spec)
    except ToolError as exc:
        print('ERROR ' + str(exc))
        return 2
    except Exception as exc:
        print('ERROR ' + type(exc).__name__ + ': ' + str(exc))
        return 2
    ctx = Ctx(args, parts, interface_names, spec_text)
    try:
        check_failexit(tree, ctx.test_path, args, ctx)
        check_asserts(tree, ctx)
        check_placeholders(tree, ctx)
        check_failbefore(tree, ctx.test_path, args, ctx)
        check_coverage(tree, ctx)
        check_names(tree, ctx.test_path, args, ctx)
        check_network(tree, ctx.test_path, args, ctx)
    except ToolError as exc:
        print('ERROR ' + str(exc))
        ctx.close()
        return 2
    except Exception as exc:
        print('ERROR ' + type(exc).__name__ + ': ' + str(exc))
        ctx.close()
        return 2
    print(claude_read_line(tree))
    if args.approve:
        approve(args, ctx)
    print('TEST CHECK OK' if ctx.flags == 0 else 'TEST CHECK FLAGS ' + str(ctx.flags))
    ctx.close()
    return 0 if ctx.flags == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
