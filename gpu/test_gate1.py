# G1-PROOF: independent proof of gate1_measures.py, written from brief G1.
# This file is the only file created by this job. CPU only.
import math
import sys
import numpy as np
import gate1_measures as gm
import globe_geom

FAILURES = []


def line(name, ok, exp, got):
    if ok:
        print('PASS ' + name + ' | expected ' + str(exp) + ' | got ' + str(got))
    else:
        print('FAIL ' + name + ' | expected ' + str(exp) + ' | got ' + str(got))
        FAILURES.append(name)
    return bool(ok)


def eqf(a, b, tol=1e-12):
    an = math.isnan(a) if isinstance(a, float) else False
    bn = math.isnan(b) if isinstance(b, float) else False
    if an or bn:
        return an and bn
    return abs(a - b) < tol


def makeP(cap, alive, face, pu, pv):
    P = np.zeros((7, cap), dtype=np.uint32)
    P[5, :] = np.asarray(alive, dtype=np.uint32)
    P[6, :] = np.asarray(face, dtype=np.uint32)
    P[0, :] = np.asarray(pu, dtype=np.uint32)
    P[1, :] = np.asarray(pv, dtype=np.uint32)
    return P


def t1():
    nbr = np.zeros((5, 4), dtype=np.int64)
    nbr[0, :] = [1, 2, 3, 4]
    ch = [[1000000, 1000000, 1000, 3000, 1000, 1000000, 1000000, 1000000],
          [1000000, 1000000, 500, 0, 1500, 700, 700, 1000000]]
    field = np.zeros((5, 8), dtype=np.int64)
    field[:, 0] = 1000000
    field[:, 1] = 1000000
    field[:, 2] = [1000, 3000, 1000, 500, 1000]
    field[:, 3] = [500, 0, 1500, 700, 700]
    gains = np.array([0, 0, 64, -32], dtype=np.int64)
    gl = [0, 0, 64, -32]
    ft = field.T.copy()
    ok = True
    res = None
    err = []
    sarr = np.array([0], dtype=np.int64)
    gsc = np.zeros((5, 8), dtype=np.int64)
    gsc[0, 2] = 64
    gsc[0, 3] = -32
    g1x8 = np.zeros((1, 8), dtype=np.int64)
    g1x8[0, 2] = 64
    g1x8[0, 3] = -32
    f4 = np.zeros((5, 4), dtype=np.int64)
    f4[:, 0] = 1000000
    f4[:, 1] = 1000000
    f4[:, 2] = [1000, 3000, 1000, 500, 1000]
    f4[:, 3] = [500, 0, 1500, 700, 700]
    g4 = np.zeros((5, 4), dtype=np.int64)
    g4[0, 2] = 64
    g4[0, 3] = -32
    g1x4 = np.zeros((1, 4), dtype=np.int64)
    g1x4[0, 2] = 64
    g1x4[0, 3] = -32
    for label, args in (
            ('ft_g1x8_arr', (ft, nbr, sarr, g1x8, 8193, 64, 1024)),
            ('ft_g1x8_list', (ft, nbr, [0], g1x8, 8193, 64, 1024)),
            ('ft_gsc_arr', (ft, nbr, sarr, gsc, 8193, 64, 1024)),
            ('ft_gsc_scalar', (ft, nbr, 0, gsc, 8193, 64, 1024)),
            ('gsc', (field, nbr, sarr, gsc, 8193, 64, 1024)),
            ):
        try:
            res = gm.chem_push(*args)
            break
        except Exception as e:
            err.append(label + ': ' + repr(e))
    if res is None:
        line('T1.chem_push', False, (752, -121), 'all conventions failed: ' + ' | '.join(err))
        return False
    flat = np.asarray(res).ravel()
    cx = int(flat[0])
    cy = int(flat[1])
    ok = line('T1.chem_push', cx == 752 and cy == -121, (752, -121), (cx, cy))
    try:
        res2 = gm.chem_push(*args[:2] + args[2:4] + (0,) + args[5:])
        flat2 = np.asarray(res2).ravel()
        cx2 = int(flat2[0])
        cy2 = int(flat2[1])
        ok &= line('T1.chem_push_k0', (cx2, cy2) == (0, 0), (0, 0), (cx2, cy2))
    except Exception as e:
        line('T1.chem_push_k0_crash', False, 'no exception', repr(e))
        ok = False
    return ok


def t2():
    cover = np.array([255, 255, 0, 0, 255], dtype=np.uint8)
    nbr = np.array([[1, 4, 1, 4],
                    [0, 4, 0, 4],
                    [3, 3, 3, 3],
                    [2, 2, 2, 2],
                    [0, 1, 2, 3]], dtype=np.int64)
    got = np.asarray(gm.habitat(cover, nbr))
    exp = [2, 2, 0, 0, 1]
    gotl = [int(v) for v in got.ravel()]
    return line('T2.habitat', gotl == exp, exp, gotl)


def t3():
    ok = True
    cls = np.array([0, 0, 2], dtype=np.int64)
    ch2 = np.array([10.0, 40.0, 30.0], dtype=np.float64)
    nan = float('nan')
    for case in (1, 2):
        tag = 'T3.case' + str(case)
        sq = np.array([1, 1, 0, 0, 2], dtype=np.int64)
        lin = np.array([1, 1, -1, -1, -1], dtype=np.int8)
        if case == 2:
            sq = np.append(sq, 2)
            lin = np.append(lin, 0)
        try:
            d = gm.exposure(ch2, sq, lin, cls)
            EA = float(d['EA'])
            EB = float(d['EB'])
            FA = float(d['FA'])
            FB = float(d['FB'])
            ok &= line(tag + '.EA', eqf(EA, 1.6), 1.6, EA)
            ok &= line(tag + '.EB', eqf(EB, 0.625), 0.625, EB)
            ok &= line(tag + '.FA', eqf(FA, nan), 'nan', FA)
            ok &= line(tag + '.FB', eqf(FB, 1.0), 1.0, FB)
        except Exception as e:
            line(tag + '.crash', False, 'no exception', repr(e))
            ok = False
    return ok


def t4():
    nbr = globe_geom.build_geom(10)['nbr']
    N = 10
    S = 600
    cover = np.full(S, 255, dtype=np.uint8)
    sq = np.array([22, 22, 22, 22, 32, 88, 88], dtype=np.int64)
    lin = np.array([1, 1, 1, -1, 1, -1, -1], dtype=np.int8)
    ok = True
    try:
        m3, null = gm.segregation(sq, lin, cover, nbr, N, shuffles=5)
        ok &= line('T4.m3', eqf(float(m3), 14.0 / 22.0, 1e-9), 14.0 / 22.0, float(m3))
        c2 = cover.copy()
        c2[32] = 0
        m3b, nullb = gm.segregation(sq, lin, c2, nbr, N, shuffles=5)
        ok &= line('T4.m3_cover32', eqf(float(m3b), 8.0 / 14.0, 1e-9), 8.0 / 14.0, float(m3b))
        sq2 = np.array([22, 22, 22, 22, 88, 88], dtype=np.int64)
        lin2 = np.array([1, 1, 1, -1, -1, -1], dtype=np.int8)
        m3n, nulln = gm.segregation(sq2, lin2, cover, nbr, N, shuffles=5)
        ok &= line('T4.null_m3', eqf(float(m3n), 8.0 / 14.0, 1e-9), 8.0 / 14.0, float(m3n))
        ok &= line('T4.null_value', eqf(float(nulln), float(m3n), 1e-12), float(m3n), float(nulln))
    except Exception as e:
        line('T4.crash', False, 'no exception', repr(e))
        ok = False
    return ok


def t5():
    N = 10
    cap = 3
    P0 = makeP(cap, [1, 1, 1], [0, 0, 0],
               [4 * 65536, 2 * 65536, 0], [5 * 65536, 3 * 65536, 0])
    P1 = makeP(cap, [1, 1, 0], [0, 0, 0],
               [5 * 65536, 2 * 65536, 0], [5 * 65536, 3 * 65536, 0])
    ok = True
    try:
        mask, dist = gm.dispersal(P0, P1, N)
        ml = [bool(v) for v in np.asarray(mask).ravel()]
        ok &= line('T5.mask', ml == [True, True, False], [True, True, False], ml)
        dl = np.asarray(dist, dtype=np.float64).ravel()
        ok &= line('T5.dist0', abs(float(dl[0]) - 1.0) < 1e-9, 1.0, float(dl[0]))
        ok &= line('T5.dist1', abs(float(dl[1]) - 0.0) < 1e-9, 0.0, float(dl[1]))
    except Exception as e:
        line('T5.crash', False, 'no exception', repr(e))
        ok = False
    return ok


def t6():
    ok = True
    try:
        P0 = np.zeros((7, 2), dtype=np.uint32)
        P1 = np.zeros((7, 2), dtype=np.uint32)
        P0[4, :] = [100, 100]
        P1[4, :] = [700, 600]
        cnt = gm.reuse_count(P0, P1, [True, True], 1000)
        ok &= line('T6.reuse_count', int(cnt) == 1, 1, int(cnt))
    except Exception as e:
        line('T6.reuse_count_crash', False, 'no exception', repr(e))
        ok = False
    try:
        Ps = np.zeros((7, 1), dtype=np.uint32)
        Ps[2, 0] = np.uint32(np.int32(3 * 65536))
        Ps[3, 0] = np.uint32(np.int32(-4 * 65536))
        sp = gm.speed(Ps, np.array([0], dtype=np.int64))
        v = float(np.asarray(sp).reshape(-1)[0])
        ok &= line('T6.speed', abs(v - 5.0) < 1e-9, 5.0, v)
    except Exception as e:
        line('T6.speed_crash', False, 'no exception', repr(e))
        ok = False
    try:
        cmax, p99 = gm.crowding(np.array([7, 7, 7, 2], dtype=np.int64), 10)
        ref = float(np.percentile([1, 3], 99))
        ok &= line('T6.crowding', int(cmax) == 3 and eqf(float(p99), ref),
                   (3, 2.98), (int(cmax), float(p99)))
    except Exception as e:
        line('T6.crowding_crash', False, 'no exception', repr(e))
        ok = False
    try:
        P = makeP(3, [1, 0, 1], [0, 0, 1], [0, 0, 2 * 65536], [0, 0, 3 * 65536])
        idx, sq = gm.alive_squares(P, 4)
        il = [int(v) for v in np.asarray(idx).ravel()]
        sql = np.asarray(sq).ravel()
        ok &= line('T6.alive_idx', il == [0, 2], [0, 2], il)
        ok &= line('T6.alive_sq2', int(sql[-1]) == 27, 27, int(sql[-1]))
    except Exception as e:
        line('T6.alive_crash', False, 'no exception', repr(e))
        ok = False
    return ok


def t7():
    ok = True
    try:
        s1 = float(gm.block_sd(np.full(42, 5.0), block=6, reps=1000, seed=12345))
        ok &= line('T7.const', s1 == 0.0, 0.0, s1)
        s2 = float(gm.block_sd(np.array([0.0, 1.0] * 21), block=6, reps=1000, seed=12345))
        ok &= line('T7.alternating', s2 == 0.0, 0.0, s2)
        seq = np.arange(42, dtype=np.float64)
        a = float(gm.block_sd(seq, block=6, reps=1000, seed=12345))
        b = float(gm.block_sd(seq, block=6, reps=1000, seed=12345))
        ok &= line('T7.ramp_positive', a > 0.0, 'value > 0', a)
        ok &= line('T7.ramp_stable', a == b, a, b)
        s3 = float(gm.block_sd(np.arange(5, dtype=np.float64), block=6, reps=1000, seed=12345))
        ok &= line('T7.short_nan', math.isnan(s3), 'nan', s3)
    except Exception as e:
        line('T7.crash', False, 'no exception', repr(e))
        ok = False
    return ok


def run(preset, klabel, scr, seed, eb=1.0, sd=0.01, push=0, pop=1000,
        crowd=10, err=0, ovf=False, fp='x'):
    d = dict(preset=preset, klabel=klabel, scr=scr, seed=seed)
    d['EB_mean'] = eb
    d['EB_sd'] = sd
    d['push_med'] = push
    d['push_med_early'] = push
    d['pop_mean'] = pop
    d['crowd_max'] = crowd
    d['max_err'] = err
    d['overflow'] = ovf
    d['fingerprint'] = fp
    return d


def base_runs():
    runs = []
    for s in (1, 2, 3):
        runs.append(run(1, 'k0', 0, s, eb=1.00, sd=0.01, pop=1000, crowd=10))
        runs.append(run(1, 'kmid', 0, s, eb=0.80, sd=0.01, push=100, pop=1000, crowd=20))
        runs.append(run(1, 'kmid', 1, s, eb=0.99, sd=0.01, pop=1000, crowd=12))
    for kl in ('k0', 'klow', 'kmid', 'khigh'):
        runs.append(run(3, kl, 0, 1, fp='abc'))
    return runs


def find(runs, preset, klabel, scr, seed):
    for r in runs:
        if r['preset'] == preset and r['klabel'] == klabel and r['scr'] == scr \
                and r['seed'] == seed:
            return r
    raise KeyError((preset, klabel, scr, seed))


def t8():
    ok = True
    try:
        r = gm.decide(base_runs(), 100.0)
        ok &= line('T8.gate_pass', r['GATE'] == 'PASS', 'PASS', r['GATE'])
    except Exception as e:
        line('T8.gate_pass_crash', False, 'no exception', repr(e))
        ok = False
    try:
        runs = base_runs()
        for s in (1, 2, 3):
            find(runs, 1, 'kmid', 0, s)['push_med_early'] = 40
        r = gm.decide(runs, 100.0)
        ok &= line('T8a.p1_fail', bool(r['P1']) is False and r['GATE'] == 'FAIL',
                   (False, 'FAIL'), (bool(r['P1']), r['GATE']))
    except Exception as e:
        line('T8a.crash', False, 'no exception', repr(e))
        ok = False
    try:
        runs = base_runs()
        find(runs, 1, 'kmid', 0, 2)['EB_mean'] = 0.995
        r = gm.decide(runs, 100.0)
        ok &= line('T8b.p2_fail', bool(r['P2']) is False and r['GATE'] == 'FAIL',
                   (False, 'FAIL'), (bool(r['P2']), r['GATE']))
    except Exception as e:
        line('T8b.crash', False, 'no exception', repr(e))
        ok = False
    try:
        runs = base_runs()
        find(runs, 1, 'kmid', 0, 3)['pop_mean'] = 1100
        r = gm.decide(runs, 100.0)
        ok &= line('T8c.1100_ok', bool(r['P3']) is True and r['GATE'] == 'PASS',
                   (True, 'PASS'), (bool(r['P3']), r['GATE']))
        runs = base_runs()
        find(runs, 1, 'kmid', 0, 3)['pop_mean'] = 1110
        r = gm.decide(runs, 100.0)
        ok &= line('T8c.p3_fail', bool(r['P3']) is False and r['GATE'] == 'FAIL',
                   (False, 'FAIL'), (bool(r['P3']), r['GATE']))
    except Exception as e:
        line('T8c.crash', False, 'no exception', repr(e))
        ok = False
    try:
        runs = base_runs()
        find(runs, 1, 'kmid', 1, 1)['overflow'] = True
        r = gm.decide(runs, 100.0)
        ok &= line('T8d.overflow_fail', bool(r['P3']) is False, False, bool(r['P3']))
    except Exception as e:
        line('T8d.crash', False, 'no exception', repr(e))
        ok = False
    try:
        runs = base_runs()
        for s in (1, 2, 3):
            find(runs, 1, 'kmid', 1, s)['EB_mean'] = 0.90
        r = gm.decide(runs, 100.0)
        ok &= line('T8e.void', bool(r['VOID']) is True and r['GATE'] == 'VOID',
                   (True, 'VOID'), (bool(r['VOID']), r['GATE']))
    except Exception as e:
        line('T8e.crash', False, 'no exception', repr(e))
        ok = False
    try:
        runs = base_runs()
        for s, v in ((1, 0.90), (2, 0.90), (3, 1.10)):
            find(runs, 1, 'kmid', 1, s)['EB_mean'] = v
        r = gm.decide(runs, 100.0)
        ok &= line('T8h.void_mixed_sign', bool(r['VOID']) is False and r['GATE'] == 'PASS',
                   (False, 'PASS'), (bool(r['VOID']), r['GATE']))
    except Exception as e:
        line('T8h.crash', False, 'no exception', repr(e))
        ok = False
    try:
        runs = base_runs()
        for r in runs:
            if r['preset'] == 1:
                r['seed'] = r['seed'] + 1
        r = gm.decide(runs, 100.0, seeds=(2, 3, 4))
        ok &= line('T8i.seeds_234', r['GATE'] == 'PASS', 'PASS', r['GATE'])
    except Exception as e:
        line('T8i.crash', False, 'no exception', repr(e))
        ok = False
    try:
        runs = base_runs()
        for s in (1, 2, 3):
            find(runs, 1, 'kmid', 0, s)['push_med'] = 500
        r = gm.decide(runs, 100.0)
        ok &= line('T8j.p1_early', r['P1'] is True and r['GATE'] == 'PASS',
                   (True, 'PASS'), (r['P1'] is True, r['GATE']))
    except Exception as e:
        line('T8j.crash', False, 'no exception', repr(e))
        ok = False
    try:
        runs = base_runs()
        find(runs, 3, 'khigh', 0, 1)['fingerprint'] = 'abd'
        r = gm.decide(runs, 100.0)
        ok &= line('T8f.code_fail', r['GATE'] == 'CODE-FAIL', 'CODE-FAIL', r['GATE'])
    except Exception as e:
        line('T8f.crash', False, 'no exception', repr(e))
        ok = False
    try:
        runs = [r for r in base_runs()
                if not (r['preset'] == 1 and r['klabel'] == 'k0'
                        and r['scr'] == 0 and r['seed'] == 2)]
        try:
            gm.decide(runs, 100.0)
            ok &= line('T8g.keyerror', False, 'KeyError', 'no exception')
        except KeyError:
            ok &= line('T8g.keyerror', True, 'KeyError', 'KeyError')
    except Exception as e:
        line('T8g.crash', False, 'no exception', repr(e))
        ok = False
    return ok


CHECKS = [('T1', t1), ('T2', t2), ('T3', t3), ('T4', t4), ('T5', t5),
          ('T6', t6), ('T7', t7), ('T8', t8)]

allok = True
for name, fn in CHECKS:
    try:
        allok &= bool(fn())
    except Exception as e:
        line(name + '.outer_crash', False, 'no exception', repr(e))
        allok = False

if not allok:
    print('G1 PROOF FAILED: ' + str(len(FAILURES)) + ' failing check(s)')
    sys.exit(1)
print('G1 PROOF OK')
