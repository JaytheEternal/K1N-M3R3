#!/usr/bin/env python3
# world_check.py - spec GUARDS part 4 (jobs GUARD-WC-CODE / GUARD-WC-PROOF).
#
# A study spec's world settings must come from gpu/baseline_run.py (the
# Owner's world), never from GlobeParams defaults.  gpu/baseline_run.py is
# read with the ast module only - it is never imported (that would pull in
# the GPU).  Standard library only: ast, argparse, os, re, sys, tempfile.

import ast
import argparse
import os
import re
import sys
import tempfile

# W1: these settings never take part in the world check.
SKIP = frozenset([
    'name', 'resume', 'selftest', 'steps',
    'log_every', 'save_every', 'brain_table',
])

# W5: one '<setting> <value>' part, optionally '(baseline <value>)'.
WORLD_RE = re.compile(
    r'^\s*(\S+)\s+(\S+)(?:\s*\(\s*baseline\s+(\S+)\s*\))?\s*$')


def fmt(v):
    """Text form of a baseline default or GlobeParams field default."""
    if v is None:
        return 'None'
    return str(v)


def parse_num(text):
    """Numbers compare as numbers (128 == 128.0); other text stays text."""
    try:
        return int(text)
    except ValueError:
        pass
    try:
        return float(text)
    except ValueError:
        pass
    return text


def same(a, b):
    """True when a and b are equal (numbers compared as numbers)."""
    a_num = isinstance(a, (int, float)) and not isinstance(a, bool)
    b_num = isinstance(b, (int, float)) and not isinstance(b, bool)
    if a_num and b_num:
        return float(a) == float(b)
    return fmt(a) == fmt(b)


def read_source(path):
    with open(path, 'r', encoding='utf-8') as fh:
        return ast.parse(fh.read(), filename=path)


def read_baselines(path):
    """W1: every ap.add_argument('--...') call gives one setting.

    name = dest= if given, else the flag without '--' with '-' turned
    into '_'; default = the default= constant (int, float, str; none
    -> None).  Skipped names never leave this function.
    """
    settings = {}
    tree = read_source(path)
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if not (isinstance(func, ast.Attribute)
                and func.attr == 'add_argument'):
            continue
        if not node.args:
            continue
        flag = node.args[0]
        if not (isinstance(flag, ast.Constant)
                and isinstance(flag.value, str)
                and flag.value.startswith('--')):
            continue
        name = None
        default = None
        for kw in node.keywords:
            if kw.arg == 'dest' and isinstance(kw.value, ast.Constant) \
                    and isinstance(kw.value.value, str):
                name = kw.value.value
            elif kw.arg == 'default':
                value = kw.value
                if isinstance(value, ast.Constant) \
                        and isinstance(value.value, (int, float, str)) \
                        and not isinstance(value.value, bool):
                    default = value.value
        if name is None:
            name = flag.value[2:].replace('-', '_')
        if name in SKIP:
            continue
        settings[name] = default
    return settings


def read_mapping(path):
    """W3: setting -> GlobeParams field, from main() of baseline_run.py.

    (i) each keyword=a.<setting> inside any call whose function name ends
        in 'GlobeParams' maps setting <setting> to the keyword name, which
        is the GlobeParams field (T7);
    (ii) each assignment <x>.<field> = a.<setting> maps setting <setting>
        to field <field>.
    """
    mapping = {}
    tree = read_source(path)
    mains = [n for n in ast.walk(tree)
             if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
             and n.name == 'main']
    if not mains:
        return mapping
    for mainfn in mains:
        for node in ast.walk(mainfn):
            if isinstance(node, ast.Call):
                func = node.func
                if isinstance(func, ast.Attribute):
                    fname = func.attr
                elif isinstance(func, ast.Name):
                    fname = func.id
                else:
                    continue
                if not fname.endswith('GlobeParams'):
                    continue
                for kw in node.keywords:
                    value = kw.value
                    if kw.arg is None:
                        continue
                    if (isinstance(value, ast.Attribute)
                            and isinstance(value.value, ast.Name)
                            and value.value.id == 'a'):
                        mapping[value.attr] = kw.arg
            elif isinstance(node, ast.Assign) and len(node.targets) == 1:
                target = node.targets[0]
                value = node.value
                if (isinstance(target, ast.Attribute)
                        and isinstance(target.value, ast.Name)
                        and isinstance(value, ast.Attribute)
                        and isinstance(value.value, ast.Name)
                        and value.value.id == 'a'):
                    mapping[value.attr] = target.attr
    return mapping


def eval_const_expr(node):
    """W2: value of constant arithmetic, or None when not allowed.

    Accepts ast.Constant with an int, float or str value, ast.UnaryOp
    with + or - and ast.BinOp with +, -, *, /, //, % or ** over those.
    """
    if isinstance(node, ast.Constant):
        value = node.value
        if isinstance(value, (int, float, str)) \
                and not isinstance(value, bool):
            return value
        return None
    if isinstance(node, ast.UnaryOp) \
            and isinstance(node.op, (ast.UAdd, ast.USub)):
        value = eval_const_expr(node.operand)
        if value is None:
            return None
        try:
            if isinstance(node.op, ast.USub):
                return -value
            return value
        except TypeError:
            return None
    if isinstance(node, ast.BinOp) and isinstance(node.op, (
            ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv,
            ast.Mod, ast.Pow)):
        left = eval_const_expr(node.left)
        right = eval_const_expr(node.right)
        if left is None or right is None:
            return None
        try:
            if isinstance(node.op, ast.Add):
                return left + right
            if isinstance(node.op, ast.Sub):
                return left - right
            if isinstance(node.op, ast.Mult):
                return left * right
            if isinstance(node.op, ast.Div):
                return left / right
            if isinstance(node.op, ast.FloorDiv):
                return left // right
            if isinstance(node.op, ast.Mod):
                return left % right
            return left ** right
        except (TypeError, ZeroDivisionError, ValueError):
            return None
    return None


def read_globe_defaults(path):
    """W2: class GlobeParams, each annotated field with a constant default.

    A default like 2 ** 20 is evaluated when it is constant arithmetic;
    anything else is skipped.
    """
    defaults = {}
    if not os.path.exists(path):
        return defaults
    tree = read_source(path)
    for node in ast.walk(tree):
        if not (isinstance(node, ast.ClassDef)
                and node.name == 'GlobeParams'):
            continue
        for stmt in node.body:
            if not isinstance(stmt, ast.AnnAssign):
                continue
            if not isinstance(stmt.target, ast.Name) or stmt.value is None:
                continue
            value = eval_const_expr(stmt.value)
            if value is None:
                continue  # not constant arithmetic
            defaults[stmt.target.id] = value
    return defaults


def load_world_files(gpu):
    """Read the Owner's world files from the gpu folder."""
    base = os.path.join(gpu, 'baseline_run.py')
    return (read_baselines(base),
            read_mapping(base),
            read_globe_defaults(os.path.join(gpu, 'globe_cpu.py')))


def build_table(baselines, mapping, globe):
    """W4: one line per setting, sorted by name, plus the summary line."""
    lines = []
    traps = 0
    for setting in sorted(baselines):
        default = baselines[setting]
        field = mapping.get(setting)
        has_globe = field is not None and field in globe
        if has_globe:
            field_txt = 'GlobeParams {} = {}'.format(
                field, fmt(globe[field]))
        else:
            field_txt = 'GlobeParams -'
        trap = has_globe and not same(default, globe[field])
        if trap:
            traps += 1
            field_txt += ' | TRAP'
        lines.append('{} | baseline {} | {}'.format(
            setting, fmt(default), field_txt))
    lines.append('SETTINGS {}, TRAPS {}'.format(len(baselines), traps))
    return lines


def check_world(spec_path, baselines, mapping, globe):
    """W5: check every WORLD: line of a spec file against the baseline.

    Per part the first rule that hits prints at most one FAIL line, in the
    order: unknown -> given twice -> wrong '(baseline X)' -> differs
    without '(baseline X)' -> GlobeParams trap (T15).
    """
    lines = []
    seen = {}
    has_world = False
    with open(spec_path, 'r', encoding='utf-8') as fh:
        for raw in fh:
            text = raw.strip()
            if not text.startswith('WORLD:'):
                continue
            has_world = True
            body = text[len('WORLD:'):].strip()
            for part in body.split(','):
                part = part.strip()
                if not part:
                    continue
                match = WORLD_RE.match(part)
                if match is None:
                    first = part.split()[0]
                    seen[first] = seen.get(first, 0) + 1
                    lines.append('FAIL unknown setting {} (not a '
                                 'baseline_run flag)'.format(first))
                    continue
                setting = match.group(1)
                value_txt = match.group(2)
                baseline_txt = match.group(3)
                seen[setting] = seen.get(setting, 0) + 1
                if setting not in baselines:
                    lines.append('FAIL unknown setting {} (not a '
                                 'baseline_run flag)'.format(setting))
                    continue
                if seen[setting] > 1:
                    lines.append('FAIL {} given twice'.format(setting))
                    continue
                default = baselines[setting]
                value = parse_num(value_txt)
                field = mapping.get(setting)
                globe_val = globe.get(field) if field is not None else None
                trap = (field is not None and field in globe
                        and not same(value, default)
                        and same(value, globe_val))
                if baseline_txt is not None:
                    given = parse_num(baseline_txt)
                    if not same(given, default):
                        lines.append('FAIL {}: baseline is {}, not {}'
                                     .format(setting, fmt(default),
                                             baseline_txt))
                        continue
                    if trap:
                        lines.append('FAIL {} {} is the GlobeParams '
                                     'default; a study world uses '
                                     'baseline_run values'.format(
                                         setting, fmt(value)))
                else:
                    if not same(value, default):
                        lines.append('FAIL {} {} differs from '
                                     'baseline_run {}: write "{} {} '
                                     '(baseline {})" if this is on '
                                     'purpose'.format(setting, fmt(value),
                                                      fmt(default), setting,
                                                      fmt(value), fmt(default)))
    if not has_world:
        lines.append('FAIL no WORLD: line')
        lines.append('WORLD CHECK FAILED {}'.format(len(lines)))
        return lines, 1
    if lines:
        lines.append('WORLD CHECK FAILED {}'.format(len(lines)))
        return lines, 1
    lines.append('WORLD CHECK OK {} settings'.format(len(seen)))
    return lines, 0


# F6 / W6: the tiny fake world used by --selftest.
FAKE_BASELINE = (
    'def main():\n'
    "    ap.add_argument('--N', type=int, default=128)\n"
    "    ap.add_argument('--n0', type=int, default=5)\n"
    "    ap.add_argument('--taxis', type=float, default=0.5, dest='taxis')\n"
    "    ap.add_argument('--name', default='')\n"
    '    p = gc.GlobeParams(N=a.N, n0=a.n0)\n'
    '    p.taxis = a.taxis\n'
)

FAKE_GLOBE = (
    'class GlobeParams:\n'
    '    N: int = 320\n'
    '    n0: int = 5\n'
    '    taxis: float = 0.5\n'
)


def run_selftest():
    """W6: run W4/W5 against the fake files in a temp folder."""
    problems = []
    with tempfile.TemporaryDirectory() as tmp:
        gpu = os.path.join(tmp, 'gpu')
        os.makedirs(gpu)
        base_path = os.path.join(gpu, 'baseline_run.py')
        globe_path = os.path.join(gpu, 'globe_cpu.py')
        with open(base_path, 'w', encoding='utf-8') as fh:
            fh.write(FAKE_BASELINE)
        with open(globe_path, 'w', encoding='utf-8') as fh:
            fh.write(FAKE_GLOBE)

        baselines, mapping, globe = load_world_files(gpu)

        # --table: 3 settings (name skipped), 1 trap (N).
        table = build_table(baselines, mapping, globe)
        data_lines = [l for l in table if not l.startswith('SETTINGS')]
        if len(data_lines) != 3:
            problems.append('table has {} settings, want 3'.format(
                len(data_lines)))
        if not table or table[-1] != 'SETTINGS 3, TRAPS 1':
            problems.append('table summary wrong: {!r}'.format(
                table[-1] if table else ''))
        if not any(l.startswith('N | baseline 128 |')
                   and l.endswith('| TRAP') for l in data_lines):
            problems.append('no TRAP line for N: {!r}'.format(data_lines))
        if any(l.startswith('name |') for l in data_lines):
            problems.append('skipped setting name appears in table')

        # W5 spec 1: must pass with 2 distinct settings.
        spec1 = os.path.join(tmp, 'spec1.txt')
        with open(spec1, 'w', encoding='utf-8') as fh:
            fh.write('WORLD: N 128, n0 1000 (baseline 5)\n')
        wlines, wcode = check_world(spec1, baselines, mapping, globe)
        if wcode != 0:
            problems.append('spec1 exit {} want 0'.format(wcode))
        if not wlines or wlines[-1] != 'WORLD CHECK OK 2 settings':
            problems.append('spec1 last line {!r} want OK 2 settings'
                            .format(wlines[-1] if wlines else ''))
        if any(l.startswith('FAIL') for l in wlines):
            problems.append('spec1 has FAIL lines')

        # W5 spec 2: the GlobeParams line must fail.
        spec2 = os.path.join(tmp, 'spec2.txt')
        with open(spec2, 'w', encoding='utf-8') as fh:
            fh.write('WORLD: N 320 (baseline 128)\n')
        wlines2, wcode2 = check_world(spec2, baselines, mapping, globe)
        if wcode2 != 1:
            problems.append('spec2 exit {} want 1'.format(wcode2))
        if not wlines2 or wlines2[-1] != 'WORLD CHECK FAILED 1':
            problems.append('spec2 last line {!r} want FAILED 1'.format(
                wlines2[-1] if wlines2 else ''))
        want_fail = ('FAIL N 320 is the GlobeParams default; a study world '
                     'uses baseline_run values')
        fails = [l for l in wlines2 if l.startswith('FAIL')]
        if fails != [want_fail]:
            problems.append('spec2 fails {!r} want [{}]'
                            .format(fails, want_fail))

    if problems:
        for problem in problems:
            print('SELFTEST PROBLEM: {}'.format(problem))
        print('WORLD CHECK SELFTEST FAILED')
        return 1
    print('WORLD CHECK SELFTEST OK')
    return 0


def default_gpu_dir():
    """T14: the folder named gpu beside the folder holding this file."""
    here = os.path.dirname(os.path.abspath(__file__))
    parent = os.path.dirname(here)
    return os.path.join(parent, 'gpu')


def main(argv=None):
    parser = argparse.ArgumentParser(
        description='World setting checker (spec GUARDS part 4).')
    parser.add_argument('--table', action='store_true',
                        help='list baseline settings vs GlobeParams')
    parser.add_argument('--selftest', action='store_true',
                        help='run the built-in self test')
    parser.add_argument('--gpu', default=None,
                        help='folder with baseline_run.py and globe_cpu.py')
    parser.add_argument('spec', nargs='?', default=None,
                        help='spec file with WORLD: lines')
    args = parser.parse_args(argv)

    if args.selftest:
        return run_selftest()

    gpu = args.gpu if args.gpu is not None else default_gpu_dir()
    try:
        baselines, mapping, globe = load_world_files(gpu)
    except (OSError, SyntaxError) as exc:
        print('ERROR: {}'.format(exc))
        return 2

    if args.table:
        lines = build_table(baselines, mapping, globe)
        code = 0
    elif args.spec is not None:
        lines, code = check_world(args.spec, baselines, mapping, globe)
    else:
        print('nothing to do: pass --table, --selftest, or a spec file')
        return 2

    for line in lines:
        print(line)
    return code


if __name__ == '__main__':
    sys.exit(main())
