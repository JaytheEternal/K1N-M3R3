# gate1_run.py -- Chemistry Gate 1 runner (spec G1, job G1-RUN). Runs the Gate 1 worlds on the GPU,
# writes the measures (cover trace, calibration, arm snapshots). Uses gate1_measures.py (G1-MEAS).
# Nothing imports a windowing library; numpy + hashlib + json + argparse only.
import argparse
import hashlib
import json
import math
import os
import sys
import tempfile
import time

import numpy as np

import chem_world as cw
import gate1_measures as gm
import globe_cpu as gc
import savegame

DAY_STEPS = 4300   # steps per day in this sim; 2150 steps = 0.5 day

# One snapshot row of snap.csv (spec G1-RUN C); order is fixed by the spec.
COLS = ['t', 'n_alive', 'nA', 'nB', 'births', 'push_med', 'pushA_med',
        'pushB_med', 'EA', 'EB', 'FA', 'FB', 'm3', 'm3_null', 'dispA', 'dispB',
        'reuse', 'speedA', 'speedB', 'energyA', 'energyB', 'forestA', 'forestB',
        'crowd_max', 'crowd_p99']

# Every key summary.json must have (spec G1-RUN D S1).
SUMMARY_KEYS = ['preset', 'klabel', 'k', 'scr', 'seed', 'spinup', 'scale',
                'floor', 'days', 'steps', 'rows', 'secs', 'max_err', 'overflow',
                'births_total', 'fingerprint']


def world_params(preset, k, scr, seed, spinup, scale, flr,
                 N=128, n0=1000, capacity=450000, sun=6000.0):
    """The exact Gate 1 world (spec G1). N, capacity and sun_total are passed
    here because their GlobeParams defaults are wrong for this study."""
    return gc.GlobeParams(N=N, F=4, n0=n0, capacity=capacity, seed=seed,
                          sun_total=sun, taxis_gain=0.0, mut_sigma=0.0,
                          forests=1, forest_share=0.5, forest_spinup=spinup,
                          chem_k=k, chem_scale=scale, chem_floor=flr,
                          chem_preset=preset, chem_preset_gain=64, chem_scramble=scr)


def fmt6(x):
    """One CSV cell: 6 decimals for floats, 'nan' for nan, int for ints."""
    if x is None:
        return 'nan'
    if isinstance(x, (int, np.integer)):
        return str(int(x))
    x = float(x)
    if math.isnan(x):
        return 'nan'
    return '%.6f' % x


def med2(x):
    """Median of x (nan when empty)."""
    x = np.asarray(x)
    if x.size == 0:
        return float('nan')
    return float(np.median(x))


def lin_mean(vals, lin, tag):
    """Mean of vals over the creatures whose lineage is tag (nan when none)."""
    m = lin == tag
    return float(np.mean(vals[m])) if bool(np.any(m)) else float('nan')


def row_line(row):
    """One snap.csv row in COLS order."""
    return ','.join(fmt6(row[c]) for c in COLS) + '\n'


def write_summary(folder, summary):
    with open(os.path.join(folder, 'summary.json'), 'w') as fh:
        json.dump(summary, fh, indent=1)


def make_summary(preset, klabel, k, scr, seed, spinup, scale, flr, days, steps,
                 rows, secs, max_err, overflow, births_total, fingerprint):
    return dict(preset=preset, klabel=klabel, k=k, scr=scr, seed=seed,
                spinup=spinup, scale=scale, floor=flr, days=days, steps=steps,
                rows=rows, secs=secs, max_err=max_err, overflow=overflow,
                births_total=births_total, fingerprint=fingerprint)


def arm(preset, klabel, k, scr, seed, spinup, scale, flr, out, days=2.0,
        steps=None, snap=179, keep_from=1075, lag=43,
        N=128, n0=1000, capacity=450000, sun=6000.0):
    """One arm run (spec G1-RUN C): snapshot rows in <out>/<name>/snap.csv and
    summary.json. snap / keep_from / lag / steps are the four timing numbers."""
    if steps is None:
        steps = int(round(days * DAY_STEPS))
    name = 'p%d_%s_s%d' % (preset, klabel, seed)
    if scr == 1:
        name += '_scr'
    folder = os.path.join(out, name)
    os.makedirs(folder, exist_ok=True)
    t0 = time.perf_counter()
    p = world_params(preset, k, scr, seed, spinup, scale, flr,
                     N=N, n0=n0, capacity=capacity, sun=sun)
    world = savegame.make('gpu', p)   # fresh world; forest spin-up already ran
    nbr = world.geom['nbr']
    S = world.p.S
    kept = []
    j = 1
    while True:
        tj = snap * j
        if tj + lag > steps:
            break
        if tj >= keep_from:
            kept.append(tj)
        j += 1
    kept_set = set(kept)
    rows = 0
    births_since = 0
    births_total = 0
    max_err = 0
    pending = None   # (t_j, row, P0, idx, lin) waiting for the lag finish
    fh = open(os.path.join(folder, 'snap.csv'), 'w')
    fh.write(','.join(COLS) + '\n')
    try:
        while world.t < steps:
            L = world.step()
            births_since += int(L['births'])
            births_total += int(L['births'])
            max_err = max(max_err, abs(int(L['error'])))
            if L['overflow']:
                summary = make_summary(preset, klabel, k, scr, seed, spinup,
                                       scale, flr, days, steps, rows,
                                       time.perf_counter() - t0, max_err, True,
                                       births_total, '')
                write_summary(folder, summary)
                fh.close()
                print('OVERFLOW', flush=True)
                sys.exit(5)
            t = world.t
            if t in kept_set:
                P0 = world.get_parts()
                field = world.get_field()
                genes = world.genes()
                cover = world.forest.cover_soil()[0]
                idx, sq = gm.alive_squares(P0, N)
                lin = gm.lineage(genes, idx)
                cls = gm.habitat(cover, nbr)
                cx, cy = gm.chem_push(field, nbr, sq, genes[idx], k, scale, flr)
                row = dict(t=t, n_alive=int(idx.size),
                           nA=int(np.count_nonzero(lin == 1)),
                           nB=int(np.count_nonzero(lin == -1)),
                           births=births_since)
                births_since = 0
                sel_a = lin == 1
                sel_b = lin == -1
                row['push_med'] = med2(np.concatenate([np.abs(cx), np.abs(cy)]))
                row['pushA_med'] = med2(np.concatenate(
                    [np.abs(cx[sel_a]), np.abs(cy[sel_a])]))
                row['pushB_med'] = med2(np.concatenate(
                    [np.abs(cx[sel_b]), np.abs(cy[sel_b])]))
                ex = gm.exposure(field[2].astype(np.int64), sq, lin, cls)
                row['EA'] = ex['EA']
                row['EB'] = ex['EB']
                row['FA'] = ex['FA']
                row['FB'] = ex['FB']
                if preset == 1:
                    row['m3'], row['m3_null'] = gm.segregation(sq, lin, cover,
                                                               nbr, N)
                else:
                    row['m3'] = float('nan')
                    row['m3_null'] = float('nan')
                row['crowd_max'], row['crowd_p99'] = gm.crowding(sq, S)
                sp = gm.speed(P0, idx)
                row['speedA'] = lin_mean(sp, lin, 1)
                row['speedB'] = lin_mean(sp, lin, -1)
                e0 = P0[4].astype(np.float64)[idx]
                row['energyA'] = lin_mean(e0, lin, 1)
                row['energyB'] = lin_mean(e0, lin, -1)
                cov = (np.asarray(cover)[sq] != 0).astype(np.float64)
                row['forestA'] = lin_mean(cov, lin, 1)
                row['forestB'] = lin_mean(cov, lin, -1)
                pending = (t, row, P0, idx, lin)
            elif pending is not None and t == pending[0] + lag:
                P1 = world.get_parts()
                mask, dist = gm.dispersal(pending[2], P1, N)
                midx = np.flatnonzero(mask)
                pos = np.searchsorted(pending[3], midx)   # masked slots are a subset of idx
                lm = pending[4][pos]
                row = pending[1]
                ma = lm == 1
                row['dispA'] = float(np.mean(dist[ma])) if bool(np.any(ma)) else float('nan')
                mb = lm == -1
                row['dispB'] = float(np.mean(dist[mb])) if bool(np.any(mb)) else float('nan')
                row['reuse'] = gm.reuse_count(pending[2], P1, mask, world.p.split_q)
                fh.write(row_line(row))
                rows += 1
                pending = None
    finally:
        fh.close()
    secs = time.perf_counter() - t0
    fp = hashlib.md5()
    fp.update(world.get_parts().tobytes())
    fp.update(world.get_field().tobytes())
    fp.update(world.genome().tobytes())
    summary = make_summary(preset, klabel, k, scr, seed, spinup, scale, flr,
                           days, steps, rows, secs, max_err, False,
                           births_total, fp.hexdigest())
    write_summary(folder, summary)
    print('ARM DONE %s' % name, flush=True)
    return summary


def cover_trace(seed, out):
    """Spec G1-RUN A: forest-only cover share at 10-day spin-ups, 0..80 days."""
    os.makedirs(out, exist_ok=True)
    fh = open(os.path.join(out, 'cover.csv'), 'w')
    fh.write('days,cover_share\n')
    for d in range(0, 81, 10):
        # preset 1, k 0, scr 0; the forest ignores creatures, small capacity saves memory
        p = world_params(1, 0, 0, seed, float(d), 64, 1024, capacity=20000)
        world = savegame.make('gpu', p)
        cover = world.forest.cover_soil()[0]
        share = float(np.mean(cover != 0)) if cover.size else float('nan')
        print('COVER %d %.6f' % (d, share), flush=True)
        fh.write('%d,%.6f\n' % (d, share))
        del world   # free the GPU world before the next one
    fh.close()


def calibrate(spinup, seed, out):
    """Spec G1-RUN B: 2150 steps (0.5 day), calib constants + field medians."""
    os.makedirs(out, exist_ok=True)
    p = world_params(1, 0, 0, seed, spinup, 64, 1024)
    world = savegame.make('gpu', p)
    alive_list = []
    for _ in range(2150):
        L = world.step()
        if world.t % 179 == 0:
            alive_list.append(int(L['n_alive']))
    P = world.get_parts()
    field = world.get_field()
    nbr = world.geom['nbr']
    cover = np.asarray(world.forest.cover_soil()[0])
    idx, sq = gm.alive_squares(P, p.N)
    rng = np.random.default_rng(7)
    pick = rng.choice(idx, size=min(4000, int(idx.size)), replace=False)
    squares = sq[np.searchsorted(idx, pick)]   # square ids of the picked slots (pick = slot ids; sq is by position in idx)
    st = cw.calib_stats(field, nbr, squares, 32768, 64)
    f2 = field[2].astype(np.int64)
    f3 = field[3].astype(np.int64)
    forest = cover != 0
    bare = ~forest
    data = dict(st)
    data['spinup'] = spinup
    data['seed'] = seed
    data['med_field2_forest'] = med2(f2[forest])
    data['med_field3_forest'] = med2(f3[forest])
    data['med_field2_bare'] = med2(f2[bare])
    data['med_field3_bare'] = med2(f3[bare])
    data['n_alive'] = alive_list
    with open(os.path.join(out, 'calib.json'), 'w') as fh:
        json.dump(data, fh, indent=1)
    for key in data:
        print('%s %s' % (key, data[key]), flush=True)
    print('CALIB DONE', flush=True)


def selftest():
    """Spec G1-RUN D: tiny GPU worlds, the SAME arm function, 5 checks."""
    ok = True

    def check(name, cond):
        nonlocal ok
        ok = ok and bool(cond)
        print('%s: %s' % (name, 'PASS' if cond else 'FAIL'), flush=True)

    import kin_tmp; kin_tmp.use()
    tmp = tempfile.mkdtemp(prefix='g1_selftest_')
    tiny = dict(N=32, n0=400, capacity=30000, sun=375.0)

    def run(preset, klabel, k):
        # steps 600, snapshot every 100, keep from 200, lag 43
        try:
            return arm(preset, klabel, k, 0, 1, 2.0, 64, 1024, tmp,
                       steps=600, snap=100, keep_from=200, lag=43, **tiny)
        except SystemExit:
            return None

    def read_lines(folder):
        path = os.path.join(folder, 'snap.csv')
        if not os.path.exists(path):
            return None
        with open(path) as fh:
            return fh.read().strip().split('\n')

    def read_summary(folder):
        path = os.path.join(folder, 'summary.json')
        if not os.path.exists(path):
            return None
        with open(path) as fh:
            return json.load(fh)

    s1 = run(1, 'k4096', 4096)
    lines = read_lines(os.path.join(tmp, 'p1_k4096_s1'))
    sm = read_summary(os.path.join(tmp, 'p1_k4096_s1'))
    good = lines is not None and lines[0] == ','.join(COLS) and len(lines) >= 4
    if sm is not None:
        good = good and all(key in sm for key in SUMMARY_KEYS)
    check('S1 snap.csv + summary keys', good)

    s2 = run(1, 'k4096', 4096)
    check('S2 same run same fingerprint',
          s1 is not None and s2 is not None
          and s1['fingerprint'] == s2['fingerprint'] and s1['fingerprint'] != '')

    s3a = run(3, 'k4096', 4096)
    s3b = run(3, 'k0', 0)
    check('S3 preset3 k has no effect',
          s3a is not None and s3b is not None
          and s3a['fingerprint'] == s3b['fingerprint'])

    s4 = run(1, 'k0', 0)
    check('S4 k matters for preset1',
          s1 is not None and s4 is not None
          and s1['fingerprint'] != s4['fingerprint'])

    p = world_params(1, 0, 0, 1, 0.0, 64, 1024)
    check('S5 world_params defaults',
          p.N == 128 and p.capacity == 450000 and p.sun_total == 6000.0
          and p.taxis_gain == 0.0 and p.mut_sigma == 0.0)

    if ok:
        print('G1 RUN SELFTEST OK', flush=True)
        return 0
    return 1


def main():
    ap = argparse.ArgumentParser(description='Chemistry Gate 1 runner (GPU)')
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument('--cover-trace', dest='cover_trace', action='store_true')
    mode.add_argument('--calibrate', action='store_true')
    mode.add_argument('--arm', action='store_true')
    mode.add_argument('--selftest', action='store_true')
    ap.add_argument('--out', default=None)
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--spinup', type=float)
    ap.add_argument('--preset', type=int)
    ap.add_argument('--k', type=int)
    ap.add_argument('--klabel', default=None)
    ap.add_argument('--scramble', type=int, default=0, dest='scramble')
    ap.add_argument('--scale', type=int, default=64)
    ap.add_argument('--floor', type=int, default=1024)
    ap.add_argument('--days', type=float, default=2.0)
    args = ap.parse_args()
    out = args.out
    if out is None:
        here = os.path.dirname(os.path.abspath(__file__))
        out = os.path.normpath(os.path.join(here, os.pardir, 'runs', 'gate1'))
    if args.cover_trace:
        cover_trace(args.seed, out)
    elif args.calibrate:
        if args.spinup is None:
            ap.error('--calibrate needs --spinup')
        calibrate(args.spinup, args.seed, out)
    elif args.arm:
        if args.preset is None or args.k is None or args.klabel is None:
            ap.error('--arm needs --preset --k --klabel')
        if args.spinup is None:
            ap.error('--arm needs --spinup')
        arm(args.preset, args.klabel, args.k, args.scramble, args.seed,
            args.spinup, args.scale, args.floor, out, days=args.days)
    else:
        return selftest()
    return 0


if __name__ == '__main__':
    sys.exit(main())
