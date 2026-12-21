# sa_report.py -- Study A REPORT (spec SA v2 Part 2, job SA-REPORT): run the 24 main
# Study A runs and read them by the pre-registered rules; grid, report, extend, selftest.
# Imports: stdlib + numpy + sa_run (DAY, EVERY, CLASSES, HABS, ARMS, SPEEDS, arm_run, load).
import argparse
import json
import math
import os
import sys

import numpy as np

from sa_run import (DAY, EVERY, CLASSES, HABS, ARMS, SPEEDS, arm_run, load, COLS)

SEEDS = (2, 3, 4)
SPEED_NAMES = ('SLOW', 'FAST')
ARM_NAMES = ('OFF', 'ON', 'SCR', 'CTRL')
COS120 = math.cos(math.radians(120))
SIN120 = math.sin(math.radians(120))
COS240 = math.cos(math.radians(240))
SIN240 = math.sin(math.radians(240))
HERE = os.path.dirname(os.path.abspath(__file__))


def tri_point(m, r, s):
    """(x, y) of (m, r, s) renormalised so m + r + s = 1 (X left out)."""
    tot = m + r + s
    if tot == 0:
        return (float('nan'), float('nan'))
    m, r, s = m / tot, r / tot, s / tot
    x = m + r * COS120 + s * COS240
    y = r * SIN120 + s * SIN240
    return (x, y)


def winding(pts):
    """Signed winding of pts about their mean in turns; steps wrapped into (-pi, pi]."""
    if len(pts) < 2:
        return 0.0
    n = len(pts)
    cx = sum(p[0] for p in pts) / n
    cy = sum(p[1] for p in pts) / n
    th = [math.atan2(p[1] - cy, p[0] - cx) for p in pts]
    tot = 0.0
    for i in range(n - 1):
        d = (th[i + 1] - th[i]) % (2 * math.pi)
        if d > math.pi:
            d -= 2 * math.pi
        tot += d
    return tot / (2 * math.pi)


def null95(pts, n=200, seed=28):
    """95th percentile of winding over n random orders of pts."""
    rng = np.random.default_rng(seed)
    ws = []
    for _ in range(n):
        order = rng.permutation(len(pts))
        ws.append(winding([pts[i] for i in order]))
    return float(np.percentile(ws, 95))


def day_rows(rows, d):
    """Day 0 = the t == 0 rows; day d >= 1 = rows with (d-1)*DAY < t <= d*DAY."""
    if d == 0:
        return [r for r in rows if r['t'] == 0]
    lo = (d - 1) * DAY
    hi = d * DAY
    return [r for r in rows if lo < r['t'] <= hi]


def dmean(rows, d, col):
    """Mean of col over day d's rows; nan if there are none."""
    vals = [r[col] for r in day_rows(rows, d)]
    vals = [v for v in vals if v is not None and not math.isnan(v)]
    if not vals:
        return float('nan')
    return float(np.mean(vals))


def share_c(rows, d, c):
    """Class SHARE on day d: dmean(n+c) / dmean(n_alive); nan if 0 alive."""
    alive = dmean(rows, d, 'n_alive')
    if math.isnan(alive) or alive == 0:
        return float('nan')
    return dmean(rows, d, 'n' + c) / alive


def summarize(rows):
    """One run's summary: day-0 / day-16 stats, day-16 shares and gains, cycle geometry."""
    s = {}
    s['tau0'] = dmean(rows, 0, 'mean_tau')
    s['w3_0'] = dmean(rows, 0, 'mean_w3')
    s['tau16'] = dmean(rows, 16, 'mean_tau')
    s['w3_16'] = dmean(rows, 16, 'mean_w3')
    s['share16'] = dict((c, share_c(rows, 16, c)) for c in CLASSES)
    s['g3M16'] = dmean(rows, 16, 'g3_M')
    s['g3S16'] = dmean(rows, 16, 'g3_S')
    pts = [tri_point(share_c(rows, d, 'M'), share_c(rows, d, 'R'), share_c(rows, d, 'S'))
           for d in range(4, 17)]
    s['pts'] = pts
    s['W'] = winding(pts)
    s['W95'] = null95(pts)
    s['D_by_day'] = dict((d, dmean(rows, d, 'D')) for d in range(0, 17))
    s['corr_by_day'] = dict((d, dmean(rows, d, 'corr')) for d in range(0, 17))
    s['X16'] = s['share16']['X']
    return s


def _gt(a, b):
    """Strict > with any nan -> False."""
    if a is None or b is None or math.isnan(a) or math.isnan(b):
        return False
    return a > b


def _ge(a, b):
    """>= with any nan -> False."""
    if a is None or b is None or math.isnan(a) or math.isnan(b):
        return False
    return a >= b


def verdicts(S):
    """The pre-registered readings over S = {(arm, speed, seed): summarize(rows)}."""
    V = {}
    for speed in SPEED_NAMES:
        armsd = {}
        ctrl_ok = True
        for seed in SEEDS:
            c = S[('CTRL', speed, seed)]
            if not (_gt(c['tau0'], c['tau16']) and _gt(c['w3_0'], c['w3_16'])):
                ctrl_ok = False
        ext = []
        for arm in ARM_NAMES:
            per_seed = {}
            for seed in SEEDS:
                a = S[(arm, speed, seed)]
                c = S[('CTRL', speed, seed)]
                ps = _ge(a['w3_16'], 2 * c['w3_16'])
                co = all(_ge(a['share16'][x], 0.05) and _ge(a['share16'][x], 2 * c['share16'][x])
                         for x in ('M', 'R', 'S'))
                ow = any(_ge(a['share16'][x], 0.95) for x in CLASSES)
                cy = _ge(a['W'], 1.0) and _gt(a['W'], a['W95']) and _gt(a['W'], c['W'])
                ex = (not math.isnan(a['W'])) and 0.5 <= a['W'] < 1
                per_seed[str(seed)] = dict(PERSIST=ps, COEXIST=co, ONE_WINS=ow,
                                           CYCLE=cy, EXTEND=ex)
                if ex:
                    ext.append([arm, seed])
            cnt = lambda k: sum(1 for v in per_seed.values() if v[k])
            armsd[arm] = dict(per_seed=per_seed, PERSIST=cnt('PERSIST') >= 2,
                              ONE_WINS=cnt('ONE_WINS') >= 2,
                              PRED_RPS=sum(1 for v in per_seed.values()
                                           if v['COEXIST'] and v['CYCLE']) >= 2)
        avoid = 0
        for seed in SEEDS:
            o = S[('ON', speed, seed)]
            sc = S[('SCR', speed, seed)]
            do = o['g3M16'] - o['g3S16']
            ds = sc['g3M16'] - sc['g3S16']
            if _gt(do, 0.0) and _gt(do, ds):
                avoid += 1
        V[speed] = dict(CONTROL_ok=ctrl_ok, arms=armsd, AVOID=avoid >= 2, EXTEND=ext)
    matter = []
    for arm in ARM_NAMES:
        if any(V['SLOW']['arms'][arm][k] != V['FAST']['arms'][arm][k]
               for k in ('PERSIST', 'ONE_WINS', 'PRED_RPS')):
            matter.append(arm)
    V['SPEED_MATTERS'] = matter
    return V


def habitat_shares(rows, d):
    """{class: {habitat: dmean(class_h) / dmean(n_alive)}} on day d."""
    alive = dmean(rows, d, 'n_alive')
    out = {}
    for c in CLASSES:
        hs = {}
        for h in HABS:
            v = dmean(rows, d, '%s_%s' % (c, h))
            hs[h] = (v / alive) if (alive and not math.isnan(alive) and alive != 0) else float('nan')
        out[c] = hs
    return out


def tod_shares(rows):
    """24 bins of the rows with 7*DAY < t <= 16*DAY; bin = int((t % DAY) * 24 / DAY)."""
    bins = [[] for _ in range(24)]
    for r in rows:
        if 7 * DAY < r['t'] <= 16 * DAY:
            bins[int((r['t'] % DAY) * 24 / DAY)].append(r)
    out = []
    for b in bins:
        if not b:
            out.append(dict((c, float('nan')) for c in CLASSES))
            continue
        alive = float(np.mean([r['n_alive'] for r in b]))
        sh = {}
        for c in CLASSES:
            sh[c] = float(np.mean([r['n' + c] for r in b])) / alive if alive else float('nan')
        out.append(sh)
    return out


def tox_habitat(rows, d):
    """Day d means of tox_bare, tox_edge, tox_forest (report only)."""
    return dict((k, dmean(rows, d, k)) for k in ('tox_bare', 'tox_edge', 'tox_forest'))


def run_name(arm, speed, seed, hz):
    """Folder name arm_run uses inside its out dir."""
    return '%s_%s_s%d_hz%d' % (arm, speed, seed, hz)


def grid(out, hz, mk, tc):
    """The 24 main runs at 16 days; skip a run whose folder already has summary.json."""
    main_dir = os.path.join(out, 'main')
    with open(os.path.join(out, 'grid.json'), 'w') as fh:
        json.dump(dict(hz=hz, mk=mk, tc=tc), fh)
    done = 0
    for speed in SPEED_NAMES:
        for arm in ARM_NAMES:
            for seed in SEEDS:
                folder = os.path.join(main_dir, run_name(arm, speed, seed, hz))
                if os.path.exists(os.path.join(folder, 'summary.json')):
                    continue
                arm_run(arm, speed, seed, hz, mk, tc, 16.0, main_dir)
                done += 1
                print('grid done %s %s s%d' % (arm, speed, seed))
    print('grid: %d run(s) executed, 24 total' % done)


def _load_main(out):
    """{run folder name: rows} for every main run folder with a snap.csv."""
    main_dir = os.path.join(out, 'main')
    rows_by_run = {}
    if os.path.isdir(main_dir):
        for name in sorted(os.listdir(main_dir)):
            folder = os.path.join(main_dir, name)
            if os.path.isdir(folder) and os.path.exists(os.path.join(folder, 'snap.csv')):
                rows_by_run[name] = load(folder)
    return rows_by_run


def _key(name):
    """Folder name -> (arm, speed, seed)."""
    parts = name.split('_')
    return (parts[0], parts[1], int(parts[2][1:]))


def report(out):
    """Load every main run, apply the rules, write report.json, print the readings."""
    rows_by_run = _load_main(out)
    S = {}
    summaries = {}
    habitat = {}
    tod = {}
    tox = {}
    for name, rows in rows_by_run.items():
        s = summarize(rows)
        S[_key(name)] = s
        summaries[name] = dict((k, v) for k, v in s.items() if k != 'pts')
        habitat[name] = dict((str(d), habitat_shares(rows, d)) for d in (8, 12, 16))
        tod[name] = tod_shares(rows)
        tox[name] = dict((str(d), tox_habitat(rows, d)) for d in (8, 12, 16))
    V = verdicts(S)
    with open(os.path.join(out, 'report.json'), 'w') as fh:
        json.dump(dict(verdicts=V, summaries=summaries, habitat=habitat,
                       tod=tod, tox=tox), fh, indent=1)
    for speed in SPEED_NAMES:
        v = V[speed]
        for arm in ARM_NAMES:
            a = v['arms'][arm]
            cnt = lambda k: sum(1 for ps in a['per_seed'].values() if ps[k])
            ws = [S[(arm, speed, sd)]['W'] for sd in SEEDS]
            print('%s %s PERSIST %d/3 COEXIST %d/3 ONE_WINS %d/3 CYCLE %d/3 W [%s] PRED_RPS %s'
                  % (speed, arm, cnt('PERSIST'), cnt('COEXIST'), cnt('ONE_WINS'), cnt('CYCLE'),
                     ', '.join('%.4f' % w for w in ws), a['PRED_RPS']))
        print('%s CONTROL_ok %s AVOID %s EXTEND %s' % (speed, v['CONTROL_ok'], v['AVOID'], v['EXTEND']))
    print('SPEED_MATTERS %s' % V['SPEED_MATTERS'])


def extend(out):
    """Re-run every EXTEND run to 24 days in out/extend and print its W."""
    gp = os.path.join(out, 'grid.json')
    if not os.path.exists(gp):
        print('extend: no grid.json in %s; run --grid first' % out)
        return 1
    with open(gp) as fh:
        gpj = json.load(fh)
    hz, mk, tc = gpj['hz'], gpj['mk'], gpj['tc']
    rows_by_run = _load_main(out)
    S = {}
    for name, rows in rows_by_run.items():
        S[_key(name)] = summarize(rows)
    V = verdicts(S)
    ext_dir = os.path.join(out, 'extend')
    for speed in SPEED_NAMES:
        for arm, seed in V[speed]['EXTEND']:
            folder = os.path.join(ext_dir, run_name(arm, speed, seed, hz))
            if not os.path.exists(os.path.join(folder, 'snap.csv')):
                arm_run(arm, speed, seed, hz, mk, tc, 24.0, ext_dir)
            rows = load(folder)
            pts = [tri_point(share_c(rows, d, 'M'), share_c(rows, d, 'R'), share_c(rows, d, 'S'))
                   for d in range(4, 25)]
            print('extend %s %s s%d W %.6f' % (arm, speed, seed, winding(pts)))
    return 0


def check(name, ok, msg):
    print('CHECK %s %s %s' % (name, 'PASS' if ok else 'FAIL', msg))
    return ok


def selftest():
    ok = True
    # P1 tri_point.
    p = tri_point(1, 0, 0)
    ok &= check('P1a', abs(p[0] - 1) < 1e-9 and abs(p[1]) < 1e-9, str(p))
    p = tri_point(0, 2, 0)
    ok &= check('P1b', abs(p[0] + 0.5) < 1e-9 and abs(p[1] - 0.866025403784) < 1e-9, str(p))
    p = tri_point(1, 1, 1)
    ok &= check('P1c', abs(p[0]) < 1e-9 and abs(p[1]) < 1e-9, str(p))
    # P2 winding.
    pts12 = [(math.cos(math.radians(30 * i)), math.sin(math.radians(30 * i))) for i in range(12)]
    w = winding(pts12)
    ok &= check('P2a', abs(w - 11.0 / 12.0) < 1e-9, 'W=%.9f want 0.916666667' % w)
    w = winding(pts12[::-1])
    ok &= check('P2b', abs(w + 11.0 / 12.0) < 1e-9, 'W=%.9f want -0.916666667' % w)
    pts3 = [(math.cos(math.radians(170)), math.sin(math.radians(170))),
            (math.cos(math.radians(-170)), math.sin(math.radians(-170))), (1.0, 0.0)]
    w = winding(pts3)
    ok &= check('P2c', abs(w - 0.540851) < 1e-6, 'W=%.9f want 0.540851 not -0.459149' % w)
    # P3 null95.
    a = null95(pts12)
    b = null95(pts12)
    ok &= check('P3a', a == b, 'null95 %.9f == %.9f' % (a, b))
    rng = np.random.default_rng(28)
    ws = [winding([pts12[i] for i in rng.permutation(len(pts12))]) for _ in range(200)]
    nhi = sum(1 for v in ws if v > 11.0 / 12.0)
    # Spec fix (Claude, 12/15): P3b was backwards; one clean loop does NOT beat the shuffle null (indep. 2.34).
    ok &= check('P3b', 11.0 / 12.0 < a and 1.5 < a < 3.0, 'null95 %.9f > 0.916666667, in (1.5,3) (%d/200 random orders > 11/12, max %.3f)'
                % (a, nhi, max(ws)))
    # P4 verdicts on hand-made summaries.
    def mk(**kw):
        d = dict(tau0=float('nan'), w3_0=float('nan'), tau16=float('nan'), w3_16=float('nan'),
                 share16=dict((c, float('nan')) for c in CLASSES), g3M16=float('nan'),
                 g3S16=float('nan'), W=float('nan'), W95=float('nan'), X16=float('nan'))
        d.update(kw)
        return d

    def build(ctrlS):
        S = {}
        for speed in SPEED_NAMES:
            for seed in SEEDS:
                S[('CTRL', speed, seed)] = mk(
                    tau0=50, w3_0=0.30, tau16=40, w3_16=0.10,
                    share16=dict(M=0.02, X=0.10, R=0.03, S=ctrlS), W=0.1, W95=0.8)
                S[('OFF', speed, seed)] = mk(
                    w3_16=0.25, share16=dict(M=0.30, X=0.05, R=0.25, S=0.40),
                    W=1.2 if seed in (2, 3) else 0.7, W95=0.9)
                S[('ON', speed, seed)] = mk(
                    w3_16=0.15, share16=dict(M=0.20, X=0.00, R=0.05, S=0.75),
                    W=0.2, W95=0.9, g3M16=10, g3S16=-5)
                S[('SCR', speed, seed)] = mk(
                    w3_16=0.12, share16=dict(M=0.10, X=0.00, R=0.04, S=0.86),
                    W=0.1, W95=0.9, g3M16=2, g3S16=1)
        return S
    VF = verdicts(build(0.85))
    V = VF['SLOW']
    cnt = lambda arm, k: sum(1 for ps in V['arms'][arm]['per_seed'].values() if ps[k])
    ok &= check('P4ctl', V['CONTROL_ok'], 'CONTROL_ok True (40<50, 0.10<0.30)')
    ok &= check('P4persist', cnt('OFF', 'PERSIST') == 3 and cnt('ON', 'PERSIST') == 0,
                'PERSIST OFF %d/3, ON %d/3 (0.25>=0.20, 0.15<0.20)'
                % (cnt('OFF', 'PERSIST'), cnt('ON', 'PERSIST')))
    ok &= check('P4coexist', cnt('OFF', 'COEXIST') == 0 and cnt('ON', 'COEXIST') == 0,
                'COEXIST OFF %d/3 (S .40<2x.85), ON %d/3'
                % (cnt('OFF', 'COEXIST'), cnt('ON', 'COEXIST')))
    cy = V['arms']['OFF']['per_seed']
    ok &= check('P4cycle', cy['2']['CYCLE'] and cy['3']['CYCLE'] and not cy['4']['CYCLE'],
                'CYCLE OFF seeds 2,3 only')
    ok &= check('P4extend', V['EXTEND'] == [['OFF', 4]], 'EXTEND %s' % V['EXTEND'])
    ok &= check('P4prps', not V['arms']['OFF']['PRED_RPS'], 'PRED_RPS OFF False')
    ok &= check('P4onewins', not any(cnt(a, 'ONE_WINS') for a in ARM_NAMES), 'ONE_WINS none')
    ok &= check('P4avoid', V['AVOID'], 'AVOID True (ON 15 > 0 and > SCR 1, 3/3)')
    ok &= check('P4speed', VF['SPEED_MATTERS'] == [], 'SPEED_MATTERS %s (hand-made alike)'
                % VF['SPEED_MATTERS'])
    V2 = verdicts(build(0.15))['SLOW']
    c2 = lambda arm, k: sum(1 for ps in V2['arms'][arm]['per_seed'].values() if ps[k])
    ok &= check('P4v2', c2('OFF', 'COEXIST') == 3 and V2['arms']['OFF']['PRED_RPS']
                and c2('ON', 'COEXIST') == 0,
                'COEXIST OFF %d/3, PRED_RPS OFF %s, COEXIST ON %d/3 (R .05 < 2x.03)'
                % (c2('OFF', 'COEXIST'), V2['arms']['OFF']['PRED_RPS'], c2('ON', 'COEXIST')))
    # P5 summarize on synthetic rows.
    def row(t, **kw):
        r = dict((c, 0.0) for c in COLS)
        r['t'] = t
        r.update(kw)
        return r
    rows = [row(0, n_alive=100, mean_tau=50, mean_w3=0.5)]
    for d in range(1, 17):
        for t in (d * DAY - 2000, d * DAY):
            rows.append(row(t, n_alive=100, nM=40, nX=0, nR=30, nS=30,
                            mean_tau=20, mean_w3=0.25))
    s = summarize(rows)
    close = lambda a, b: abs(a - b) < 1e-9
    ok &= check('P5', close(s['tau0'], 50) and close(s['tau16'], 20) and close(s['w3_0'], 0.5)
                and close(s['w3_16'], 0.25) and close(s['share16']['M'], 0.4)
                and close(s['share16']['X'], 0.0) and close(s['share16']['R'], 0.3)
                and close(s['share16']['S'], 0.3) and close(s['W'], 0.0),
                'tau0 %s tau16 %s w3_0 %s w3_16 %s W %s shares %s'
                % (s['tau0'], s['tau16'], s['w3_0'], s['w3_16'], s['W'], s['share16']))
    # P6 tod bins.
    rows6 = [row(8 * DAY + 538, n_alive=100, nM=1), row(8 * DAY + 537, n_alive=100, nM=2),
             row(9 * DAY, n_alive=100, nM=3), row(7 * DAY, n_alive=100, nM=4)]
    bins = tod_shares(rows6)
    m = [bins[i]['M'] for i in range(24)]
    ok &= check('P6', close(bins[3]['M'], 0.01) and close(bins[2]['M'], 0.02)
                and close(bins[0]['M'], 0.03) and not any(close(x, 0.04) for x in m),
                'bin3 %.4f bin2 %.4f bin0 %.4f, day-7 row nowhere'
                % (bins[3]['M'], bins[2]['M'], bins[0]['M']))
    # P7 spec-gap checks (Claude, 12/15, from planted bugs mutants-SAREPORT.txt).
    w = winding([(1.0, 0.0), (-1.0, 0.0)])
    ok &= check('P7a', close(w, 0.5), 'exact pi step -> +0.5 turn, got %s' % w)
    r7 = [row(DAY, mean_tau=1.0), row(2 * DAY, mean_tau=2.0)]
    ok &= check('P7b', close(dmean(r7, 1, 'mean_tau'), 1.0) and close(dmean(r7, 2, 'mean_tau'), 2.0),
                't = d*DAY belongs to day d')
    S7 = build(0.85)
    for sp in SPEED_NAMES:
        for sd in SEEDS:
            S7[('CTRL', sp, sd)]['W'] = 1.5
    S7[('OFF', 'SLOW', 4)]['W'] = 0.5
    S7[('SCR', 'SLOW', 2)]['g3M16'] = 30
    S7[('SCR', 'SLOW', 3)]['g3M16'] = 30
    V7 = verdicts(S7)['SLOW']
    ok &= check('P7c', not any(v['CYCLE'] for v in V7['arms']['OFF']['per_seed'].values()),
                'CYCLE needs W > CTRL W (1.5)')
    ok &= check('P7d', ['OFF', 4] in V7['EXTEND'], 'EXTEND includes W = 0.5: %s' % V7['EXTEND'])
    ok &= check('P7e', not V7['AVOID'], 'AVOID False when SCR gap (29) > ON gap (15) on 2/3')
    ok &= check('P7f', len(s['pts']) == 13, 'cycle points = days 4..16 = 13, got %d' % len(s['pts']))
    print('SA REPORT SELFTEST OK' if ok else 'SA REPORT SELFTEST FAIL')
    return 0 if ok else 1


def main(argv):
    ap = argparse.ArgumentParser(description='Study A report (spec SA v2 Part 2, SA-REPORT)')
    ap.add_argument('--selftest', action='store_true')
    ap.add_argument('--grid', action='store_true')
    ap.add_argument('--hz', type=int)
    ap.add_argument('--mk', type=int)
    ap.add_argument('--tc', type=int)
    ap.add_argument('--report', action='store_true')
    ap.add_argument('--extend', action='store_true')
    ap.add_argument('--out', default=os.path.join(HERE, '..', 'runs', 'sa'))
    args = ap.parse_args(argv)
    if args.selftest:
        return selftest()
    if args.grid:
        if args.hz is None or args.mk is None or args.tc is None:
            print('grid needs --hz H --mk M --tc T')
            return 1
        grid(args.out, args.hz, args.mk, args.tc)
        return 0
    if args.report:
        report(args.out)
        return 0
    if args.extend:
        return extend(args.out)
    ap.print_help()
    return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
