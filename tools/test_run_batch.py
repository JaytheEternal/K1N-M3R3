import os, sys, subprocess, tempfile, shutil
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gpu"))
import kin_tmp; kin_tmp.use()

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, 'run_batch.py')
T = tempfile.mkdtemp()
# never touch the real booking file: run_batch/book.py read GPU_BOOKING_FILE
BOOKING = os.path.join(T, 'GPU-BOOKING.md')
with open(BOOKING, 'wb') as _f:
    _f.write(bytes([0xef,0xbb,0xbf]) + b'# header | test' + bytes([13,10]))
os.environ['GPU_BOOKING_FILE'] = BOOKING
os.environ['REVIEW_LOG_DIR'] = os.path.join(T, 'log')   # never the real run log

def write(name, text):
    p = os.path.join(T, name)
    d = os.path.dirname(p)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        f.write(text)

def guardify(text):
    """F3/T2/T10: give every JOB in <text> the task/review files the guard requires."""
    lines = []
    k = 0
    for line in text.splitlines():
        lines.append(line)
        if line.startswith('JOB ') or line.startswith('STUDIO '):
            k += 1
            lines.append('task t-%d.txt' % k)
            lines.append('review r-%d.txt' % k)
            write('t-%d.txt' % k, 'task %d' % k)
            write('r-%d-prompt.txt' % k, 'prompt t-%d.txt task %d' % (k, k))
    for j in range(1, k + 1):
        pp = os.path.join(T, 'r-%d-prompt.txt' % j)
        rp = os.path.join(T, 'r-%d.txt' % j)
        when = os.path.getmtime(pp)
        write('r-%d.txt' % j, 'SPEC OK' + '.' * (250 - len('SPEC OK')))
        os.utime(rp, (when + 2, when + 2))
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith('workdir ') and len(stripped) > 8:
            os.makedirs(os.path.join(T, stripped[8:].strip()), exist_ok=True)
    return '\n'.join(lines)

def put(name, text):
    if any(l.startswith('JOB ') or l.startswith('STUDIO ') for l in text.splitlines()):
        text = guardify(text)
    write(name, text)

# T1: N1 must find ROOT = T, so T is its own git checkout (a .git FILE, like a worktree).
put('.git', 'gitdir: none')

def rb(args, env_extra=None):
    env = os.environ.copy()
    if env_extra:
        env.update(env_extra)
    r = subprocess.run([sys.executable, '-B', TOOL] + args, cwd=T,
                       capture_output=True, text=True, env=env)
    lines = r.stdout.strip().split('\n') if r.stdout else []
    return (r.returncode, lines)

FAKE = os.path.join(T, 'fake.py')
put('fake.py', """import os, sys
args = ' '.join(sys.argv[1:])
print('ARGS ' + args)
li = sys.argv.index('-Label')
label = sys.argv[li + 1]
n = int(os.environ.get('FAKE_EXIT_' + label.replace('-', '_'), '0'))
print('JOB ' + label + ' DONE exit ' + str(n))
sys.exit(n)
""")

failures = []

def check(num, name, ok, detail=''):
    if ok:
        print('OK: check' + str(num) + ' ' + name)
    else:
        print('FAIL: check' + str(num) + ' ' + name + ' ' + str(detail))
        failures.append(num)

B3 = """model m1
window W1
check python -B suite.py
JOB a-1
brief b1.txt
workdir w1
test python -B t1.py
turns 12
minutes 7
note first job
GATE GOOD | w1 | python -c "print('GOOD')"
COPY d1 | w1/f.txt
REVIEW p.txt | o.txt
JOB a-2
brief b2.txt
workdir w2
test python -B t2.py
GATE GOOD | w2 | python -c "print('GOOD')"
JOB a-3
brief b3.txt
workdir w3
test python -B t3.py
note last
"""

TWOJOB = """model m1
JOB j-1
brief b1.txt
workdir w1
test python -B t1.py
JOB j-2
brief b2.txt
workdir w2
test python -B t2.py
"""

ONEJOB = """model m1
JOB j-1
brief b1.txt
workdir w1
test python -B t1.py
"""

# --- Setup batch files ---
put('b1.txt', 'brief 1')
put('b2.txt', 'brief 2')
put('b3.txt', 'brief 3')
put('w1/f.txt', 'copy test')
put('p.txt', 'prompt')

def job_line(lines, label):
    for ln in lines:
        if ln.startswith('STEP ') and ' JOB ' + label + ' ' in ln:
            return ln
    return ''

# --- Check 1: dry-run of B3 ---
put('batch.txt', B3)
rc, lines = rb([os.path.join(T, 'batch.txt'), '--dry-run'])
steps = [l for l in lines if l.startswith('STEP ')]
last = lines[-1] if lines else ''
check(1, 'dry-run exit 0', rc == 0, 'rc=' + str(rc))
check(1, 'plan last line', last == 'PLAN 7 steps, 3 jobs, model m1', last)
check(1, '7 STEP lines', len(steps) == 7, 'got ' + str(len(steps)))
numbered = [l.split()[1] for l in steps if len(l.split()) > 1]
check(1, 'steps numbered 1..7', numbered == [str(i) for i in range(1, 8)], str(numbered))

# --- Check 2: flags in B3 dry-run ---
a1 = job_line(lines, 'a-1')
a2 = job_line(lines, 'a-2')
a3 = job_line(lines, 'a-3')
check(2, 'a-1 has -KeepLoaded', ' -KeepLoaded ' in a1, a1[:80])
check(2, 'a-2 has -KeepLoaded', ' -KeepLoaded ' in a2, a2[:80])
check(2, 'a-3 no -KeepLoaded', ' -KeepLoaded ' not in a3, a3[:80])
check(2, 'a-1 no -AfterKeepLoaded', ' -AfterKeepLoaded ' not in a1, a1[:80])
check(2, 'a-2 has -AfterKeepLoaded', ' -AfterKeepLoaded ' in a2, a2[:80])
check(2, 'a-3 has -AfterKeepLoaded', ' -AfterKeepLoaded ' in a3, a3[:80])
check(2, 'CheckCmd only on a-3', ' -CheckCmd ' in a3 and ' -CheckCmd ' not in a1 and ' -CheckCmd ' not in a2, '')
if ' -CheckCmd ' in a3:
    idx = a3.find('-CheckCmd ')
    if idx >= 0:
        rest = a3[idx + 10:]
        if rest.startswith('"'):
            end = rest.find('"', 1)
            nv = rest[1:end] if end > 0 else rest[1:]
        else:
            nv = rest.split(' ')[0]
        check(2, 'CheckCmd value', nv == 'python -B suite.py', nv)
    else:
        check(2, 'CheckCmd value', False, 'not found')
for lbl, ln in [('a-1', a1), ('a-2', a2), ('a-3', a3)]:
    check(2, lbl + ' -Window W1', ' -Window W1 ' in ln, ln[:80])
    check(2, lbl + ' -Model m1', ' -Model m1 ' in ln, ln[:80])
    check(2, lbl + ' -StallMinutes 14', ' -StallMinutes 14 ' in ln, ln[:80])

# --- Check 3: defaults and values ---
check(3, 'a-1 -MaxTurns 12', ' -MaxTurns 12 ' in a1, a1[:100])
check(3, 'a-1 -MaxMinutes 7', ' -MaxMinutes 7 ' in a1, a1[:100])
check(3, 'a-1 -Note "first job"', ' -Note "first job"' in a1, a1[:120])
check(3, 'a-2 -MaxTurns 30', ' -MaxTurns 30 ' in a2, a2[:100])
check(3, 'a-2 -MaxMinutes 45', ' -MaxMinutes 45 ' in a2, a2[:100])
check(3, 'a-2 -Note ""', ' -Note ""' in a2, a2[:120])
pi = a1.find(' -PromptFile "')
if pi >= 0:
    pv = a1[pi + 13:].split('"')[0]
    tabs = os.path.abspath(T)
    check(3, 'PromptFile ends with b1.txt', pv.endswith('b1.txt'), pv)
    check(3, 'PromptFile starts with T', pv.startswith(tabs), pv)
    check(3, 'PromptFile uses os.sep', os.sep in pv, pv)

# --- Check 4: argument order on a-1 ---
order = ['-Window', '-PromptFile', '-WorkDir', '-Label', '-Model', '-MaxTurns',
         '-TestCmd', '-StallMinutes', '-MaxMinutes', '-KeepLoaded', '-Note']
positions = []
for flag in order:
    p = a1.find(' ' + flag + ' ')
    positions.append(p)
strict = all(positions[i] < positions[i + 1] for i in range(len(positions) - 1))
check(4, 'arg order strictly increasing', strict and all(p >= 0 for p in positions),
      str(positions))

# --- Check 5: options ---
rc, ln2 = rb([os.path.join(T, 'batch.txt'), '--dry-run', '--after-keep-loaded'])
a1o = job_line(ln2, 'a-1')
check(5, '--after-keep-loaded: a-1 has -AfterKeepLoaded', ' -AfterKeepLoaded ' in a1o, a1o[:80])

rc, ln3 = rb([os.path.join(T, 'batch.txt'), '--dry-run', '--keep-loaded-at-end'])
a3o = job_line(ln3, 'a-3')
check(5, '--keep-loaded-at-end: a-3 has -KeepLoaded', ' -KeepLoaded ' in a3o, a3o[:80])

put('one.txt', ONEJOB)
rc, ln4 = rb([os.path.join(T, 'one.txt'), '--dry-run'])
j1 = job_line(ln4, 'j-1')
check(5, 'single job: no -KeepLoaded', ' -KeepLoaded ' not in j1, j1[:80])
check(5, 'single job: no -AfterKeepLoaded', ' -AfterKeepLoaded ' not in j1, j1[:80])

rc, ln5 = rb([os.path.join(T, 'one.txt'), '--dry-run', '--after-keep-loaded', '--keep-loaded-at-end'])
j1b = job_line(ln5, 'j-1')
check(5, 'single+both: has -KeepLoaded', ' -KeepLoaded ' in j1b, j1b[:80])
check(5, 'single+both: has -AfterKeepLoaded', ' -AfterKeepLoaded ' in j1b, j1b[:80])

# --- Check 6: GATE / COPY / REVIEW plan lines ---
gate = next((l for l in lines if l.startswith('STEP 2 GATE ')), '')
copy = next((l for l in lines if l.startswith('STEP 3 COPY ')), '')
review = next((l for l in lines if l.startswith('STEP 4 REVIEW ')), '')
exp_gate = 'STEP 2 GATE w1 | python -c "print(\'GOOD\')" | wants GOOD'
check(6, 'GATE line', gate.strip() == exp_gate, gate)
exp_copy = 'STEP 3 COPY d1 | 1 files'
check(6, 'COPY line', copy.strip() == exp_copy, copy)
exp_rev = 'STEP 4 REVIEW p.txt -> o.txt'
check(6, 'REVIEW line', review.strip() == exp_rev, review)

# --- Check 7: parse errors ---
def parse_check(text, name, exp_line=None):
    put('pe.txt', text)
    rc, ln = rb([os.path.join(T, 'pe.txt'), '--dry-run'])
    has_step = any(l.startswith('STEP ') for l in ln)
    has_pe = any(l.startswith('PARSE ERROR line ') for l in ln)
    ok = rc == 2 and has_pe and not has_step
    if ok and exp_line is not None:
        ok = ('PARSE ERROR line ' + str(exp_line)) in ' '.join(ln)
    check(7, name, ok, 'rc=' + str(rc) + ' ' + str(ln[:2]))

parse_check('window W1\nJOB j\nbrief b\n', 'no model line')
parse_check('model m\nFOO\n', 'unknown word FOO', 2)
parse_check('model m\nJOB j\nworkdir w\ntest t\n', 'JOB without brief')
parse_check('model m\nwindow W\nturns 5\n', 'key outside JOB', 3)
parse_check('model m\nJOB j\nbrief b\nbrief b2\n', 'brief twice')
parse_check('model m\nwindow W\n', 'no JOB at all')

# --- Check 8: running with fake runner ---
env = {'UNSLOTH_API_KEY': 'x'}
put('two.txt', TWOJOB)
rc, ln = rb([os.path.join(T, 'two.txt'), '--runner', FAKE], env)
args_lines = [l for l in ln if l.startswith('ARGS ')]
check(8, 'exit 0', rc == 0, 'rc=' + str(rc))
last = ln[-1] if ln else ''
check(8, 'BATCH DONE 2 steps, 0 review failures', last == 'BATCH DONE 2 steps, 0 review failures', last)
check(8, 'two ARGS lines', len(args_lines) == 2, str(len(args_lines)))
j1_args = next((l for l in args_lines if '-Label j-1' in l), '')
j2_args = next((l for l in args_lines if '-Label j-2' in l), '')
check(8, 'j-1 has -KeepLoaded', ' -KeepLoaded ' in j1_args, j1_args[:100])
check(8, 'j-2 no -KeepLoaded', ' -KeepLoaded ' not in j2_args, j2_args[:100])

# --- Check 9: stop behavior ---
e2 = {'UNSLOTH_API_KEY': 'x', 'FAKE_EXIT_j_2': '1'}
rc, ln = rb([os.path.join(T, 'two.txt'), '--runner', FAKE], e2)
stop = next((l for l in ln if l.startswith('BATCH STOP at step ')), '')
check(9, 'j-2 fail: exit 3', rc == 3, 'rc=' + str(rc))
check(9, 'j-2 fail: STOP at step 2', 'BATCH STOP at step 2' in stop, stop)
check(9, 'j-2 fail: MODEL STILL LOADED', any('MODEL STILL LOADED' in l for l in ln), str(ln[-3:]))

e1 = {'UNSLOTH_API_KEY': 'x', 'FAKE_EXIT_j_1': '1'}
rc, ln = rb([os.path.join(T, 'two.txt'), '--runner', FAKE], e1)
stop = next((l for l in ln if l.startswith('BATCH STOP at step ')), '')
args_lines = [l for l in ln if l.startswith('ARGS ')]
check(9, 'j-1 fail: exit 3', rc == 3, 'rc=' + str(rc))
check(9, 'j-1 fail: STOP at step 1', 'BATCH STOP at step 1' in stop, stop)
check(9, 'j-1 fail: MODEL STILL LOADED', any('MODEL STILL LOADED' in l for l in ln), str(ln[-3:]))
check(9, 'j-1 fail: no j-2 ARGS', not any('-Label j-2' in l for l in args_lines), str(args_lines))

rc, ln = rb([os.path.join(T, 'one.txt'), '--runner', FAKE], {'UNSLOTH_API_KEY': 'x', 'FAKE_EXIT_j_1': '1'})
check(9, 'one job fail: exit 3', rc == 3, 'rc=' + str(rc))
check(9, 'one job fail: NO MODEL STILL LOADED', not any('MODEL STILL LOADED' in l for l in ln), str(ln[-3:]))

# --- Check 10: GATE fail, COPY fail, COPY success ---
put('gate.txt', """model m1
JOB j-1
brief b1.txt
workdir w1
test python -B t1.py
GATE NOPE | . | python -c "print('x')"
JOB j-2
brief b2.txt
workdir w2
test python -B t2.py
""")
rc, ln = rb([os.path.join(T, 'gate.txt'), '--runner', FAKE], {'UNSLOTH_API_KEY': 'x'})
stop = next((l for l in ln if l.startswith('BATCH STOP at step ')), '')
check(10, 'GATE fail: exit 3', rc == 3, 'rc=' + str(rc))
check(10, 'GATE fail: STOP at step 2', 'BATCH STOP at step 2' in stop, stop)
check(10, 'GATE fail: MODEL STILL LOADED', any('MODEL STILL LOADED' in l for l in ln), str(ln[-3:]))
check(10, 'GATE fail: j-2 never ran', not any('-Label j-2' in l for l in ln if l.startswith('ARGS ')), '')

put('copymiss.txt', """model m1
COPY missing | nonexist.txt
""")
rc, ln = rb([os.path.join(T, 'copymiss.txt')])
check(10, 'COPY missing: exit 2', rc == 2, 'rc=' + str(rc))

put('copyok.txt', """model m1
JOB j-1
brief b1.txt
workdir w1
test python -B t1.py
COPY dest | w1/f.txt
""")
rc, ln = rb([os.path.join(T, 'copyok.txt'), '--runner', FAKE], {'UNSLOTH_API_KEY': 'x'})
copied = os.path.exists(os.path.join(T, 'dest', 'f.txt'))
check(10, 'COPY ok: file copied', copied, 'dest/f.txt exists=' + str(copied))

# --- Check 11: no API key ---
env_nokey = os.environ.copy()
env_nokey.pop('UNSLOTH_API_KEY', None)
r = subprocess.run([sys.executable, '-B', TOOL, os.path.join(T, 'two.txt'), '--runner', FAKE],
                   cwd=T, capture_output=True, text=True, env=env_nokey)
ln = r.stdout.strip().split('\n') if r.stdout else []
check(11, 'no key: exit 4', r.returncode == 4, 'rc=' + str(r.returncode))
check(11, 'no key: BATCH STOP message', any('BATCH STOP: UNSLOTH_API_KEY not set' in l for l in ln), str(ln[:3]))
check(11, 'no key: no ARGS line', not any(l.startswith('ARGS ') for l in ln), str(ln[:5]))

# --- Check 12: STUDIO ---
FAKE_STUDIO = os.path.join(T, 'fake_studio.py')
write('fake_studio.py', """import os, sys
print('STUDIO ARGS ' + ' '.join(sys.argv[1:]))
n = int(os.environ.get('FAKE_STUDIO_EXIT', '0'))
sys.exit(n)
""")
os.environ['KINMERE_STUDIO_JOB'] = FAKE_STUDIO
KEYX = {'UNSLOTH_API_KEY': 'x'}

STU = """model m1
window W1
STUDIO s-1
brief b1.txt
workdir w1
outputs a.py|b.py
"""
put('stu.txt', STU)
rc, ln = rb([os.path.join(T, 'stu.txt'), '--dry-run'], KEYX)
stu = next((l for l in ln if l.startswith('STEP 1 STUDIO ')), '')
check(12, 'plan line', stu == 'STEP 1 STUDIO s-1 | 0 files -> a.py,b.py | web no', stu)
check(12, 'PLAN 1 steps 0 jobs', 'PLAN 1 steps, 0 jobs, model m1' in ln, str(ln[-1:]))

def stu_args(ln, label):
    for l in ln:
        if l.startswith('STUDIO ARGS ') and '--label ' + label + ' ' in l:
            return l
    return ''

rc, ln = rb([os.path.join(T, 'stu.txt')], KEYX)
sa = stu_args(ln, 's-1')
toks = sa.split(' ')[1:] if sa else []
check(12, 'exit 0 done', any(l.startswith('BATCH DONE') for l in ln), str(ln[-2:]))
check(12, 'default tokens', '--tokens' in toks and toks[toks.index('--tokens') + 1] == '30000', sa[:120])
check(12, 'default web no', '--web' in toks and toks[toks.index('--web') + 1] == 'no', sa[:120])
check(12, 'default minutes', '--minutes' in toks and toks[toks.index('--minutes') + 1] == '45', sa[:120])
check(12, 'files empty', '--files' in toks and toks[toks.index('--files') + 1] == '', sa[:120])
check(12, 'lessons path', os.path.abspath(os.path.join(T, 'PROJECTS', 'team-lessons',
      'lessons.md')) in sa, sa[:120])
check(12, 'proposed path', os.path.abspath(os.path.join(T, 'PROJECTS', 'team-lessons',
      'proposed')) in sa, sa[:120])
check(12, 'prompt-file abs b1.txt', '--prompt-file ' in sa and
      sa.split('--prompt-file ')[1].split(' --workdir')[0].endswith('b1.txt'), sa[:200])

def stu_parse(text, name, exp=None):
    write('sp.txt', text)
    rc, ln = rb([os.path.join(T, 'sp.txt'), '--dry-run'])
    ok = rc == 2 and any(l.startswith('PARSE ERROR') for l in ln)
    if exp is not None:
        ok = ok and any(exp in l for l in ln)
    check(12, name, ok, str(ln[:3]))

STU_FULL = 'model m1\nSTUDIO s-1\nbrief b1.txt\ntask t1.txt\nreview r1.txt\n' \
           'workdir w1\noutputs a.py|b.py\n'
for key in ('brief', 'task', 'review', 'workdir', 'outputs'):
    body = [l for l in STU_FULL.splitlines() if not l.startswith(key + ' ')]
    stu_parse('\n'.join(body) + '\n', 'STUDIO missing ' + key, 'missing required key ' + key)

stu_parse(STU + 'test x\n', 'test key refused', "unknown word 'test' inside STUDIO s-1")
STU_T = 'model m1\nSTUDIO s-1\nbrief b1.txt\nworkdir w1\ntokens %s\noutputs a.py|b.py\n'
for v, good in (('999', False), ('60001', False), ('1000', True), ('60000', True)):
    put('st.txt', STU_T % v)
    rc, ln = rb([os.path.join(T, 'st.txt'), '--dry-run'], KEYX)
    if good:
        check(12, 'tokens ' + v + ' ok', rc == 0, str(ln[:2]))
    else:
        check(12, 'tokens ' + v + ' refused', rc == 2 and any(l.startswith('PARSE ERROR') for l in ln),
              str(ln[:2]))

stu_parse(STU + 'web maybe\n', 'web maybe refused', "web value 'maybe' must be yes or no")

write('w1/d.txt', 'in root')
put('sf.txt', 'model m1\nSTUDIO f-1\nbrief b1.txt\nworkdir w1\nfiles w1/d.txt\noutputs a.py|b.py\n')
rc, ln = rb([os.path.join(T, 'sf.txt'), '--dry-run'], KEYX)
check(12, 'plan files count', any(l == 'STEP 1 STUDIO f-1 | 1 files -> a.py,b.py | web no'
      for l in ln), str(ln[:3]))
put('sf2.txt', 'model m1\nSTUDIO f-2\nbrief b1.txt\nworkdir w1\nfiles ../evil.py\noutputs a.py|b.py\n')
rc, ln = rb([os.path.join(T, 'sf2.txt'), '--dry-run'], KEYX)
check(12, 'file outside ROOT exit 2', rc == 2 and any('outside ROOT' in l for l in ln), str(ln[:3]))

write('gt.txt', 'task 1')
write('sg.txt', 'model m1\nSTUDIO g-1\nbrief b1.txt\ntask gt.txt\nreview rg.txt\n'
      'workdir w1\noutputs o.txt\n')
rc, ln = rb([os.path.join(T, 'sg.txt'), '--dry-run'], KEYX)
check(12, 'review guard exit 6', rc == 6 and any('REVIEW GUARD' in l and ' STUDIO ' in l for l in ln),
      str(ln[:4]))

STU_ONE = 'model m1\nSTUDIO s-1\nbrief b1.txt\nworkdir w1\nminutes 10\noutputs a.py|b.py\n'
put('stuone.txt', STU_ONE)
rc, ln = rb([os.path.join(T, 'stuone.txt')], KEYX)
book = next((l for l in ln if l.startswith('BOOK ')), '')
check(12, 'STUDIO-only books', '+15 min' in book, book)
check(12, 'GPU released', any(l == 'GPU released' for l in ln), str(ln[-3:]))
check(12, 'RELEASE line', any(l.startswith('RELEASE ') for l in ln), str(ln[-3:]))

for v in ('0', '1', '5', '3'):
    rc, ln = rb([os.path.join(T, 'stu.txt')], dict(KEYX, FAKE_STUDIO_EXIT=v))
    stop = next((l for l in ln if l.startswith('BATCH STOP at step ')), '')
    loaded = any('MODEL STILL LOADED' in l for l in ln)
    if v == '0':
        check(12, 'fake exit 0 ok', rc == 0 and loaded and not stop, 'rc=' + str(rc))
    else:
        check(12, 'fake exit ' + v + ' stop', rc == 3 and 'studio exit ' + v in stop, 'rc=' + str(rc) + ' ' + stop)
        check(12, 'fake exit ' + v + ' loaded', loaded == (v != '3'), str(ln[-3:]))

STU_TWO = 'model m1\nSTUDIO s-1\nbrief b1.txt\nworkdir w1\noutputs a.py|b.py\n' \
          'STUDIO s-2\nbrief b2.txt\nworkdir w1\noutputs c.py|d.py\n'
put('stutwo.txt', STU_TWO)
rc, ln = rb([os.path.join(T, 'stutwo.txt')], KEYX)
check(12, 'two STUDIO: first no own-model', '--own-model' not in stu_args(ln, 's-1'), stu_args(ln, 's-1')[:150])
check(12, 'two STUDIO: second own-model', '--own-model' in stu_args(ln, 's-2'), stu_args(ln, 's-2')[:150])

# the arguments run_batch hands over must be read back the same by the real studio_job.py
sys.path.insert(0, HERE)
import studio_job
write('w1/e.txt', 'second file')
write('echo_studio.py', "import json, sys\nprint('ARGV ' + json.dumps(sys.argv[1:]))\n")
put('sj.txt', 'model m1\nSTUDIO j-1\nbrief b1.txt\nworkdir w1\nfiles w1/d.txt|w1/e.txt\noutputs a.py|b.py\n')
rc, ln = rb([os.path.join(T, 'sj.txt')], dict(KEYX, KINMERE_STUDIO_JOB=os.path.join(T, 'echo_studio.py')))
got = next((l for l in ln if l.startswith('ARGV ')), 'ARGV []')
import json
opts = studio_job.parse_args(json.loads(got[5:])) or dict(files=[], outputs=[])
check(12, 'real studio_job reads files', [os.path.basename(f) for f in opts['files']] == ['d.txt', 'e.txt']
      and all(os.path.isfile(f) for f in opts['files']), str(opts['files']))
check(12, 'real studio_job reads outputs', opts['outputs'] == ['a.py', 'b.py'], str(opts['outputs']))

missing = os.path.join(T, 'no_studio.py')
rc, ln = rb([os.path.join(T, 'stu.txt')], dict(KEYX, KINMERE_STUDIO_JOB=missing))
check(12, 'missing script stops', rc == 3 and any(l == 'BATCH STOP at step 1: studio script missing: '
      + missing for l in ln), str(ln[-3:]))
shutil.rmtree(T, ignore_errors=True)
if failures:
    print('FAILED ' + str(len(failures)))
    sys.exit(1)
else:
    print('BT PROOF OK')
