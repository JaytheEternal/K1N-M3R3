# test_run_job_priority.py - proves spec-T5 PROOF part.
import os, sys, csv, time, json, threading, shutil, subprocess, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
BOM = b'\xef\xbb\xbf'
RESULTS = []
CURRENT_OUT = ['']

def rep(case, cond, got, want):
    if cond:
        print('OK: ' + case)
        RESULTS.append(True)
    else:
        print('FAIL: ' + case + ' ' + repr(got) + ' vs ' + repr(want))
        if CURRENT_OUT[0]:
            print('--- output tail ' + case + ' ---')
            for ln in CURRENT_OUT[0][-40:]:
                print(ln)
            print('--- end ' + case + ' ---')
        RESULTS.append(False)

def write_booking(path, lines):
    body = '# GPU booking (test)\r\n'
    for ln in lines:
        body += ln + '\r\n'
    with open(path, 'wb') as f:
        f.write(BOM + body.encode('utf-8'))

def booking_bytes(d):
    with open(os.path.join(d, 'booking.md'), 'rb') as f:
        return f.read()

RUNNER_TEXT = ("param($PromptFile,$WorkDir,$Label,$Role,$Model,$MaxTurns,$TestCmd,$StallMinutes,$MaxMinutes)\r\n"
 "Add-Content -LiteralPath (Join-Path $WorkDir 'seen.txt') -Value (Get-Content -Raw -LiteralPath '__BK__')\r\n"
 "exit 0\r\n")

AFTER_TEXT = "param($Label,$Note,$ReleaseBooking,$TestFile,$ApprovedTest)\r\nexit 0\r\n"

def setup(d, booking_lines):
    with open(os.path.join(d, 'brief.txt'), 'w') as f:
        f.write('test brief\r\n')
    write_booking(os.path.join(d, 'booking.md'), booking_lines)
    art = RUNNER_TEXT.replace('__BK__', os.path.join(d, 'booking.md'))
    with open(os.path.join(d, 'fake_runner.ps1'), 'w') as f:
        f.write(art)
    with open(os.path.join(d, 'fake_after.ps1'), 'w') as f:
        f.write(AFTER_TEXT)

def run_script(script, args, timeout=120, on_line=None):
    cmd = ['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', script] + args
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    lines = []
    def rd():
        for ln in proc.stdout:
            lines.append(ln.rstrip('\n'))
            if on_line:
                on_line(lines[-1])
    t = threading.Thread(target=rd, daemon=True)
    t.start()
    t.join(timeout)
    rc = None
    if t.is_alive():
        proc.kill()
        rc = -99
    else:
        rc = proc.wait()
    return rc, lines

def run_job(d, label, extra=None, nostudio=True, timeout=120, on_line=None):
    args = ['-Window', 'KTEST',
            '-PromptFile', os.path.join(d, 'brief.txt'),
            '-WorkDir', d, '-Label', label, '-Model', 'fake-model',
            '-RunnerScript', os.path.join(d, 'fake_runner.ps1'),
            '-AfterRunScript', os.path.join(d, 'fake_after.ps1'),
            '-BookingFile', os.path.join(d, 'booking.md'),
            '-PriorityFile', os.path.join(d, 'prio.txt'),
            '-RunsCsv', os.path.join(d, 'runs.csv'),
            '-SkipLint', '-PollSeconds', '1']
    if extra and '-GraceSeconds' in extra:
        pass
    else:
        args.append('-GraceSeconds')
        args.append('2')
    if nostudio:
        args.append('-NoStudio')
    if extra:
        args = args + extra
    return run_script(os.path.join(HERE, 'run-job-priority.ps1'), args,
                      timeout=timeout, on_line=on_line)

def run_stop(d, args):
    full = args + ['-BookingFile', os.path.join(d, 'booking.md'),
                   '-RunsCsv', os.path.join(d, 'runs.csv')]
    return run_script(os.path.join(HERE, 'stop-job.ps1'), full)

CSV_HEADER = '"when_est","label","role","model","exit","watcher","secs","turns","in_new","in_cached","out_tokens","tool_errors","subtype","test_cmd","notes"'

def write_runs(path, rows):
    body = CSV_HEADER + '\r\n'
    for r in rows:
        body += ','.join(['"' + c + '"' for c in r]) + '\r\n'
    with open(path, 'wb') as f:
        f.write(body.encode('utf-8'))

def read_runs(path):
    with open(path, 'r', encoding='utf-8-sig', newline='') as f:
        rows = list(csv.reader(f))
    return rows[0], rows[1:]

def case1():
    d = tempfile.mkdtemp(prefix='t5c1_')
    try:
        setup(d, [])
        start = booking_bytes(d)
        rc, out = run_job(d, 't5-c1')
        CURRENT_OUT[0] = out
        txt = '\n'.join(out)
        first = ''
        sp = os.path.join(d, 'seen.txt')
        if os.path.exists(sp):
            with open(sp, 'r', encoding='utf-8-sig', errors='replace') as f:
                for ln in f.read().splitlines():
                    if ln.startswith('KTEST | fake-model |'):
                        first = ln
                        break
        good = rc == 0 and 'STOP HELP:' in txt \
            and first.startswith('KTEST | fake-model |') and booking_bytes(d) == start
        rep('1', good, 'rc=' + str(rc), 'rc=0, STOP HELP, seen line, booking same')
    finally:
        shutil.rmtree(d, ignore_errors=True)

def case2():
    d = tempfile.mkdtemp(prefix='t5c2_')
    try:
        setup(d, ['BOT | m | x | y | ACTIVE since 3:38 AM'])
        start = booking_bytes(d)
        rc, out = run_job(d, 't5-c2', extra=['-WaitMinutes', '0'])
        txt = '\n'.join(out)
        good = rc == 3 and 'BUSY BOT |' in txt and booking_bytes(d) == start \
            and not os.path.exists(os.path.join(d, 'seen.txt'))
        rep('2', good, 'rc=' + str(rc), 'rc=3, BUSY BOT, booking same, no seen.txt')
    finally:
        shutil.rmtree(d, ignore_errors=True)

def idle_case(line, tag):
    d = tempfile.mkdtemp(prefix='t5c' + tag + '_')
    try:
        setup(d, ['BOT | m | x | y | ' + line])
        start = booking_bytes(d)
        rc, out = run_job(d, 't5-c' + tag)
        good = rc == 0 and booking_bytes(d) == start
        rep(tag, good, 'rc=' + str(rc), 'rc=0, booking same')
    finally:
        shutil.rmtree(d, ignore_errors=True)

def case3():
    idle_case('IDLE since 4:00 AM', '3')

def case3b():
    idle_case('idle until ~5 AM', '3b')

def case3c():
    idle_case('Idle Since 4', '3c')

def rewrite_without_bot(d, prefix='BOT |'):
    bp = os.path.join(d, 'booking.md')
    with open(bp, 'rb') as f:
        raw = f.read()
    text = raw.decode('utf-8-sig')
    kept = []
    for p in text.split('\r\n'):
        if p != '' and not p.startswith(prefix):
            kept.append(p)
    body = '# GPU booking (test)\r\n'
    for p in kept:
        body += p + '\r\n'
    with open(bp, 'wb') as f:
        f.write(BOM + body.encode('utf-8'))

def case4():
    d = tempfile.mkdtemp(prefix='t5c4_')
    try:
        setup(d, ['BOT | m | x | y | ACTIVE since 3:38 AM'])
        th = threading.Thread(target=lambda: (time.sleep(3), rewrite_without_bot(d)))
        th.daemon = True
        th.start()
        rc, out = run_job(d, 't5-c4', extra=['-WaitMinutes', '1'])
        txt = '\n'.join(out)
        good = rc == 0 and 'WAIT' in txt and 'FREE after' in txt
        rep('4', good, 'rc=' + str(rc), 'rc=0 with WAIT and FREE after')
    finally:
        shutil.rmtree(d, ignore_errors=True)

def case4b():
    d = tempfile.mkdtemp(prefix='t5c4b_')
    try:
        setup(d, ['BOT | m | x | y | ACTIVE since 3:38 AM'])
        start = booking_bytes(d)
        t0 = time.time()
        rc, out = run_job(d, 't5-c4b', extra=['-WaitMinutes', '0'], timeout=10)
        el = time.time() - t0
        txt = '\n'.join(out)
        good = rc == 3 and el < 10 and 'BUSY' in txt and booking_bytes(d) == start
        rep('4b', good, 'rc=' + str(rc) + ' secs=' + str(round(el, 1)), 'rc=3 in under 10 s')
    finally:
        shutil.rmtree(d, ignore_errors=True)

def case5():
    d = tempfile.mkdtemp(prefix='t5c5_')
    try:
        setup(d, [])
        sj = os.path.join(d, 's.json')
        obj = dict(model_identifier='other-model')
        with open(sj, 'w') as f:
            json.dump(obj, f)
        rc, out = run_job(d, 't5-c5', extra=['-StatusJson', sj])
        txt = '\n'.join(out)
        good = rc == 3 and 'BUSY model other-model' in txt
        rep('5', good, 'rc=' + str(rc), 'rc=3 with BUSY model other-model')
    finally:
        shutil.rmtree(d, ignore_errors=True)

def case5b():
    d = tempfile.mkdtemp(prefix='t5c5b_')
    try:
        setup(d, [])
        sj = os.path.join(d, 's.json')
        obj = dict(model_identifier='other-model')
        with open(sj, 'w') as f:
            json.dump(obj, f)
        rc, out = run_job(d, 't5-c5b', extra=['-StatusJson', sj, '-AfterKeepLoaded'])
        good = rc == 0
        rep('5b', good, 'rc=' + str(rc), 'rc=0')
    finally:
        shutil.rmtree(d, ignore_errors=True)

def case5c():
    d = tempfile.mkdtemp(prefix='t5c5c_')
    try:
        setup(d, [])
        sj = os.path.join(d, 's.json')
        obj = dict(model_identifier='')
        with open(sj, 'w') as f:
            json.dump(obj, f)
        rc, out = run_job(d, 't5-c5c', extra=['-StatusJson', sj])
        good = rc == 0
        rep('5c', good, 'rc=' + str(rc), 'rc=0')
    finally:
        shutil.rmtree(d, ignore_errors=True)

def case5d():
    d = tempfile.mkdtemp(prefix='t5c5d_')
    try:
        setup(d, [])
        sj = os.path.join(d, 's.json')
        obj = dict(model_identifier='other-model')
        with open(sj, 'w') as f:
            json.dump(obj, f)
        rc, out = run_job(d, 't5-c5d', extra=['-StatusJson', sj], nostudio=False)
        txt = '\n'.join(out)
        good = rc == 2 and 'ERROR -StatusJson' in txt
        rep('5d', good, 'rc=' + str(rc), 'rc=2 with ERROR -StatusJson')
    finally:
        shutil.rmtree(d, ignore_errors=True)

def prio_case(tag, prio, want_grace, want_none=False):
    d = tempfile.mkdtemp(prefix='t5c' + tag + '_')
    try:
        setup(d, [])
        if prio is not None:
            with open(os.path.join(d, 'prio.txt'), 'w') as f:
                f.write(prio + '\r\n')
        rc, out = run_job(d, 't5-c' + tag)
        txt = '\n'.join(out)
        has_grace = 'GRACE' in txt
        good = rc == 0 and has_grace == want_grace
        if want_grace:
            good = good and 'GRACE 2 s' in txt
        if want_none:
            good = good and 'PRIORITY none' in txt
        rep(tag, good, 'rc=' + str(rc) + ' grace=' + str(has_grace),
            'rc=0 grace=' + str(want_grace))
    finally:
        shutil.rmtree(d, ignore_errors=True)

def case6():
    prio_case('6', 'OTHERWIN', True)

def case6b():
    prio_case('6b', 'KTEST', False)

def case6c():
    prio_case('6c', None, False, want_none=True)

def case6d():
    d = tempfile.mkdtemp(prefix='t5c6d_')
    try:
        setup(d, [])
        with open(os.path.join(d, 'prio.txt'), 'w') as f:
            f.write('OTHERWIN\r\n')
        bp = os.path.join(d, 'booking.md')
        seen_grace = [False]

        def add_line():
            with open(bp, 'rb') as f:
                raw = f.read()
            text = raw.decode('utf-8-sig')
            if text and not text.endswith('\r\n'):
                text += '\r\n'
            text += 'OTHERWIN | m | x | y | job\r\n'
            with open(bp, 'wb') as f:
                f.write(BOM + text.encode('utf-8'))
            time.sleep(4)
            rewrite_without_bot(d, prefix='OTHERWIN |')

        def on_line(ln):
            if not seen_grace[0] and ln.startswith('GRACE'):
                seen_grace[0] = True
                th = threading.Thread(target=add_line, daemon=True)
                th.start()

        rc, out = run_job(d, 't5-c6d',
                          extra=['-WaitMinutes', '1', '-GraceSeconds', '3'],
                          on_line=on_line)
        CURRENT_OUT[0] = out
        def first_idx(pred, lines, start):
            for i in range(start, len(lines)):
                if pred(lines[i]):
                    return i
            return -1
        i1 = first_idx(lambda l: l.startswith('GRACE'), out, 0)
        i2 = first_idx(lambda l: l.startswith('WAIT'), out, i1 + 1) if i1 >= 0 else -1
        i3 = first_idx(lambda l: l.startswith('GRACE'), out, i2 + 1) if i2 >= 0 else -1
        i4 = first_idx(lambda l: l.startswith('FREE after'), out, i3 + 1) if i3 >= 0 else -1
        good = rc == 0 and seen_grace[0] and i1 >= 0 and i2 > i1 and i3 > i2 and i4 > i3
        rep('6d', good, 'rc=' + str(rc) + ' idx=' + str([i1, i2, i3, i4]),
            'rc=0 with GRACE, WAIT, GRACE, FREE after in order')
    finally:
        shutil.rmtree(d, ignore_errors=True)

def case7():
    d = tempfile.mkdtemp(prefix='t5s7_')
    try:
        setup(d, ['KTEST | qwen4-32k | a | b | t5-s7',
                  'KTEST | qwen4-32k | a | b | other-label',
                  'BOT | m | a | b | t5-s7'])
        write_runs(os.path.join(d, 'runs.csv'), [])
        rc, out = run_stop(d, ['-Window', 'KTEST', '-Label', 't5-s7', '-NoStudio'])
        txt = '\n'.join(out)
        expect = BOM + ('# GPU booking (test)\r\n'
                        + 'KTEST | qwen4-32k | a | b | other-label\r\n'
                        + 'BOT | m | a | b | t5-s7\r\n').encode('utf-8')
        good = rc == 0 and 'RELEASE KTEST | qwen4-32k | a | b | t5-s7' in txt \
            and booking_bytes(d) == expect
        rep('7', good, 'rc=' + str(rc), 'rc=0, RELEASE line, booking = header + 2 lines')
    finally:
        shutil.rmtree(d, ignore_errors=True)

def case8():
    d = tempfile.mkdtemp(prefix='t5s8_')
    try:
        setup(d, ['KTEST | x | a | b | other-label'])
        start = booking_bytes(d)
        rc, out = run_stop(d, ['-Window', 'KTEST', '-Label', 't5-s8', '-NoStudio'])
        txt = '\n'.join(out)
        good = 'NO LINE for t5-s8' in txt \
            and 'UNLOAD skipped: no booking line' in txt \
            and booking_bytes(d) == start
        rep('8', good, 'rc=' + str(rc), 'NO LINE for t5-s8, booking unchanged, UNLOAD skipped')
    finally:
        shutil.rmtree(d, ignore_errors=True)

def case9():
    d = tempfile.mkdtemp(prefix='t5s9_')
    try:
        setup(d, ['KTEST | qwen4-32k | a | b | t5-s9'])
        write_runs(os.path.join(d, 'runs.csv'), [])
        rp = os.path.join(d, 'runs.csv')
        rc, out = run_stop(d, ['-Window', 'KTEST', '-Label', 't5-s9', '-NoStudio',
                               '-Who', 'Owner', '-Reason', 'test'])
        CURRENT_OUT[0] = out
        txt = '\n'.join(out)
        good = rc == 0 and 'ROW added' in txt
        if good:
            hdr, rows = read_runs(rp)
            good = len(rows) >= 1
            if good:
                r = rows[-1]
                good = (r[hdr.index('label')] == 't5-s9' and r[hdr.index('exit')] == 'stopped'
                        and r[hdr.index('model')] == 'qwen4-32k'
                        and r[hdr.index('notes')].startswith('BACKFILLED: STOPPED by Owner'))
        rep('9', good, 'rc=' + str(rc), 'rc=0, ROW added with right fields')
    finally:
        shutil.rmtree(d, ignore_errors=True)

def case9b():
    d = tempfile.mkdtemp(prefix='t5s9b_')
    try:
        setup(d, ['KTEST | qwen4-32k | a | b | other-label'])
        rp = os.path.join(d, 'runs.csv')
        write_runs(rp, [['2026-12-12 10:00', 't5-s9', 'run', 'qwen4-32k', '0',
                         'watcher', '1', '2', '', '', '100', '', 'ok', 'cmd', 'x']])
        before = open(rp, 'rb').read()
        rc, out = run_stop(d, ['-Window', 'KTEST', '-Label', 't5-s9', '-NoStudio'])
        txt = '\n'.join(out)
        good = 'ROW exists' in txt and open(rp, 'rb').read() == before
        rep('9b', good, 'rc=' + str(rc), 'ROW exists, runs.csv unchanged')
    finally:
        shutil.rmtree(d, ignore_errors=True)

def start_leftover(arg):
    return subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)', arg])

def wait_dead(proc, secs=5):
    end = time.time() + secs
    while time.time() < end:
        if proc.poll() is not None:
            return True
        time.sleep(0.2)
    return False

def case10():
    d = tempfile.mkdtemp(prefix='t5s10_')
    proc = start_leftover('t5-s10-leftover')
    try:
        setup(d, ['KTEST | qwen4-32k | a | b | t5-s10'])
        time.sleep(1)
        rc, out = run_stop(d, ['-Window', 'KTEST', '-Label', 't5-s10-leftover', '-NoStudio'])
        CURRENT_OUT[0] = out
        txt = '\n'.join(out)
        alive = proc.poll() is None
        good1 = ('LEFTOVER ' + str(proc.pid) + ' parent') in txt and alive
        rc2, out2 = run_stop(d, ['-Window', 'KTEST', '-Label', 't5-s10-leftover',
                                 '-NoStudio', '-Kill'])
        txt2 = '\n'.join(out2)
        dead = wait_dead(proc, 5)
        good2 = ('KILLED ' + str(proc.pid)) in txt2 and dead
        good = good1 and good2
        rep('10', good, 'run1=' + str(good1) + ' run2=' + str(good2),
            'LEFTOVER listed + alive, then KILLED + dead within 5 s')
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        shutil.rmtree(d, ignore_errors=True)

def case10b():
    d = tempfile.mkdtemp(prefix='t5s10b_')
    proc = start_leftover('t5-s10-leftoverX')
    try:
        setup(d, ['KTEST | qwen4-32k | a | b | t5-s10'])
        time.sleep(1)
        rc, out = run_stop(d, ['-Window', 'KTEST', '-Label', 't5-s10-leftover', '-NoStudio'])
        txt = '\n'.join(out)
        good = 'LEFTOVER' not in txt
        rep('10b', good, 'LEFTOVER' in txt, 'no LEFTOVER for token mismatch')
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        shutil.rmtree(d, ignore_errors=True)

def case10c():
    d = tempfile.mkdtemp(prefix='t5s10c_')
    try:
        setup(d, ['KTEST | qwen4-32k | a | b | t5-s10'])
        rc, out = run_stop(d, ['-Window', 'KTEST', '-Label', 'ab', '-NoStudio', '-Kill'])
        txt = '\n'.join(out)
        good = 'KILL refused: label too short' in txt
        rep('10c', good, 'rc=' + str(rc), 'KILL refused: label too short')
    finally:
        shutil.rmtree(d, ignore_errors=True)

def case10d():
    d = tempfile.mkdtemp(prefix='t5s10d_')
    try:
        write_booking(os.path.join(d, 'booking.md'),
                      ['KTEST | qwen4-32k | a | b | t5-s10d-anc'])
        rp = os.path.join(d, 'runs.csv')
        write_runs(rp, [])
        inner = ('powershell.exe -NoProfile -ExecutionPolicy Bypass -File "' +
                 os.path.join(HERE, 'stop-job.ps1') +
                 '" -Window KTEST -Label t5-s10d-anc -NoStudio -Kill -BookingFile "' +
                 os.path.join(d, 'booking.md') + '" -RunsCsv "' + rp + '"')
        proc = subprocess.run(['powershell.exe', '-NoProfile', '-Command', inner],
                              capture_output=True, text=True, timeout=120)
        CURRENT_OUT[0] = proc.stdout.splitlines()
        lines = CURRENT_OUT[0]
        no_left = not any(l.startswith('LEFTOVER') for l in lines)
        no_kill = not any(l.startswith('KILLED') for l in lines)
        good = proc.returncode == 0 and no_left and no_kill
        rep('10d', good, 'rc=' + str(proc.returncode),
            'rc=0, no LEFTOVER line, no KILLED line')
    finally:
        shutil.rmtree(d, ignore_errors=True)

def case10e():
    d = tempfile.mkdtemp(prefix='t5s10e_')
    proc = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)',
                             't5-s10e-left', '-NoStudio'])
    try:
        setup(d, ['KTEST | qwen4-32k | a | b | t5-s10e'])
        time.sleep(1)
        rc, out = run_stop(d, ['-Window', 'KTEST', '-Label', 't5-s10e-left', '-NoStudio'])
        CURRENT_OUT[0] = out
        txt = '\n'.join(out)
        good = rc == 0 and ('LEFTOVER ' + str(proc.pid) + ' parent') in txt and proc.poll() is None
        rep('10e', good, 'rc=' + str(rc),
            'rc=0, LEFTOVER listed with that pid, process still alive (no -Kill)')
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        shutil.rmtree(d, ignore_errors=True)

def main():
    cases = [('1', case1), ('2', case2), ('3', case3), ('3b', case3b), ('3c', case3c),
             ('4', case4), ('4b', case4b), ('5', case5), ('5b', case5b), ('5c', case5c),
             ('5d', case5d), ('6', case6), ('6b', case6b), ('6c', case6c), ('6d', case6d),
             ('7', case7), ('8', case8), ('9', case9), ('9b', case9b),
             ('10', case10), ('10b', case10b), ('10c', case10c), ('10d', case10d),
             ('10e', case10e)]
    for name, fn in cases:
        try:
            fn()
        except Exception as e:
            rep(name, False, repr(e), 'no exception')
    if len(RESULTS) > 0 and all(RESULTS):
        print('RUN JOB PRIORITY OK')
        sys.exit(0)
    sys.exit(1)

if __name__ == '__main__':
    main()
