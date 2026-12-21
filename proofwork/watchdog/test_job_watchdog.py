import json
import os
import shutil
import subprocess
import sys
import tempfile

BASE = os.path.dirname(os.path.abspath(__file__))
WD = os.path.join(BASE, 'job_watchdog.py')
NL = chr(10)
REAL = os.path.join('<WORKSPACE>', 'DSH Outputs', 'local-agent')
DIRS = []


def mkd():
    d = tempfile.mkdtemp()
    DIRS.append(d)
    return d


def cleanup():
    for d in DIRS:
        shutil.rmtree(d, ignore_errors=True)


def fail(n, reason):
    print('FAIL: check' + str(n) + ' ' + reason)
    sys.exit(1)


def ok(n, name):
    print('OK: check' + str(n) + ' ' + name)


def jline(d):
    return json.dumps(d) + NL


def usage(a, b, c):
    m = dict(usage=dict(input_tokens=a, cache_read_input_tokens=b, cache_creation_input_tokens=c), content=[])
    return jline(dict(type='assistant', message=m))


def thinking(n):
    return jline(dict(type='system', subtype='thinking_tokens', estimated_tokens=n))


def toolres(text, is_error):
    item = dict(type='tool_result', is_error=is_error, content=text)
    return jline(dict(type='user', message=dict(content=[item])))


def textmsg(t):
    item = dict(type='text', text=t)
    return jline(dict(type='assistant', message=dict(content=[item])))


def bashmsg(cmd):
    item = dict(type='tool_use', name='Bash', input=dict(command=cmd))
    return jline(dict(type='assistant', message=dict(content=[item])))


def run(log, c, state=None):
    cmd = [sys.executable, '-B', WD, '--log', log, '--context', str(c)]
    if state is not None:
        cmd = cmd + ['--state', state]
    return subprocess.run(cmd, capture_output=True, text=True)


def append(path, s):
    with open(path, 'a', encoding='utf-8') as f:
        f.write(s)


def errA():
    return toolres('ERR-A', True)


def errB():
    return toolres('ERR-B', True)


def okres():
    return toolres('OK-RES', False)


def check1():
    d = mkd()
    log = os.path.join(d, 'l.jsonl')
    st = os.path.join(d, 's.json')
    append(log, usage(899, 0, 0))
    p = run(log, 1000, st)
    if p.returncode != 0 or p.stdout != '':
        fail(1, 'step1 exit=' + str(p.returncode) + ' out=' + p.stdout[:80])
    append(log, thinking(1))
    p = run(log, 1000, st)
    lines = p.stdout.splitlines()
    if p.returncode != 0:
        fail(1, 'step2 exit ' + str(p.returncode))
    if len(lines) != 1:
        fail(1, 'step2 lines=' + str(len(lines)) + ' out=' + p.stdout[:80])
    if not lines[0].startswith('WATCHDOG: WARN '):
        fail(1, 'step2 not WARN: ' + lines[0][:60])
    if 'context' not in lines[0]:
        fail(1, 'step2 WARN lacks context: ' + lines[0][:60])
    append(log, thinking(1))
    p = run(log, 1000, st)
    if p.returncode != 0 or p.stdout != '':
        fail(1, 'step3 exit=' + str(p.returncode) + ' out=' + p.stdout[:80])
    ok(1, 'edge')


def check2():
    d = mkd()
    log = os.path.join(d, 'l.jsonl')
    st = os.path.join(d, 's.json')
    append(log, usage(500, 300, 100))
    p = run(log, 1000, st)
    lines = p.stdout.splitlines()
    if p.returncode != 0:
        fail(2, 'run1 exit ' + str(p.returncode))
    if len(lines) != 1:
        fail(2, 'run1 lines=' + str(len(lines)) + ' out=' + p.stdout[:80])
    if not lines[0].startswith('WATCHDOG: WARN '):
        fail(2, 'run1 not WARN: ' + lines[0][:60])
    if 'context' not in lines[0]:
        fail(2, 'run1 lacks context: ' + lines[0][:60])
    log2 = os.path.join(d, 'l2.jsonl')
    st2 = os.path.join(d, 's2.json')
    append(log2, usage(5000, 0, 0))
    p = run(log2, 0, st2)
    if p.returncode != 0 or p.stdout != '':
        fail(2, 'C0 exit=' + str(p.returncode) + ' out=' + p.stdout[:80])
    ok(2, 'sum')


def check3():
    d = mkd()
    log = os.path.join(d, 'l.jsonl')
    st = os.path.join(d, 's.json')
    append(log, usage(800, 0, 0))
    append(log, thinking(99))
    p = run(log, 1000, st)
    if p.returncode != 0 or p.stdout != '':
        fail(3, 'below exit=' + str(p.returncode) + ' out=' + p.stdout[:80])
    append(log, usage(0, 0, 0))
    append(log, thinking(100))
    p = run(log, 1000, st)
    lines = p.stdout.splitlines()
    if p.returncode != 0:
        fail(3, 'at exit ' + str(p.returncode))
    if len(lines) != 1:
        fail(3, 'at lines=' + str(len(lines)) + ' out=' + p.stdout[:80])
    if not lines[0].startswith('WATCHDOG: WARN '):
        fail(3, 'at not WARN: ' + lines[0][:60])
    if 'context' not in lines[0]:
        fail(3, 'at lacks context: ' + lines[0][:60])
    # Claude 12/11: a new turn must LOWER the count too (thinking 99 is gone after the next usage event)
    d2 = mkd()
    log2 = os.path.join(d2, 'l.jsonl')
    append(log2, usage(800, 0, 0))
    append(log2, thinking(99))
    append(log2, usage(801, 0, 0))
    p = run(log2, 1000, os.path.join(d2, 's.json'))
    if p.returncode != 0 or p.stdout != '':
        fail(3, 'new turn kept the old thinking: exit=' + str(p.returncode) + ' out=' + p.stdout[:80])
    # Claude 12/11: an overflow reported ONLY in the final result event is FATAL too
    d3 = mkd()
    log3 = os.path.join(d3, 'l.jsonl')
    append(log3, json.dumps(dict(type='result', result='Prompt is too long')) + chr(10))
    p = run(log3, 1000, os.path.join(d3, 's.json'))
    if p.returncode != 2 or 'FATAL' not in p.stdout:
        fail(3, 'overflow in the result event: exit=' + str(p.returncode) + ' out=' + p.stdout[:80])
    ok(3, 'reset')


def check4():
    d = mkd()
    log = os.path.join(d, 'l.jsonl')
    st = os.path.join(d, 's.json')
    append(log, errA())
    append(log, errA())
    p = run(log, 1000, st)
    if p.returncode != 0 or p.stdout != '':
        fail(4, 'two exit=' + str(p.returncode) + ' out=' + p.stdout[:80])
    append(log, errA())
    p = run(log, 1000, st)
    if p.returncode != 2:
        fail(4, 'three exit ' + str(p.returncode))
    if not p.stdout.startswith('WATCHDOG: FATAL '):
        fail(4, 'three no FATAL: ' + p.stdout[:80])
    log2 = os.path.join(d, 'l2.jsonl')
    st2 = os.path.join(d, 's2.json')
    for s in [errA(), errA(), errB(), errA(), errA()]:
        append(log2, s)
    p = run(log2, 1000, st2)
    if p.returncode != 0 or p.stdout != '':
        fail(4, 'AABA A exit=' + str(p.returncode) + ' out=' + p.stdout[:80])
    log3 = os.path.join(d, 'l3.jsonl')
    st3 = os.path.join(d, 's3.json')
    for s in [errA(), errA(), okres(), errA(), errA()]:
        append(log3, s)
    p = run(log3, 1000, st3)
    if p.returncode != 0 or p.stdout != '':
        fail(4, 'AAokAA exit=' + str(p.returncode) + ' out=' + p.stdout[:80])
    ok(4, 'errors')


def check5():
    d = mkd()
    log = os.path.join(d, 'l.jsonl')
    st = os.path.join(d, 's.json')
    append(log, textmsg('Prompt is too long'))
    p = run(log, 1000, st)
    if p.returncode != 2:
        fail(5, 'exit ' + str(p.returncode))
    if not p.stdout.startswith('WATCHDOG: FATAL '):
        fail(5, 'no FATAL: ' + p.stdout[:80])
    append(log, usage(950, 0, 0))
    p = run(log, 1000, st)
    if p.returncode != 2 or p.stdout != '':
        fail(5, 'reread exit=' + str(p.returncode) + ' out=' + p.stdout[:80])
    ok(5, 'overflow')


def check6():
    d = mkd()
    log = os.path.join(d, 'l.jsonl')
    st = os.path.join(d, 's.json')
    append(log, bashmsg('a' * 10000))
    p = run(log, 1000, st)
    if p.returncode != 0 or p.stdout != '':
        fail(6, '10000 exit=' + str(p.returncode) + ' out=' + p.stdout[:80])
    append(log, bashmsg('b' * 10001))
    append(log, bashmsg('c' * 10001))
    p = run(log, 1000, st)
    lines = p.stdout.splitlines()
    if p.returncode != 0:
        fail(6, 'long exit ' + str(p.returncode))
    if len(lines) != 2:
        fail(6, 'warns=' + str(len(lines)) + ' out=' + p.stdout[:80])
    for l in lines:
        if not l.startswith('WATCHDOG: WARN '):
            fail(6, 'not WARN: ' + l[:60])
    ok(6, 'bash')


def check7():
    d = mkd()
    log = os.path.join(d, 'l.jsonl')
    st = os.path.join(d, 's.json')
    raw = json.dumps(dict(type='assistant', message=dict(content=[dict(type='text', text='Prompt is too long')])))
    with open(log, 'w', encoding='utf-8') as f:
        f.write(raw)
    p = run(log, 1000, st)
    if p.returncode != 0 or p.stdout != '':
        fail(7, 'partial exit=' + str(p.returncode) + ' out=' + p.stdout[:80])
    with open(log, 'a', encoding='utf-8') as f:
        f.write(chr(10))
    p = run(log, 1000, st)
    if p.returncode != 2:
        fail(7, 'complete exit ' + str(p.returncode))
    if not p.stdout.startswith('WATCHDOG: FATAL '):
        fail(7, 'no FATAL: ' + p.stdout[:80])
    ok(7, 'partial')


def check8():
    d = mkd()
    log = os.path.join(d, 'no-such.jsonl')
    st = os.path.join(d, 's.json')
    p = run(log, 1000, st)
    if p.returncode != 0 or p.stdout != '':
        fail(8, 'exit=' + str(p.returncode) + ' out=' + p.stdout[:80])
    ok(8, 'missing')


def check9():
    a = os.path.join(REAL, 'kinmere-V5D3-proof-qwen38.log.jsonl')
    p = run(a, 32768)
    lines = p.stdout.splitlines()
    if p.returncode != 2:
        fail(9, 'V5D3 exit ' + str(p.returncode))
    fat = [l for l in lines if l.startswith('WATCHDOG: FATAL ')]
    if not fat:
        fail(9, 'V5D3 no FATAL: ' + p.stdout[:80])
    if not any('too long' in l or 'compacting' in l for l in fat):
        fail(9, 'V5D3 FATAL lacks reason: ' + fat[0][:60])
    b = os.path.join(REAL, 'kinmere-V5D2c3-code-qwen4.log.jsonl')
    p = run(b, 65536)
    lines = p.stdout.splitlines()
    if p.returncode != 0:
        fail(9, 'V5D2c3 exit ' + str(p.returncode))
    if len(lines) != 1:
        fail(9, 'V5D2c3 lines=' + str(len(lines)) + ' out=' + p.stdout[:80])
    if not lines[0].startswith('WATCHDOG: WARN '):
        fail(9, 'V5D2c3 not WARN: ' + lines[0][:60])
    if 'context' not in lines[0]:
        fail(9, 'V5D2c3 lacks context: ' + lines[0][:60])
    c = os.path.join(REAL, 'kinmere-V5D2c2-code-qwen4.log.jsonl')
    p = run(c, 65536)
    if p.returncode != 0 or p.stdout != '':
        fail(9, 'V5D2c2 exit=' + str(p.returncode) + ' out=' + p.stdout[:80])
    ok(9, 'real')


def check10():
    d = mkd()
    log = os.path.join(d, 'l.jsonl')
    st = os.path.join(d, 's.json')
    append(log, jline(dict(type='system', subtype='status', status='compacting')))
    p = run(log, 1000, st)
    if p.returncode != 2:
        fail(10, 'compacting exit ' + str(p.returncode))
    if not p.stdout.startswith('WATCHDOG: FATAL '):
        fail(10, 'no FATAL: ' + p.stdout[:80])
    append(log, usage(10, 0, 0))
    p = run(log, 1000, st)
    if p.returncode != 2 or p.stdout != '':
        fail(10, 'reread exit=' + str(p.returncode) + ' out=' + p.stdout[:80])
    d2 = mkd()
    log2 = os.path.join(d2, 'l.jsonl')
    st2 = os.path.join(d2, 's.json')
    append(log2, jline(dict(type='system', subtype='status', status=None)))
    p = run(log2, 1000, st2)
    if p.returncode != 0 or p.stdout != '':
        fail(10, 'none exit=' + str(p.returncode) + ' out=' + p.stdout[:80])
    d3 = mkd()
    log3 = os.path.join(d3, 'l.jsonl')
    st3 = os.path.join(d3, 's.json')
    append(log3, jline(dict(type='system', subtype='status', status='idle')))
    p = run(log3, 1000, st3)
    if p.returncode != 0 or p.stdout != '':
        fail(10, 'idle exit=' + str(p.returncode) + ' out=' + p.stdout[:80])
    ok(10, 'compacting')


def main():
    try:
        check1()
        check2()
        check3()
        check4()
        check5()
        check6()
        check7()
        check8()
        check9()
        check10()
    finally:
        cleanup()


main()
print('WATCHDOG PROOF OK')
