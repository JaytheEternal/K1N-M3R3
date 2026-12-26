import sys
import os
import csv
import shutil
import tempfile
import kin_tmp; kin_tmp.use()
import numpy as np
import globe_cpu as gc
import savegame
import baseline_run as br

OLD = [
    't', 'clock', 'n_alive', 'births', 'deaths', 'max_abs_error', 'sun_in',
    'crowd_squares', 'max_on_square',
    'a0_mean', 'a1_mean', 'a2_mean', 'a3_mean',
    'a0_sd', 'a1_sd', 'a2_sd', 'a3_sd',
    'w0_mean', 'w1_mean', 'w2_mean', 'w3_mean',
]
BRAIN3 = ['split_share', 'push_mean', 'speed_mean']
CAP = 60000


def ok(n, name):
    print("OK: check%d %s" % (n, name))


def fail(n, reason):
    print("FAIL: check%d %s" % (n, reason))
    sys.exit(1)


def make_p(B):
    return gc.GlobeParams(N=16, F=4, n0=300, capacity=CAP, seed=5,
                          sun_total=6000.0, brains=B, brain_H=16)


def zeros():
    return dict(births=0, deaths=0, err=0, sun=0)


def save_name(t):
    return 'baseline_step%06d.kin' % t


def readcsv(path):
    with open(path) as f:
        return list(csv.reader(f))


def check1():
    c_default = list(br.columns(4))
    c0 = list(br.columns(4, 0))
    c1 = list(br.columns(4, 1))
    if c_default != OLD:
        fail(1, "columns(4) = %s" % (c_default,))
    if c0 != OLD:
        fail(1, "columns(4,0) = %s" % (c0,))
    if c1 != OLD + BRAIN3:
        fail(1, "columns(4,1) = %s" % (c1,))
    ok(1, "headers")


def check2():
    wg = savegame.make('gpu', make_p(1))
    wc = savegame.make('cpu', make_p(1))
    for _ in range(20):
        wg.step()
    for _ in range(20):
        wc.step()
    og = wg.last_outputs()
    oc = wc.last_outputs()
    if og is None or oc is None:
        fail(2, "last_outputs None (B=1)")
    if og.dtype != np.int32:
        fail(2, "gpu dtype %s" % (og.dtype,))
    if oc.dtype != np.int32:
        fail(2, "cpu dtype %s" % (oc.dtype,))
    if tuple(og.shape) != (CAP, 8):
        fail(2, "gpu shape %s" % (og.shape,))
    if tuple(oc.shape) != (CAP, 8):
        fail(2, "cpu shape %s" % (oc.shape,))
    if not np.array_equal(og, oc):
        fail(2, "gpu != cpu outputs")
    w0 = savegame.make('gpu', make_p(0))
    w0.step()
    if w0.last_outputs() is not None:
        fail(2, "B=0 last_outputs not None")
    ok(2, "outputs")


def check3():
    p = make_p(1)
    w = savegame.make('gpu', p)
    acc = zeros()
    found = False
    O = None
    alive = None
    P = None
    for _ in range(80):
        w.step()
        O = w.last_outputs()
        P = w.get_parts()
        alive = P[gc.ROW_ALIVE] == 1
        if np.any(alive & (O[:, 2] == 0)):
            found = True
            break
    if not found:
        fail(3, "no alive creature with O[:,2]==0 within 80 steps")
    n_alive = int(np.count_nonzero(alive))
    if n_alive <= 0:
        fail(3, "n_alive 0")
    Oa = O[alive]
    n_split = int(np.count_nonzero(Oa[:, 2] > 0))
    split_share = n_split / n_alive
    O0 = Oa[:, 0].astype(np.float64)
    O1 = Oa[:, 1].astype(np.float64)
    mag = np.sqrt(O0 * O0 + O1 * O1)
    push_mean = float(np.mean(mag * (p.brain_push / 127)))
    vu = P[gc.ROW_VU].view(np.int32)[alive].astype(np.float64)
    vv = P[gc.ROW_VV].view(np.int32)[alive].astype(np.float64)
    speed_mean = float(np.mean(np.sqrt(vu * vu + vv * vv) / 65536))
    mine = ['%.5f' % split_share, '%.5f' % push_mean, '%.5f' % speed_mean]
    row = list(br.snapshot_row(w, acc))
    if len(row) != len(br.columns(4, 1)):
        fail(3, "row len %d != %d" % (len(row), len(br.columns(4, 1))))
    if list(row[-3:]) != mine:
        fail(3, "row[-3:] %s != mine %s" % (list(row[-3:]), mine))
    ok(3, "values")


def check4():
    wg = savegame.make('gpu', make_p(1))
    wc = savegame.make('cpu', make_p(1))
    for _ in range(20):
        wg.step()
    for _ in range(20):
        wc.step()
    rg = [str(x) for x in br.snapshot_row(wg, zeros())]
    rc = [str(x) for x in br.snapshot_row(wc, zeros())]
    if rg != rc:
        fail(4, "GPU row != CPU row")
    ok(4, "gpu-cpu row")


def check5():
    w = savegame.make('gpu', make_p(0))
    for _ in range(5):
        w.step()
    row = list(br.snapshot_row(w, zeros()))
    if len(row) != len(OLD):
        fail(5, "len %d != %d" % (len(row), len(OLD)))
    ok(5, "brains-off row length")


def check6():
    base = tempfile.mkdtemp()
    try:
        w1 = savegame.make('gpu', make_p(1))
        l1 = os.path.join(base, 'l1.csv')
        s1 = os.path.join(base, 's1')
        os.makedirs(s1, exist_ok=True)
        br.run(w1, 70, l1, s1, 25, 40, quiet=True)
        f1 = sorted(os.listdir(s1))
        if f1 != sorted([save_name(40), save_name(70)]):
            fail(6, "files(70) %s" % (f1,))
        w2 = savegame.make('gpu', make_p(1))
        l2 = os.path.join(base, 'l2.csv')
        s2 = os.path.join(base, 's2')
        os.makedirs(s2, exist_ok=True)
        br.run(w2, 80, l2, s2, 25, 40, quiet=True)
        f2 = sorted(os.listdir(s2))
        if f2 != sorted([save_name(40), save_name(80)]):
            fail(6, "files(80) %s" % (f2,))
        ok(6, "final save")
    finally:
        shutil.rmtree(base, ignore_errors=True)


def check7():
    base = tempfile.mkdtemp()
    try:
        w1 = savegame.make('gpu', make_p(1))
        A = os.path.join(base, 'A.csv')
        sA = os.path.join(base, 'sA')
        os.makedirs(sA, exist_ok=True)
        br.run(w1, 100, A, sA, 25, 40, quiet=True)
        save40 = os.path.join(sA, save_name(40))
        if not os.path.exists(save40):
            fail(7, "no step-40 save")
        w2 = savegame.load(save40, 'gpu')[0]
        B = os.path.join(base, 'B.csv')
        sB = os.path.join(base, 'sB')
        os.makedirs(sB, exist_ok=True)
        br.run(w2, 100, B, sB, 25, 40, quiet=True)
        Ar = readcsv(A)
        Br = readcsv(B)
        header = list(Ar[0])
        if header != OLD + BRAIN3 or list(Br[0]) != OLD + BRAIN3:
            fail(7, "csv header written by run() is not OLD + the 3 brain names: %s" % header[-4:])
        Ad = {}
        for r in Ar[1:]:
            if not r:
                continue
            Ad[int(r[0])] = [str(x) for x in r]
        Bd = {}
        for r in Br[1:]:
            if not r:
                continue
            Bd[int(r[0])] = [str(x) for x in r]
        if sorted(Bd.keys()) != [50, 75, 100]:
            fail(7, "B rows %s" % (sorted(Bd.keys()),))
        for t in (50, 75, 100):
            if t not in Ad:
                fail(7, "A missing row %d" % t)
            if t not in Bd:
                fail(7, "B missing row %d" % t)
        if Bd[75] != Ad[75]:
            fail(7, "row75 differ")
        if Bd[100] != Ad[100]:
            fail(7, "row100 differ")
        skip = set()
        for name in ('births', 'deaths', 'sun_in'):
            if name not in header:
                fail(7, "header missing %s" % name)
            skip.add(header.index(name))
        for i in range(len(header)):
            if i in skip:
                continue
            if Bd[50][i] != Ad[50][i]:
                fail(7, "row50 col %s differ" % header[i])
        ok(7, "resume")
    finally:
        shutil.rmtree(base, ignore_errors=True)


def main():
    check1()
    check2()
    check3()
    check4()
    check5()
    check6()
    check7()
    print("RECORDER BRAINS OK")


if __name__ == '__main__':
    main()
