# sa_run.py -- Study A ARM RUNNER (spec SA v2 Part 2, job SA-RUN): rows every 179 steps,
# the titration with its pick rule and break-even costs, and a selftest.
# Imports: stdlib + numpy + gate1_run as gr, gate1_measures as gm, savegame, chem_world as cw.
import argparse
import dataclasses
import hashlib
import json
import math
import os
import sys
import tempfile
import time

import numpy as np

import gate1_run as gr
import gate1_measures as gm
import savegame
import chem_world as cw

DAY = 4300      # one sim day = 4300 steps
EVERY = 179     # snap.csv rows every 179 steps
HZ_LADDER = (0, 32, 128, 512, 2048)      # titration harm ladder
CLASSES = ('M', 'X', 'R', 'S')           # M maker+tolerant, X maker, R tolerant, S neither
HABS = ('bare', 'edge', 'forest')        # habitat codes 0 bare, 1 edge, 2 forest
# mutation speeds: (mut_sigma, chem_mut16, chem_size, chem_jump16)
SPEEDS = dict(SLOW=dict(mut_sigma=0.005, chem_mut16=6554, chem_size=8, chem_jump16=66),
              FAST=dict(mut_sigma=0.05, chem_mut16=65536, chem_size=10, chem_jump16=66))
# (chem_k, chem_scramble, harmless); harmless: toxin does no harm (tox_hz16 0) but
# both costs apply.
ARMS = dict(OFF=(0, 0, False), ON=(1024, 0, False), SCR=(1024, 1, False),
            CTRL=(0, 0, True))

COLS = (['t', 'n_alive', 'births', 'harm', 'toxused', 'made', 'tolcost', 'tox_total',
         'mean_tau', 'mean_w3', 'mean_gain3', 'mean_gain2',
         'nM', 'nX', 'nR', 'nS', 'g3_M', 'g3_X', 'g3_R', 'g3_S']
        + ['%s_%s' % (c, h) for c in CLASSES for h in HABS]
        + ['tox_bare', 'tox_edge', 'tox_forest', 'D', 'corr',
           'H_sum', 'H_n', 'Wm_sum', 'Wm_n'])

INT_COLS = frozenset(['t', 'n_alive', 'births', 'harm', 'toxused', 'made', 'tolcost',
                      'tox_total', 'nM', 'nX', 'nR', 'nS', 'H_sum', 'H_n', 'Wm_sum',
                      'Wm_n'] + ['%s_%s' % (c, h) for c in CLASSES for h in HABS])


def fmt6(x):
    """One CSV cell: ints as ints, floats with 6 decimals, nan for nan."""
    if isinstance(x, (int, np.integer)):
        return str(int(x))
    x = float(x)
    if math.isnan(x):
        return 'nan'
    return '%.6f' % x


def params(arm, speed, seed, hz16, mk16, tc16, spinup=30.0, **kw):
    """The Gate 1 preset-0 (random founders) world with this arm's toxin knobs."""
    k, scr, harmless = ARMS[arm]
    p = gr.world_params(0, k, scr, seed, spinup, 415, 75368, **kw)
    return dataclasses.replace(p, tox_on=1,
                               tox_hz16=0 if harmless else hz16,
                               tox_mk16=mk16, tox_tc16=tc16,
                               **SPEEDS[speed])


def classify(w3, tau):
    """Spec SA M3: int8 class per creature: 0 M, 1 X, 2 R, 3 S."""
    w3 = np.asarray(w3)
    tau = np.asarray(tau)
    maker = w3 >= 16384
    tolerant = tau >= 64
    cls = np.zeros(w3.size, np.int8)     # 0 = M
    cls[maker & ~tolerant] = 1           # X
    cls[~maker & tolerant] = 2           # R
    cls[~maker & ~tolerant] = 3          # S
    return cls


def assoc(w3, tau):
    """(D, corr): D = P(M) - P(maker) * P(tolerant), nan when no creatures are given."""
    w3 = np.asarray(w3)
    tau = np.asarray(tau)
    if w3.size == 0:
        return float('nan'), float('nan')
    maker = w3 >= 16384
    tolerant = tau >= 64
    D = float(np.mean(maker & tolerant)) - float(np.mean(maker)) * float(np.mean(tolerant))
    corr = float('nan')
    w64 = w3.astype(np.float64)
    t64 = tau.astype(np.float64)
    if w3.size >= 2 and w64.std() > 0 and t64.std() > 0:
        corr = float(np.corrcoef(w64, t64)[0, 1])
    return D, corr


def terms(tox, tau, w3, e, ar16, hz16, wf16):
    """(H_sum, H_n, Wm_sum, Wm_n): harm request at tau 0 / maker write energy."""
    tox = np.asarray(tox, np.int64)
    tau = np.asarray(tau, np.int64)
    w3 = np.asarray(w3, np.int64)
    e = np.asarray(e, np.int64)
    low = tau <= 16
    X = (tox * np.int64(ar16)) >> 16
    r = (X * np.int64(hz16)) >> 16
    H_sum = int(r[low].sum())
    H_n = int(np.count_nonzero(low))
    maker = w3 >= 16384
    wr3 = ((((e * np.int64(wf16)) >> 16) * w3) >> 16)
    Wm_sum = int(wr3[maker].sum())
    Wm_n = int(np.count_nonzero(maker))
    return H_sum, H_n, Wm_sum, Wm_n


def costs(H, Wm, cb_q):
    """Break-even costs: tc16 clipped 0..65536, mk16 clipped 0..262144, clip flags."""
    if H is None or math.isnan(float(H)):
        return 0, 0, False, False
    H = float(H)
    tc16 = int(round(H * 65536 / float(cb_q)))
    tc_clip = tc16 != min(max(tc16, 0), 65536)
    tc16 = min(max(tc16, 0), 65536)
    if Wm is None or math.isnan(float(Wm)) or float(Wm) == 0:
        mk16 = 0
        mk_clip = False
    else:
        mk16 = int(round(H * 65536 / float(Wm)))
        mk_clip = mk16 != min(max(mk16, 0), 262144)
        mk16 = min(max(mk16, 0), 262144)
    return tc16, mk16, tc_clip, mk_clip


def pick_hz(stats):
    """The pick rule: (hz_mid or None, flags per hz > 0 of HZ_LADDER)."""
    base = stats[0]
    flags = dict()
    hz_mid = None
    for hz in HZ_LADDER:
        if hz == 0:
            continue
        s = stats[hz]
        T1 = s['tau4'] >= base['tau4'] + 10
        T2 = s['nmean'] >= 0.70 * base['nmean']
        T3 = s['M4'] > 0 and s['R4'] > 0 and s['S4'] > 0
        flags[hz] = (T1, T2, T3)
        if hz_mid is None and T1 and T2 and T3:
            hz_mid = hz
    return hz_mid, flags


def write_summary(folder, summary):
    with open(os.path.join(folder, 'summary.json'), 'w') as fh:
        json.dump(summary, fh, indent=1)


def arm_run(arm, speed, seed, hz16, mk16, tc16, days, out, every=EVERY,
            spinup=30.0, **kw):
    """One arm; snap.csv rows every `every` steps + summary.json (like pz_run.arm)."""
    folder = os.path.join(out, '%s_%s_s%d_hz%d' % (arm, speed, seed, hz16))
    os.makedirs(folder, exist_ok=True)
    t0 = time.perf_counter()
    p = params(arm, speed, seed, hz16, mk16, tc16, spinup, **kw)
    world = savegame.make('gpu', p)
    steps = int(round(days * DAY))
    N = p.N
    fh = open(os.path.join(folder, 'snap.csv'), 'w')
    fh.write(','.join(COLS) + '\n')

    def snapshot(t, since):
        """One row at step t; `since` = the since-last-row sums (ints)."""
        P = np.asarray(world.get_parts())
        F = world.get_field()
        G = world.genome()
        idx, sq = gm.alive_squares(P, N)
        cover = world.forest.cover_soil()[0]
        hab = gm.habitat(cover, world.geom['nbr'])
        n = int(idx.size)
        row = dict(t=int(t), n_alive=n)
        for key in ('births', 'harm', 'toxused', 'made', 'tolcost'):
            row[key] = int(since[key])
        F3 = F[3].astype(np.int64)
        row['tox_total'] = int(F3.sum())
        w3 = P[14, idx].astype(np.int64)
        tau = ((G[idx, 1] >> 24) & 0xFF).astype(np.int64)
        gains = cw.unpack(G[idx, 0:1], 4)
        e = P[4, idx].astype(np.int64)
        tox = F3[sq]
        cls = classify(w3, tau)
        h = hab[sq]
        row['mean_tau'] = float(np.mean(tau)) if n else float('nan')
        row['mean_w3'] = (float(np.mean(w3.astype(np.float64) / 65536.0))
                          if n else float('nan'))
        row['mean_gain3'] = float(np.mean(gains[:, 3])) if n else float('nan')
        row['mean_gain2'] = float(np.mean(gains[:, 2])) if n else float('nan')
        for ci, cname in enumerate(CLASSES):
            sel = cls == ci
            row['n' + cname] = int(np.count_nonzero(sel))
            row['g3_' + cname] = (float(np.mean(gains[sel, 3]))
                                  if bool(np.any(sel)) else float('nan'))
            for hi, hname in enumerate(HABS):
                row['%s_%s' % (cname, hname)] = int(np.count_nonzero(sel & (h == hi)))
        for hi, hname in enumerate(HABS):
            usq = np.unique(sq[h == hi])
            row['tox_' + hname] = int(F3[usq].sum()) if usq.size else 0
        D, corr = assoc(w3, tau)
        row['D'] = D
        row['corr'] = corr
        H_sum, H_n, Wm_sum, Wm_n = terms(tox, tau, w3, e, p.ar16, p.tox_hz16, p.wf16)
        row['H_sum'] = H_sum
        row['H_n'] = H_n
        row['Wm_sum'] = Wm_sum
        row['Wm_n'] = Wm_n
        fh.write(','.join(fmt6(row[c]) for c in COLS) + '\n')

    rows = 0
    max_err = 0
    births_total = 0
    since = dict(births=0, harm=0, toxused=0, made=0, tolcost=0)
    try:
        snapshot(0, since)          # the founders row, before the first step
        rows = 1
        while world.t < steps:
            L = world.step()
            since['births'] += int(L['births'])
            since['harm'] += int(L['harm_out'])
            since['toxused'] += int(L['toxused_out'])
            since['made'] += int(L['made_out'])
            since['tolcost'] += int(L['tolcost'])
            births_total += int(L['births'])
            max_err = max(max_err, abs(int(L['error'])))
            if L['overflow']:
                summary = dict(arm=arm, speed=speed, seed=seed, hz16=hz16, mk16=mk16,
                               tc16=tc16, days=days, steps=steps, every=every,
                               rows=rows, secs=time.perf_counter() - t0,
                               max_err=max_err, overflow=True,
                               births_total=births_total, cb_q=int(p.cb_q),
                               fingerprint='')
                write_summary(folder, summary)
                print('OVERFLOW %s_%s_s%d_hz%d' % (arm, speed, seed, hz16), flush=True)
                raise RuntimeError('overflow at t %d' % world.t)
            if world.t % every == 0:
                snapshot(world.t, since)
                rows += 1
                since = dict(births=0, harm=0, toxused=0, made=0, tolcost=0)
    finally:
        fh.close()
    secs = time.perf_counter() - t0
    fp = hashlib.md5()
    fp.update(world.get_parts().tobytes())
    fp.update(world.get_field().tobytes())
    fp.update(world.genome().tobytes())
    summary = dict(arm=arm, speed=speed, seed=seed, hz16=hz16, mk16=mk16, tc16=tc16,
                   days=days, steps=steps, every=every, rows=rows, secs=secs,
                   max_err=max_err, overflow=False, births_total=births_total,
                   cb_q=int(p.cb_q), fingerprint=fp.hexdigest())
    write_summary(folder, summary)
    return summary


def load(folder):
    """snap.csv -> list of row dicts (t and counts as int, the rest as float)."""
    path = os.path.join(folder, 'snap.csv')
    with open(path) as fh:
        lines = fh.read().strip().split('\n')
    rows = []
    for line in lines[1:]:
        v = line.split(',')
        rows.append(dict((name, int(x) if name in INT_COLS else float(x))
                         for name, x in zip(COLS, v)))
    return rows


def titrate(out):
    """The OFF-arm titration over HZ_LADDER: pick rule + break-even costs."""
    tdir = os.path.join(out, 'titration')
    os.makedirs(tdir, exist_ok=True)
    stats = dict()
    summaries = dict()
    rowsets = dict()
    for hz in HZ_LADDER:
        summary = arm_run('OFF', 'SLOW', 1, hz, 65536, 16384, 4.0, tdir)
        rows = load(os.path.join(tdir, 'OFF_SLOW_s1_hz%d' % hz))
        summaries[hz] = summary
        rowsets[hz] = rows
        d4 = [r for r in rows if 3 * DAY < r['t'] <= 4 * DAY]
        pos = [r for r in rows if r['t'] > 0]

        def win_mean(key, w):
            return float(np.mean([r[key] for r in w])) if w else float('nan')

        stats[hz] = dict(tau4=win_mean('mean_tau', d4), nmean=win_mean('n_alive', pos),
                         M4=win_mean('nM', d4), R4=win_mean('nR', d4),
                         S4=win_mean('nS', d4))
        print('TITRATE hz%d rows %d' % (hz, summary['rows']), flush=True)
    hz_mid, flags = pick_hz(stats)
    res = dict(hz_mid=hz_mid, flags=flags, stats=stats, H=None, Wm=None, tc16=None,
               mk16=None, tc_clipped=None, mk_clipped=None)
    if hz_mid is not None:
        d24 = [r for r in rowsets[hz_mid] if 2 * DAY < r['t'] <= 4 * DAY]
        Hn = sum(r['H_n'] for r in d24)
        Wn = sum(r['Wm_n'] for r in d24)
        H = float(sum(r['H_sum'] for r in d24)) / Hn if Hn else float('nan')
        Wm = float(sum(r['Wm_sum'] for r in d24)) / Wn if Wn else float('nan')
        tc16, mk16, tc_clip, mk_clip = costs(H, Wm, summaries[hz_mid]['cb_q'])
        res.update(H=H, Wm=Wm, tc16=tc16, mk16=mk16, tc_clipped=tc_clip,
                   mk_clipped=mk_clip)
    for hz in HZ_LADDER:
        fl = flags.get(hz)
        t1, t2, t3 = fl if fl else (None, None, None)
        print('HZ %d tau4=%.6f nmean=%.6f M4=%.6f R4=%.6f S4=%.6f T1=%s T2=%s T3=%s'
              % (hz, stats[hz]['tau4'], stats[hz]['nmean'], stats[hz]['M4'],
                 stats[hz]['R4'], stats[hz]['S4'], t1, t2, t3), flush=True)
    if hz_mid is None:
        print('NO PICK', flush=True)
    else:
        print('HZ_MID %d H=%.6f Wm=%.6f tc16=%d mk16=%d tc_clipped=%s mk_clipped=%s'
              % (hz_mid, res['H'], res['Wm'], res['tc16'], res['mk16'],
                 res['tc_clipped'], res['mk_clipped']), flush=True)
    with open(os.path.join(tdir, 'titration.json'), 'w') as fh:
        json.dump(res, fh, indent=1)


def selftest():
    """Spec SA-RUN: one CHECK line per check; last line SA RUN SELFTEST OK or exit 1."""
    ok = True

    def check(name, cond, detail=''):
        nonlocal ok
        good = bool(cond)
        ok = ok and good
        print('CHECK %s %s %s' % (name, 'PASS' if good else 'FAIL', detail), flush=True)

    def same(a, b, tol=1e-12):
        """Within tol; both-nan counts as equal."""
        an = math.isnan(a)
        bn = math.isnan(b)
        return an == bn if (an or bn) else abs(a - b) <= tol

    # R1: classify
    cls = classify(np.array([16384, 16383, 0, 65536]), np.array([64, 64, 63, 0]))
    check('R1', list(cls) == [0, 2, 3, 1], 'got %s' % list(cls))

    # R2: assoc
    Da, ca = assoc([20000, 20000, 0, 0], [100, 100, 0, 0])
    Db, cb = assoc([20000, 0, 20000, 0], [100, 100, 0, 0])
    Dc, cc = assoc([5], [5])
    Dd, cd = assoc([], [])
    good = (same(Da, 0.25) and same(ca, 1.0) and same(Db, 0.0) and same(cb, 0.0)
            and same(Dc, 0.0) and math.isnan(cc) and math.isnan(Dd) and math.isnan(cd))
    check('R2', good, 'D=%.12g/%.12g/%.12g/%.12g corr=%.12g/%.12g/%s/%s'
          % (Da, Db, Dc, Dd, ca, cb, cc, cd))

    # R3: pick_hz on the three worked stat sets
    def mkstats(n128):
        s = dict()
        s[0] = dict(tau4=30.0, nmean=1000.0, M4=5.0, R4=5.0, S4=5.0)
        s[32] = dict(tau4=39.0, nmean=990.0, M4=5.0, R4=5.0, S4=5.0)   # +9: T1 must fail (Claude, planted-bug gap)
        s[128] = dict(tau4=41.0, nmean=n128, M4=1.0, R4=1.0, S4=1.0)
        s[512] = dict(tau4=50.0, nmean=800.0, M4=2.0, R4=2.0, S4=2.0)
        s[2048] = dict(tau4=60.0, nmean=300.0, M4=3.0, R4=3.0, S4=3.0)
        return s
    hz_mid, flags = pick_hz(mkstats(700.0))
    good = (hz_mid == 128 and flags[32] == (False, True, True)
            and flags[2048] == (True, False, True))
    hz_mid2, _ = pick_hz(mkstats(699.0))
    good = good and hz_mid2 == 512
    st3 = mkstats(700.0)
    for hz in HZ_LADDER:
        if hz > 0:
            st3[hz]['nmean'] = 100.0
    hz_mid3, _ = pick_hz(st3)
    good = good and hz_mid3 is None
    check('R3', good, 'hz_mid=%s/%s/%s flags32=%s flags2048=%s'
          % (hz_mid, hz_mid2, hz_mid3, flags[32], flags[2048]))

    # R4: costs
    c1 = costs(1000, 500, 10486)
    c2 = costs(1000, 100, 10486)
    c3 = costs(20000, 500, 10486)
    c4 = costs(1000, 0, 10486)
    good = (c1 == (6250, 131072, False, False) and c2 == (6250, 262144, False, True)
            and c3 == (65536, 262144, True, True) and c4[1] == 0)
    check('R4', good, 'got %s %s %s mk4=%d' % (c1, c2, c3, c4[1]))

    # R5: terms
    H_sum, H_n, Wm_sum, Wm_n = terms([65536, 65536, 1000], [0, 16, 17],
                                     [16384, 0, 65536], [65536, 65536, 65536],
                                     32768, 2048, 655)
    check('R5', H_sum == 2048 and H_n == 2 and Wm_sum == 818 and Wm_n == 2,
          'got H_sum=%d H_n=%d Wm_sum=%d Wm_n=%d' % (H_sum, H_n, Wm_sum, Wm_n))

    # R6: params
    p = params('CTRL', 'FAST', 3, 2048, 100, 200)
    good = (p.tox_on == 1 and p.tox_hz16 == 0 and p.tox_mk16 == 100 and p.tox_tc16 == 200
            and p.chem_k == 0 and p.chem_scramble == 0 and p.chem_preset == 0
            and p.mut_sigma == 0.05 and p.chem_mut16 == 65536 and p.chem_size == 10
            and p.chem_jump16 == 66 and p.N == 128 and p.n0 == 1000 and p.seed == 3)
    q = params('SCR', 'SLOW', 2, 32, 1, 2)
    good = good and (q.chem_k == 1024 and q.chem_scramble == 1 and q.tox_hz16 == 32
                     and q.mut_sigma == 0.005 and q.chem_mut16 == 6554 and q.chem_size == 8)
    check('R6', good, 'CTRL tox_hz16=%d mut_sigma=%s; SCR k=%d scr=%d hz=%d'
          % (p.tox_hz16, p.mut_sigma, q.chem_k, q.chem_scramble, q.tox_hz16))

    # R7: one tiny GPU arm
    import kin_tmp; kin_tmp.use()
    tmp = tempfile.mkdtemp()
    summary = arm_run('OFF', 'SLOW', 1, 2048, 65536, 16384, 0.1, tmp, every=43,
                      spinup=1.0, N=32, n0=400, capacity=30000, sun=375.0)
    folder = os.path.join(tmp, 'OFF_SLOW_s1_hz2048')
    with open(os.path.join(folder, 'snap.csv')) as fh:
        lines = fh.read().strip().split('\n')
    rows = load(folder)
    good = summary['overflow'] is False and summary['max_err'] == 0
    good = good and lines[0] == ','.join(COLS)
    good = good and len(rows) == 11
    good = good and [r['t'] for r in rows] == [i * 43 for i in range(11)]
    good = good and all(r['nM'] + r['nX'] + r['nR'] + r['nS'] == r['n_alive']
                        for r in rows)
    good = good and all(sum(r['%s_%s' % (c, h)] for c in CLASSES for h in HABS)
                        == r['n_alive'] for r in rows)
    good = good and sum(r['births'] for r in rows) == summary['births_total']
    good = good and rows[0]['births'] == 0
    good = good and 50.0 <= rows[0]['mean_tau'] <= 77.0   # founders' tau uniform 0..127 (Claude, planted-bug gap)
    good = good and sum(r['harm'] for r in rows) > 0
    check('R7', good, 'rows=%d births=%d harm=%d max_err=%d overflow=%s'
          % (len(rows), summary['births_total'], sum(r['harm'] for r in rows),
             summary['max_err'], summary['overflow']))

    if ok:
        print('SA RUN SELFTEST OK', flush=True)
        return 0
    return 1


def main(argv):
    ap = argparse.ArgumentParser(description='Toxin study runner (spec SA v2 Part 2)')
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument('--selftest', action='store_true')
    mode.add_argument('--titrate', action='store_true')
    mode.add_argument('--arm', type=str, default=None, help='OFF / ON / SCR / CTRL')
    ap.add_argument('--speed', default='SLOW', choices=sorted(SPEEDS))
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--hz', type=int, default=2048)
    ap.add_argument('--mk', type=int, default=65536)
    ap.add_argument('--tc', type=int, default=16384)
    ap.add_argument('--days', type=float, default=2.0)
    ap.add_argument('--out', default=None)
    args = ap.parse_args(argv)
    if args.out:
        run = args.out
    else:
        here = os.path.dirname(os.path.abspath(__file__))
        run = os.path.normpath(os.path.join(here, os.pardir, 'runs', 'sa'))
    if args.selftest:
        return selftest()
    if args.titrate:
        titrate(run)
        return 0
    if args.arm not in ARMS:
        ap.error('unknown arm %r' % args.arm)
    arm_run(args.arm, args.speed, args.seed, args.hz, args.mk, args.tc,
            args.days, run)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
