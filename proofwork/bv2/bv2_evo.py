# bv2_evo.py -- EVOLVABILITY runner for brain v2 designs on REAL inputs (spec BV2 Part 3 + W5, W6, W7, W9,
# W1b, F2, F3, F6; job BV2-EVO, Track B brain v2 CPU prototype). Imports brain_v2_ref (job BV2-REF) and reads
# the files bv2_sense.py writes. Every think, founder and mutation comes from brain_v2_ref (spec F3).
#   python -B bv2_evo.py --selftest
#   python -B bv2_evo.py --data DIR [--n 2000] [--m 200] [--kids 20] [--I 32] [--groups all]
#                        [--designs all] [--noise 0] [--speed-n 4000] [--out bv2_evo_report.md]

import argparse
import os
import tempfile
import time

import numpy as np

import brain
import brain_v2_ref as v2

FOUND = 0x0B4A1E5     # founder key (spec: founders always use key 0x0B4A1E5, seed 1)
MUT = 0x5EED          # mutation key

# spec W6: one twin quiz per input row; slope rows u and v alternate like bg_evo
GROUPS = [('food', (1, 2)), ('nbr', (9, 10)), ('chem', (11, 12)), ('cover', (4,)), ('light', (5,)),
          ('energy', (6,)), ('foodhere', (7,)), ('crowd', (8,)),
          ('ch1', (13, 14)), ('ch3', (15, 16)), ('ch1here', (17,)), ('ch2here', (18,)), ('ch3here', (19,))]
# spec BV2 v2 V2: 'chem' (11, 12) is the ch2 slope; rows 11-19 are reported, outside the read rule (STUDY1)
STUDY1 = ('food', 'cover', 'nbr')   # spec W7

TODAY_MS = None   # today's CpuBrains think ms, measured ONCE per run (spec W9)


class Stream:
    """Input stream from bv2_sense traces: complete = the tracks alive at every one of the W steps."""
    def __init__(self, traces, alive, n, I, seed, noise=0):
        self.traces, self.alive = traces, alive
        self.n, self.I, self.noise = int(n), int(I), int(noise)
        W = traces.shape[1]
        self.complete = np.nonzero(np.all(alive, axis=1))[0]
        self.rng = np.random.default_rng(seed)
        self.pick = self.rng.integers(0, len(self.complete), n)
        self.start = self.rng.integers(0, W - 40 + 1, n)
        self.k = 0

    def next(self):
        """One step: X[:, 0:K] (K = trace width) = the track rows at step start + k; slot 0 noise drawn EVERY call."""
        n = self.n
        X = np.zeros((n, self.I), np.int64)
        K = self.traces.shape[2]
        X[:, 0:K] = self.traces[self.complete[self.pick], self.start + self.k]
        r = self.rng.integers(-127, 128, n)
        X[:, 0] = np.trunc(r * self.noise / 127.0)
        X[:, 3] = 64
        self.k += 1
        return X


def pearson(a, b):
    """0.0 if either std is 0, else np.corrcoef(a, b)[0, 1]."""
    a = np.asarray(a, float)
    b = np.asarray(b, float)
    if a.std() == 0 or b.std() == 0:
        return 0.0
    return float(np.corrcoef(a, b)[0, 1])


def quiz(B, n, rows, traces, alive, seed, noise):
    """Twin quiz (bg_evo quiz(), input source changed): B holds 2n brains, 0..n-1 originals and
    n..2n-1 their twins (same weights). Returns r, r1, r2, loud and the mean B.last_sat of every think."""
    st = Stream(traces, alive, n, B.I, seed, noise)
    A = np.arange(n)
    sh, so = [], []
    loud = 0.0
    for _ in range(16):
        o = B.think(A, st.next())
        loud += (np.abs(o[:, 0]) + np.abs(o[:, 1])) / 2.0
        sh.append(B.last_sat['hidden'])
        so.append(B.last_sat['out07'])
    loud /= 16.0
    d = np.zeros((24, n))
    for k in range(24):
        axis = k % 2
        row = rows[axis] if len(rows) == 2 else rows[0]
        sg = 1 if (k // 2) % 2 == 0 else -1
        B.HS[n:2 * n] = B.HS[0:n]
        X = st.next()
        Xp = X.copy()
        Xm = X.copy()
        # every group: level rows are CENTRED by bv2_sense, 0 = typical, so a sign flip means
        # "more vs less than typical" (CS 21)
        s = np.abs(X[:, row])
        Xp[:, row] = sg * s
        Xm[:, row] = -sg * s
        o = B.think(np.arange(2 * n), np.concatenate([Xp, Xm]))
        sh.append(B.last_sat['hidden'])
        so.append(B.last_sat['out07'])
        d[k] = sg * (o[:n, axis] - o[n:, axis]) / 2.0
    return dict(r=d.mean(0), r1=d[0:12].mean(0), r2=d[12:24].mean(0), loud=loud,
                sat_hidden=float(np.mean(sh)), sat_out07=float(np.mean(so)))


def loop_gain(F, bank, rng_seed=3003, steps=64):
    """spec F6: from zero memory, 64+1 thinks on fixed bank-like inputs; loop = mean |HS - h64|."""
    n = F.n
    rng = np.random.default_rng(rng_seed)
    X = np.zeros((n, F.I), np.int64)
    X[:, 0:bank.shape[1]] = bank[rng.integers(0, bank.shape[0], n)]
    X[:, 0] = 0
    X[:, 3] = 64
    F.HS[:] = 0
    slots = np.arange(n)
    for _ in range(steps):
        F.think(slots, X)
    h = F.HS.copy()
    F.think(slots, X)
    return float(np.abs(F.HS - h).mean())


def changed_count(C, P):
    """Per child i: the number of int8 numbers (win, whh, wout, wr) that differ from parent i."""
    cnt = np.zeros(C.n, np.int64)
    for name in ('win', 'whh', 'wout', 'wr'):
        cnt += np.count_nonzero(getattr(C, name) != getattr(P, name), axis=(1, 2))
    return cnt


def time_thinks(fn, reps=5):
    """Median of reps timed calls, in ms (time.perf_counter)."""
    ts = []
    for _ in range(reps):
        t0 = time.perf_counter()
        fn()
        ts.append(time.perf_counter() - t0)
    return float(np.median(ts)) * 1000.0


def measure_today_ms(speed_n):
    """spec W9: today's brain, measured ONCE per run."""
    cb = brain.CpuBrains(64, speed_n, 1, gain100=0, rnd=1)
    cb.randomize(np.arange(speed_n), 1)
    X = np.random.default_rng(4).integers(-127, 128, (speed_n, 64))
    slots = np.arange(speed_n)
    return time_thinks(lambda: cb.think(slots, X), 5)


def build_designs(I):
    """'today' (spec F5: v2 with everything off IS today's maths) and 'today-floor' (rnd 0, reported
    never a yardstick or candidate, CS 21), then the grid at I (spec: 64 allowed)."""
    ds = [dict(name='today', I=64, H=64, leak=0, rmul=0, jump16=0, rnd=1),
          dict(name='today-floor', I=64, H=64, leak=0, rmul=0, jump16=0, rnd=0)]
    for H in (16, 32, 64):
        for leak in (0, 2):
            for rmul in (0, 1, 2, 4):
                for j in (0, 655):
                    ds.append(dict(name='H%d L%d R%d J%d' % (H, leak, rmul, 1 if j else 0),
                                   I=I, H=H, leak=leak, rmul=rmul, jump16=j, rnd=1))
    return ds


def measure(design, traces, alive, bank, n, m, kids, groups, noise, speed_n, mut='birth', fseed=1):
    """One design: per group V, L, VL, M, MV, Mw, split; loop gain; saturation; think ms at its I and
    at I 64; ratio to today (TODAY_MS); changed numbers per birth."""
    I, H = design['I'], design['H']
    leak, rmul, jump16 = design['leak'], design['rmul'], design['jump16']
    F = v2.V2Brains(n, I, H, seed=fseed, rnd=design['rnd'], leak=leak, rmul=rmul, mut=mut)
    F.randomize(np.arange(n), FOUND)

    def twins(B):
        # a fresh twin table for every quiz
        return B.subset(np.concatenate([np.arange(B.n), np.arange(B.n)]))

    # founders: one quiz per group, seed 1001
    gd = {}
    q0 = None
    for g, rows in GROUPS:
        if g not in groups:
            continue
        q = quiz(twins(F), n, rows, traces, alive, 1001, noise)
        V = float(q['r'].std())
        L = float(np.mean(q['loud']))
        gd[g] = dict(V=V, L=L, VL=(V / L if L else None), M=None, MV=None, Mw=None,
                     split=pearson(q['r1'], q['r2']))
        if q0 is None:
            q0 = q

    # births: m parents x kids children, small mutation; M per group (spec W1b b)
    par = np.repeat(np.arange(m), kids)
    P = F.subset(par)
    C = F.subset(par)
    C.copy_mutate(np.arange(m * kids), np.arange(m * kids), MUT, 655, 4, jump16, 32)
    changed = changed_count(C, P)
    draws = C.last_mut['draws']   # spec BV2 v2 V4: the three counts
    live = C.last_mut['live']
    ch_mean = float(np.mean(changed))
    for g, rows in GROUPS:
        if g not in groups:
            continue
        rp = quiz(twins(P), P.n, rows, traces, alive, 2002, noise)['r']
        rc = quiz(twins(C), P.n, rows, traces, alive, 2002, noise)['r']
        M = float(np.mean(np.abs(rc - rp)))
        V = gd[g]['V']
        gd[g]['M'] = M
        gd[g]['MV'] = (M / V if V else None)
        gd[g]['Mw'] = (M / ch_mean if ch_mean else None)

    # loop gain (spec F6)
    G = F.subset(np.arange(n))
    loop = loop_gain(G, bank)

    # speed (spec W9, W1b c): speed_n founders of this design at its I, and fresh founders at I 64
    X = np.random.default_rng(4).integers(-127, 128, (speed_n, 64))
    Fs = v2.V2Brains(speed_n, I, H, seed=fseed, rnd=design['rnd'], leak=leak, rmul=rmul, mut=mut)
    Fs.randomize(np.arange(speed_n), FOUND)
    ms = time_thinks(lambda: Fs.think(np.arange(speed_n), X[:, :I]), 5)
    F64 = v2.V2Brains(speed_n, 64, H, seed=fseed, rnd=design['rnd'], leak=leak, rmul=rmul, mut=mut)
    F64.randomize(np.arange(speed_n), FOUND)
    ms64 = time_thinks(lambda: F64.think(np.arange(speed_n), X), 5)
    ratio = (ms / TODAY_MS) if TODAY_MS else None

    return dict(name=design['name'], I=I, H=H, leak=leak, rmul=rmul, jump16=jump16,
                numbers=v2.numbers(I, H), numbers64=v2.numbers(64, H),
                loop=loop, sat_hidden=q0['sat_hidden'] if q0 else 0.0,
                sat_out07=q0['sat_out07'] if q0 else 0.0,
                ms=ms, ms64=ms64, ratio=ratio, changed=ch_mean, draws=draws, live=live, mut=mut,
                groups=gd)


def passes(d, today):
    """READ RULE (spec W7, F2): for EVERY group in STUDY1: VL >= 2 * today's VL of that group,
    MV >= 0.03 and split >= 0.8 (None fails). A passing design with sat_out07 > 0.15 is flagged
    and never chosen."""
    for g in STUDY1:
        gd = d['groups'].get(g)
        t = today['groups'].get(g)
        if gd is None or t is None:
            return False
        if gd['VL'] is None or t['VL'] is None or gd['VL'] < 2.0 * t['VL']:
            return False
        if gd['MV'] is None or gd['MV'] < 0.03:
            return False
        if gd['split'] is None or gd['split'] < 0.8:
            return False
    return True


def pick(rows, today):
    """(name or None, flags). 'today' and 'today-floor' are never candidates. Among the unflagged
    passers: if any has H 32, keep only H 32 (Owner default), else keep the smallest H; then the
    simplest: smallest (number of rmul > 0, leak > 0, jump16 > 0 that are on, rmul, leak, jump16)."""
    flags = []
    cand = []
    for d in rows:
        if d['name'] in ('today', 'today-floor'):
            continue
        if not passes(d, today):
            continue
        if d['sat_out07'] > 0.15:
            flags.append('FLAG %s: reflex saturation %.2f > 0.15' % (d['name'], d['sat_out07']))
            continue
        cand.append(d)
    if not cand:
        return None, flags
    if any(d['H'] == 32 for d in cand):
        cand = [d for d in cand if d['H'] == 32]
    hmin = min(d['H'] for d in cand)
    cand = [d for d in cand if d['H'] == hmin]

    def simple(d):
        return (int(d['rmul'] > 0) + int(d['leak'] > 0) + int(d['jump16'] > 0),
                d['rmul'], d['leak'], d['jump16'])
    best = min(cand, key=simple)
    return best['name'], flags


def fmt(v):
    return 'n/a' if v is None else '%.4f' % v


def table1_line(d):
    return ('| %s | %d | %d | %d | %d | %d | %d | %d | %.4f | %s | %s | %.4f | %.4f | %s | %.2f | %.2f | %.2f |'
            % (d['name'], d['I'], d['H'], d['leak'], d['rmul'], d['jump16'], d['numbers'],
               d['numbers64'], d['loop'], fmt(d['sat_hidden']), fmt(d['sat_out07']),
               d['ms'], d['ms64'], fmt(d['ratio']), d['changed'], d['draws'], d['live']))


def table2_line(d, g, today):
    gd = d['groups'].get(g)
    if gd is None:
        return None
    t = today['groups'].get(g)
    tvl = t['VL'] if t else None
    vs = '%.2fx' % (gd['VL'] / tvl) if (gd['VL'] is not None and tvl) else 'n/a'
    if g in STUDY1:
        ok = 'yes' if (gd['VL'] is not None and tvl is not None and gd['VL'] >= 2.0 * tvl
                       and gd['MV'] is not None and gd['MV'] >= 0.03
                       and gd['split'] is not None and gd['split'] >= 0.8) else 'no'
    else:
        ok = '-'
    return '| %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |' % (
        d['name'], g, fmt(gd['V']), fmt(gd['L']), fmt(gd['VL']), vs, fmt(gd['M']),
        fmt(gd['MV']), fmt(gd['Mw']), fmt(gd['split']), ok)


def write_report(lines, path):
    text = '\n'.join(lines) + '\n'
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write(text)
    print(text, end='')
    return text


def run(data, n, m, kids, I, gsel, dsel, noise, speed_n, out, mut='birth', fseed=1):
    """The whole real run; returns the last line."""
    tr = np.load(os.path.join(data, 'traces.npz'))
    traces, alive = tr['rows'], tr['alive']
    bank = np.load(os.path.join(data, 'bank.npz'))['rows']
    T = len(traces)
    C = int(np.all(alive, axis=1).sum())

    groups = [g for g, rows in GROUPS if g in gsel]
    ds = build_designs(I)
    sel = [d for d in ds if d['name'] == 'today' or dsel is None or d['name'] in dsel]

    global TODAY_MS
    TODAY_MS = measure_today_ms(speed_n)

    rows = [measure(d, traces, alive, bank, n, m, kids, groups, noise, speed_n, mut, fseed) for d in sel]
    today = rows[0]

    lines = ['', '## BV2 EVO (I %d, n %d, m %d, kids %d, mutation %s, founder seed %d)' % (I, n, m, kids, mut, fseed), '',
             '| design | I | H | leak | rmul | jump16 | numbers | numbers I64 | loop gain |'
             ' sat hidden | sat out0-7 | think ms | think ms I64 | x today | changed per birth |'
             ' draws per birth | live draws per birth |',
             '|---' * 17 + '|']
    for d in rows:
        lines.append(table1_line(d))
    lines.append('')
    lines.append('| design | group | V | L | V/L | V/L vs today | M | M/V | M per changed weight |'
                 ' split-half | pass |')
    lines.append('|---|---|---|---|---|---|---|---|---|---|---|')
    for d in rows:
        for g in groups:
            ln = table2_line(d, g, today)
            if ln:
                lines.append(ln)
    lines.append('')
    lines.append('TRACKS: %d total, %d complete, share ended early %.3f' % (T, C, (T - C) / T))
    lines.append('MUTATION: %s (birth = fixed 28 small draws per birth, + 28 jumps when J1, over W_in + W_hh'
                 ' + W_out + W_r informative rows; weight = per-weight rate 655/65536)' % mut)
    lines.append('')

    name, flags = pick(rows, today)
    for f in flags:
        lines.append(f)

    if I == 32 and name:
        # I64 CHECK (spec W1b, CS 21): same design at I 64 (rows 13..63 are 0)
        d64 = dict(next(d for d in ds if d['name'] == name))
        d64['I'] = 64
        r64 = measure(d64, traces, alive, bank, n, m, kids, groups, noise, speed_n, mut, fseed)
        ok64 = passes(r64, today) and r64['sat_out07'] <= 0.15
        lines.append('')
        lines.append('## I64 CHECK')
        lines.append('| design | I | H | leak | rmul | jump16 | numbers | numbers I64 | loop gain |'
                     ' sat hidden | sat out0-7 | think ms | think ms I64 | x today | changed per birth |'
                     ' draws per birth | live draws per birth |')
        lines.append('|---' * 17 + '|')
        lines.append(table1_line(r64))
        lines.append('')
        lines.append('| design | group | V | L | V/L | V/L vs today | M | M/V | M per changed weight |'
                     ' split-half | pass |')
        lines.append('|---|---|---|---|---|---|---|---|---|---|---|')
        for g in groups:
            ln = table2_line(r64, g, today)
            if ln:
                lines.append(ln)
        last = 'PICK: %s (I64 PASS)' % name if ok64 else 'NO PICK: %s fails at I 64' % name
    elif name:
        last = 'PICK: %s' % name
    else:
        last = 'NO PICK: no design passes the read rule'
    lines.append('')
    lines.append(last)
    write_report(lines, out)
    return last


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--selftest', action='store_true')
    ap.add_argument('--data', default=None)
    ap.add_argument('--n', type=int, default=2000)
    ap.add_argument('--m', type=int, default=200)
    ap.add_argument('--kids', type=int, default=20)
    ap.add_argument('--I', type=int, default=32)
    ap.add_argument('--groups', default='all')
    ap.add_argument('--designs', default='all')
    ap.add_argument('--noise', type=int, default=0)
    ap.add_argument('--speed-n', type=int, default=4000)
    ap.add_argument('--out', default='bv2_evo_report.md')
    ap.add_argument('--mut', default='birth', choices=['birth', 'weight'])   # spec BV2 v2 V4
    ap.add_argument('--fseed', type=int, default=1)   # founder seed (the V1b rerun uses 2)
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    if not a.data:
        ap.error('--data is required for the real run')
    assert a.I in (32, 64)
    gsel = [g.strip() for g in a.groups.split(',')] if a.groups != 'all' else [g for g, _ in GROUPS]
    dsel = [s.strip() for s in a.designs.split(',')] if a.designs != 'all' else None
    run(a.data, a.n, a.m, a.kids, a.I, gsel, dsel, a.noise, a.speed_n, a.out, a.mut, a.fseed)
    return 0


def selftest():
    """Nine checks on synthetic inputs only (no files read, CPU only); each check must PASS.
    Every function and method this file defines is called at least once (checks 1-9)."""
    ok = True

    def check(num, name, good, bad):
        nonlocal ok
        ok = ok and bool(good)
        print('%d %s: %s' % (num, name, 'PASS' if good else 'FAIL ' + bad))

    rng = np.random.default_rng(5)
    traces = rng.integers(-60, 61, (40, 128, 13)).astype(np.int16)
    traces[:, :, 0] = 0
    traces[:, :, 3] = 64
    alive = np.ones((40, 128), bool)
    alive[0, 50:] = False
    alive[1, 50:] = False
    bank = rng.integers(-60, 61, (500, 13)).astype(np.int16)
    food = dict(GROUPS)['food']

    # 1 STREAM
    st = Stream(traces, alive, 30, 32, 7)
    X0 = st.next()
    X1 = st.next()
    good = (X0.shape == (30, 32) and np.all(X0[:, 3] == 64) and np.all(X0[:, 13:] == 0)
            and 0 not in st.complete and 1 not in st.complete
            and np.array_equal(X0[:, 0:13], traces[st.complete[st.pick], st.start])
            and np.array_equal(X1[:, 0:13], traces[st.complete[st.pick], st.start + 1]))
    st2 = Stream(traces, alive, 30, 32, 7)
    X2 = st2.next()
    good = good and np.array_equal(st2.pick, st.pick) and np.array_equal(st2.start, st.start)
    good = good and np.array_equal(X2, X0)
    check(1, 'STREAM', good, 'stream wrong')

    # 2 NULL TWIN: columns 1 and 2 zero -> food quiz gives r == 0 for every brain exactly
    t2 = traces.copy()
    t2[:, :, 1] = 0
    t2[:, :, 2] = 0
    B = v2.V2Brains(20, I=32, H=16, seed=1)
    B.randomize(np.arange(20), FOUND)
    q = quiz(B.subset(np.concatenate([np.arange(20), np.arange(20)])), 20, food, t2, alive, 1001, 0)
    check(2, 'NULL TWIN', np.all(q['r'] == 0), 'null twin quiz not exactly zero')

    # 3 COMMON RANDOM NUMBERS: fresh twin tables of the same founders, same seed -> identical r
    F = v2.V2Brains(30, I=32, H=16, seed=1)
    F.randomize(np.arange(30), FOUND)
    tw = lambda: F.subset(np.concatenate([np.arange(30), np.arange(30)]))
    q1 = quiz(tw(), 30, food, traces, alive, 1001, 0)
    q2 = quiz(tw(), 30, food, traces, alive, 1001, 0)
    check(3, 'COMMON RANDOM NUMBERS', np.array_equal(q1['r'], q2['r']), 'quizzes differ')

    # 4 REFLEX ACTS: 200 founders H 16, food V with rmul 4 > rmul 0 (same founders, seed, inputs)
    F0 = v2.V2Brains(200, I=32, H=16, seed=1, rnd=1)
    F0.randomize(np.arange(200), FOUND)
    F4 = v2.V2Brains(200, I=32, H=16, seed=1, rnd=1, rmul=4)
    F4.randomize(np.arange(200), FOUND)
    tw4 = lambda: F4.subset(np.concatenate([np.arange(200), np.arange(200)]))
    v0 = quiz(F0.subset(np.concatenate([np.arange(200), np.arange(200)])), 200, food,
              traces, alive, 1001, 0)['r'].std()
    v4 = quiz(tw4(), 200, food, traces, alive, 1001, 0)['r'].std()
    check(4, 'REFLEX ACTS', v4 > v0, 'rmul 4 food V not above rmul 0 (%.3f vs %.3f)' % (v4, v0))

    # 5 PEARSON
    check(5, 'PEARSON', pearson([1, 2, 3, 4], [2, 4, 6, 8]) == 1.0
          and pearson([1, 2, 3], [3, 2, 1]) == -1.0 and pearson([1, 1], [1, 2]) == 0.0,
          'pearson wrong')

    # 6 LOOP GAIN: an all-zero brain gives exactly 0.0; 50 founders H 16 give > 0
    b0 = v2.V2Brains(1, 32, 16)
    lg0 = loop_gain(b0, bank[:1])
    b50 = v2.V2Brains(50, 32, 16, seed=1)
    b50.randomize(np.arange(50), FOUND)
    lg50 = loop_gain(b50, bank)
    check(6, 'LOOP GAIN', lg0 == 0.0 and lg50 > 0.0, 'loop gain wrong (%.3f, %.3f)' % (lg0, lg50))

    # 7 M: rate16 0 and jump16 0 -> changed all 0 and M == 0.0 for food; rate16 655 -> changed > 0
    F7 = v2.V2Brains(20, I=32, H=16, seed=1)
    F7.randomize(np.arange(20), FOUND)
    par = np.repeat(np.arange(4), 3)
    P = F7.subset(par)
    C = F7.subset(par)
    C.copy_mutate(np.arange(12), np.arange(12), MUT, 0, 4, 0, 32)
    ch = changed_count(C, P)
    twp = lambda B: B.subset(np.concatenate([np.arange(B.n), np.arange(B.n)]))
    rp = quiz(twp(P), 12, food, traces, alive, 2002, 0)['r']
    rc = quiz(twp(C), 12, food, traces, alive, 2002, 0)['r']
    M7 = float(np.mean(np.abs(rc - rp)))
    C2 = F7.subset(par)
    C2.copy_mutate(np.arange(12), np.arange(12), MUT, 655, 4, 0, 32)
    C3 = v2.V2Brains(20, I=32, H=16, seed=1, mut='birth')
    C3.randomize(np.arange(20), FOUND)
    P3 = C3.subset(par)
    C4 = C3.subset(par)
    C4.copy_mutate(np.arange(12), np.arange(12), MUT, 655, 4, 0, 32)
    good = np.all(ch == 0) and M7 == 0.0 and float(np.mean(changed_count(C2, P))) > 0
    good = good and C4.last_mut['draws'] == 28.0 and np.all(changed_count(C4, P3) <= 28)
    check(7, 'M', good, 'mutation counting or M wrong')

    # 8 PICK on a hand table
    names = [g for g, _ in GROUPS]
    today = dict(name='today', H=64, sat_out07=0.0,
                 groups={g: dict(V=1.0, L=1.0, VL=1.0, M=0.0, MV=0.05, Mw=0.0, split=0.9)
                         for g in names})

    def mk(name, H, leak, rmul, jump16, vl, mv, split, sat):
        return dict(name=name, I=32, H=H, leak=leak, rmul=rmul, jump16=jump16, sat_out07=sat,
                    groups={g: dict(V=vl, L=1.0, VL=vl, M=0.05 * vl, MV=mv, Mw=0.0, split=split)
                            for g in names})
    rows = [mk('H16 L0 R1 J0', 16, 0, 1, 0, 2.5, 0.05, 0.9, 0.0),
            mk('H32 L2 R1 J0', 32, 2, 1, 0, 2.5, 0.05, 0.9, 0.0),
            mk('H32 L0 R2 J0', 32, 0, 2, 0, 3.0, 0.05, 0.9, 0.0),
            mk('H32 L0 R4 J0', 32, 0, 4, 0, 4.0, 0.05, 0.9, 0.30),
            mk('H64 L0 R0 J0', 64, 0, 0, 0, 1.5, 0.05, 0.9, 0.0)]
    nm, fl = pick(rows, today)
    good8 = nm == 'H32 L0 R2 J0' and len(fl) == 1 and 'H32 L0 R4 J0' in fl[0]
    rows2 = [r for r in rows if r['name'] not in ('H32 L2 R1 J0', 'H32 L0 R2 J0')]
    nm2, fl2 = pick(rows2, today)
    good8 = good8 and nm2 == 'H16 L0 R1 J0' and len(fl2) == 1
    rows3 = [dict(r, groups={g: dict(r['groups'][g], split=0.7) for g in names}) for r in rows]
    nm3, fl3 = pick(rows3, today)
    good8 = good8 and nm3 is None and fl3 == []
    check(8, 'PICK', good8, 'pick wrong (got %s, flags %s)' % (nm, fl))

    # 9 TINY RUN through main(): report in a temp dir
    with tempfile.TemporaryDirectory() as td:
        np.savez(os.path.join(td, 'traces.npz'), rows=traces, alive=alive)
        np.savez(os.path.join(td, 'bank.npz'), rows=bank)
        out = os.path.join(td, 'rep.md')
        last = main(['--data', td, '--n', '40', '--m', '8', '--kids', '3', '--speed-n', '50',
                     '--groups', 'food,cover', '--designs', 'today,today-floor,H16 L0 R0 J0,'
                     'H16 L2 R2 J1', '--out', out, '--mut', 'birth'])
        with open(out, 'r', encoding='utf-8') as fh:
            text = fh.read()
        lines = text.split('\n')
        body = [ln for ln in lines if ln.strip()]
        last = body[-1] if body else ''
        nd = sum(1 for ln in body if ln.count('|') == 18 and
                ln.split('|')[1].strip() in ('today', 'today-floor', 'H16 L0 R0 J0',
                                             'H16 L2 R2 J1'))
        good = (nd >= 4 and any(ln.startswith('TRACKS:') for ln in body)
                and any(ln.startswith('MUTATION: birth') for ln in body)
                and (last.startswith('PICK:') or last.startswith('NO PICK:'))
                and body[-1].startswith(('PICK:', 'NO PICK:')))
        check(9, 'TINY RUN', good, 'tiny run wrong (%d design rows, last %r)' % (nd, last))

    if ok:
        print('BV2 EVO OK')
        return 0
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
