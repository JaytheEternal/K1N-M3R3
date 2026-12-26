import os
import sys
import csv
import shutil
import tempfile
import kin_tmp; kin_tmp.use()
import globe_cpu as gc
import savegame
import baseline_run as br


def params():
    return gc.GlobeParams(N=16, F=4, n0=300, capacity=60000, seed=5,
                          sun_total=600.0, brains=1, brain_H=16)


def make_dir():
    d = tempfile.mkdtemp()
    os.makedirs(os.path.join(d, 'saves'), exist_ok=True)
    return d


def read_csv(path):
    f = open(path, 'r', newline='')
    try:
        return list(csv.reader(f))
    finally:
        f.close()


def eaten_rows(path):
    rows = read_csv(path)
    out = []
    for r in rows[1:]:
        out.append((int(r[0]), int(r[1]), int(r[2]), int(r[3])))
    return out


def log_alive(path):
    rows = read_csv(path)
    head = rows[0]
    it = head.index('t')
    ia = head.index('n_alive')
    out = {}
    for r in rows[1:]:
        out[int(r[it])] = int(r[ia])
    return out


def alive_count(w):
    parts = w.get_parts()
    return int((parts[gc.ROW_ALIVE, :] == 1).sum())


def test_rf1_header():
    d = make_dir()
    try:
        w = savegame.make('gpu', params())
        br.run(w, 100, os.path.join(d, 'log.csv'),
               os.path.join(d, 'saves'), 25, 1000, quiet=True)
        ep = os.path.join(d, 'eaten.csv')
        if not os.path.exists(ep):
            raise Exception('eaten.csv missing')
        rows = read_csv(ep)
        want = ['t', 'n_alive', 'steps', 'eaten_q']
        if rows[0] != want:
            raise Exception('first line got ' + repr(rows[0]) +
                            ' want ' + repr(want))
        if list(br.EATEN_COLUMNS) != want:
            raise Exception('EATEN_COLUMNS got ' +
                            repr(list(br.EATEN_COLUMNS)) +
                            ' want ' + repr(want))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_rf1_rows_exact():
    d = make_dir()
    try:
        p = params()
        w = savegame.make('gpu', p)
        w2 = savegame.make('gpu', p)
        br.run(w, 100, os.path.join(d, 'log.csv'),
               os.path.join(d, 'saves'), 25, 1000, quiet=True)
        sums = []
        acc = 0
        for i in range(100):
            L = w2.step()
            acc += int(L['absorbed'])
            if (i + 1) % 25 == 0:
                sums.append(acc)
                acc = 0
        rows = eaten_rows(os.path.join(d, 'eaten.csv'))
        ts = [25, 50, 75, 100]
        got_ts = [r[0] for r in rows]
        if got_ts != ts:
            raise Exception('ts got ' + repr(got_ts) + ' want ' + repr(ts))
        for idx in range(len(rows)):
            t = rows[idx][0]
            if rows[idx][2] != 25:
                raise Exception('steps at t ' + str(t) + ' got ' +
                                str(rows[idx][2]) + ' want 25')
            if rows[idx][3] != sums[idx]:
                raise Exception('eaten_q at t ' + str(t) + ' got ' +
                                str(rows[idx][3]) + ' want ' +
                                str(sums[idx]))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_rf1_alive_matches_log():
    d = make_dir()
    try:
        w = savegame.make('gpu', params())
        br.run(w, 100, os.path.join(d, 'log.csv'),
               os.path.join(d, 'saves'), 25, 1000, quiet=True)
        lr = log_alive(os.path.join(d, 'log.csv'))
        er = eaten_rows(os.path.join(d, 'eaten.csv'))
        if len(er) == 0:
            raise Exception('no eaten rows')
        for r in er:
            if r[0] not in lr:
                raise Exception('no log row at t ' + str(r[0]))
            if r[1] != lr[r[0]]:
                raise Exception('n_alive at t ' + str(r[0]) + ' got ' +
                                str(r[1]) + ' want ' + str(lr[r[0]]))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_rf1_fixture():
    d = make_dir()
    try:
        p = params()
        w = savegame.make('gpu', p)
        w2 = savegame.make('gpu', p)
        br.run(w, 100, os.path.join(d, 'log.csv'),
               os.path.join(d, 'saves'), 25, 1000, quiet=True)
        er = eaten_rows(os.path.join(d, 'eaten.csv'))
        q = [r[3] for r in er]
        if len(q) < 2 or max(q) == min(q):
            raise Exception('eaten_q not varying across rows: ' + repr(q))
        if any(x <= 0 for x in q):
            raise Exception('non positive eaten_q: ' + repr(q))
        al = []
        for i in range(100):
            w2.step()
            al.append(alive_count(w2))
        diffs = 0
        for t in [25, 50, 75, 100]:
            if al[t - 1] != al[t - 2]:
                diffs += 1
        if diffs < 2:
            raise Exception('alive count unchanged at row steps, diffs ' +
                            str(diffs))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_rf1_resume():
    dA = make_dir()
    dB = make_dir()
    try:
        p = params()
        wa = savegame.make('gpu', p)
        br.run(wa, 100, os.path.join(dA, 'log.csv'),
               os.path.join(dA, 'saves'), 25, 40, quiet=True)
        rowsA = eaten_rows(os.path.join(dA, 'eaten.csv'))
        sp = os.path.join(dA, 'saves', 'baseline_step000040.kin')
        wB, hist = savegame.load(sp, 'gpu')
        br.run(wB, 100, os.path.join(dB, 'log.csv'),
               os.path.join(dB, 'saves'), 25, 40, quiet=True)
        rowsB = eaten_rows(os.path.join(dB, 'eaten.csv'))
        got_ts = [r[0] for r in rowsB]
        if got_ts != [50, 75, 100]:
            raise Exception('ts got ' + repr(got_ts) +
                            ' want [50, 75, 100]')
        if rowsB[0][2] != 10:
            raise Exception('steps at t 50 got ' + str(rowsB[0][2]) +
                            ' want 10')
        by_t = {}
        for r in rowsA:
            by_t[r[0]] = r
        for r in rowsB[1:]:
            if by_t[r[0]] != r:
                raise Exception('row at t ' + str(r[0]) + ' got ' +
                                repr(r) + ' want ' + repr(by_t[r[0]]))
        wc = savegame.make('gpu', p)
        acc = 0
        for i in range(50):
            L = wc.step()
            if i >= 40:
                acc += int(L['absorbed'])
        if rowsB[0][3] != acc:
            raise Exception('eaten_q at t 50 got ' + str(rowsB[0][3]) +
                            ' want ' + str(acc))
    finally:
        shutil.rmtree(dA, ignore_errors=True)
        shutil.rmtree(dB, ignore_errors=True)


def test_rf1_no_second_header():
    d = make_dir()
    try:
        p = params()
        w = savegame.make('gpu', p)
        br.run(w, 100, os.path.join(d, 'log.csv'),
               os.path.join(d, 'saves'), 25, 50, quiet=True)
        w2, h2 = savegame.load(os.path.join(d, 'saves',
                                            'baseline_step000100.kin'),
                               'gpu')
        br.run(w2, 150, os.path.join(d, 'log.csv'),
               os.path.join(d, 'saves'), 25, 50, quiet=True)
        rows = read_csv(os.path.join(d, 'eaten.csv'))
        hdr = ['t', 'n_alive', 'steps', 'eaten_q']
        n_hdr = 0
        for r in rows:
            if r == hdr:
                n_hdr += 1
        if n_hdr != 1:
            raise Exception('header line count got ' + str(n_hdr) +
                            ' want 1')
        er = eaten_rows(os.path.join(d, 'eaten.csv'))
        ts = [r[0] for r in er]
        want = [25, 50, 75, 100, 125, 150]
        if ts != want:
            raise Exception('ts got ' + repr(ts) + ' want ' + repr(want))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_rf1_cpu_equal():
    dG = make_dir()
    dC = make_dir()
    try:
        p = params()
        wg = savegame.make('gpu', p)
        wc = savegame.make('cpu', p)
        br.run(wg, 100, os.path.join(dG, 'log.csv'),
               os.path.join(dG, 'saves'), 25, 1000, quiet=True)
        br.run(wc, 100, os.path.join(dC, 'log.csv'),
               os.path.join(dC, 'saves'), 25, 1000, quiet=True)
        eg = eaten_rows(os.path.join(dG, 'eaten.csv'))
        ec = eaten_rows(os.path.join(dC, 'eaten.csv'))
        if eg != ec:
            raise Exception('cpu differs: got ' + repr(eg) +
                            ' want ' + repr(ec))
    finally:
        shutil.rmtree(dG, ignore_errors=True)
        shutil.rmtree(dC, ignore_errors=True)


def test_rf2_log_unchanged():
    d = make_dir()
    try:
        w = savegame.make('gpu', params())
        br.run(w, 100, os.path.join(d, 'log.csv'),
               os.path.join(d, 'saves'), 25, 1000, quiet=True)
        rows = read_csv(os.path.join(d, 'log.csv'))
        want = list(br.columns(4, 1))
        if rows[0] != want:
            raise Exception('log header got ' + repr(rows[0]) +
                            ' want ' + repr(want))
    finally:
        shutil.rmtree(d, ignore_errors=True)


ALL_TESTS = [
    test_rf1_header,
    test_rf1_rows_exact,
    test_rf1_alive_matches_log,
    test_rf1_fixture,
    test_rf1_resume,
    test_rf1_no_second_header,
    test_rf1_cpu_equal,
    test_rf2_log_unchanged,
]


def main():
    bad = []
    for fn in ALL_TESTS:
        try:
            fn()
        except Exception as e:
            bad.append('FAIL: ' + fn.__name__ + ' ' + str(e))
    for line in bad:
        print(line)
    if bad:
        sys.exit(1)
    print('RECORDER EATEN OK')


main()
