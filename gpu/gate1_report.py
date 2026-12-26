# gate1_report.py -- Chemistry Gate 1 report (spec G1, job G1-REPORT). Reads the
# finished Gate 1 runs, prints the results table and the PASS lines. CPU only,
# plain Python + numpy. Uses gate1_measures.py (gm.block_sd, gm.decide).
import argparse
import contextlib
import csv
import io
import json
import os
import shutil
import sys
import tempfile

import numpy as np

import gate1_measures as gm

# snap.csv columns in order (same as gate1_run.py); 't' is not a measure.
COLS = ['t', 'n_alive', 'nA', 'nB', 'births', 'push_med', 'pushA_med',
        'pushB_med', 'EA', 'EB', 'FA', 'FB', 'm3', 'm3_null', 'dispA', 'dispB',
        'reuse', 'speedA', 'speedB', 'energyA', 'energyB', 'forestA', 'forestB',
        'crowd_max', 'crowd_p99']
MEASURE_COLS = COLS[1:]

# klabel order used when sorting arms (spec G1).
KL_ORDER = ('k0', 'klow', 'kmid', 'khigh')

HERE = os.path.dirname(os.path.abspath(__file__))


def _mean(a):
    """nanmean of float array a; nan if every value is nan."""
    if bool(np.isfinite(a).any()):
        return float(np.nanmean(a))
    return float('nan')


def load_run(folder):
    """Everything in summary.json plus the snap.csv-derived columns.

    For each measure column c (every COLS except 't'): c + '_mean' is the
    nanmean of the column (nan if the column is all nan). Also EB_mean (mean of
    the EB column), EB_sd (gm.block_sd of the EB column, nan if the EB column
    has any nan), pop_mean (= n_alive_mean), crowd_max (int max of the
    crowd_max column) and push_med (median of the push_med column).
    push_med_early = median of push_med over the rows with t <= 2150.
    """
    with open(os.path.join(folder, 'summary.json')) as fh:
        out = json.load(fh)
    out['name'] = os.path.basename(folder)
    with open(os.path.join(folder, 'snap.csv')) as fh:
        rows = list(csv.DictReader(fh))
    col = dict()
    for c in MEASURE_COLS:
        col[c] = np.array([float(r[c]) for r in rows], np.float64)
    for c in MEASURE_COLS:
        out[c + '_mean'] = _mean(col[c])
    eb = col['EB']
    out['EB_mean'] = _mean(eb)
    if bool(np.isnan(eb).any()):
        out['EB_sd'] = float('nan')
    else:
        out['EB_sd'] = gm.block_sd(eb)
    out['pop_mean'] = out['n_alive_mean']
    out['crowd_max'] = int(np.nanmax(col['crowd_max']))
    out['push_med'] = float(np.median(col['push_med']))
    early = [float(r['push_med']) for r in rows if float(r['t']) <= 2150]
    out['push_med_early'] = float(np.median(early)) if early else float('nan')
    return out


def load_all(dir):
    """(runs sorted by preset, klabel order k0 klow kmid khigh, scr, seed;
    P from calib.json). Sub-folders without both summary.json and snap.csv
    are skipped with one WARN line naming them."""
    with open(os.path.join(dir, 'calib.json')) as fh:
        P = float(json.load(fh)['P'])
    runs = []
    for name in sorted(os.listdir(dir)):
        folder = os.path.join(dir, name)
        if not os.path.isdir(folder):
            continue
        has_sum = os.path.isfile(os.path.join(folder, 'summary.json'))
        has_snap = os.path.isfile(os.path.join(folder, 'snap.csv'))
        if not (has_sum and has_snap):
            print('WARN skipped %s: missing summary.json or snap.csv' % name)
            continue
        runs.append(load_run(folder))

    def order(r):
        klabel = r['klabel']
        return (r['preset'], klabel if klabel in KL_ORDER else len(KL_ORDER),
                r['scr'], r['seed'])

    runs.sort(key=order)
    return runs, P


def _arm_name(preset, klabel, scr):
    """Arm display name like 'p1 kmid scr'."""
    return 'p%d %s%s' % (preset, klabel, ' scr' if scr else '')


def table(runs):
    """Text lines: one line per (preset, klabel, scr) arm, values = mean over
    that arm's seeds, then one line per run (name, max_err, overflow, rows,
    secs, first 8 fingerprint characters)."""
    arms = dict()
    for r in runs:
        arms.setdefault((r['preset'], r['klabel'], r['scr']), []).append(r)
    keys = sorted(arms, key=lambda a: (a[0],
                                       a[1] if a[1] in KL_ORDER else len(KL_ORDER),
                                       a[2]))
    lines = ['arm seeds k EA EB FA FB m3 m3_null dispA dispB speedA speedB '
             'pop brth/cday crowd push_med']
    for key in keys:
        rs = arms[key]
        vals = dict()
        for c in ('EA', 'EB', 'FA', 'FB', 'm3', 'm3_null', 'dispA', 'dispB',
                  'speedA', 'speedB'):
            vals[c] = float(np.mean([r[c + '_mean'] for r in rs]))
        pop = float(np.mean([r['pop_mean'] for r in rs]))
        rate = float(np.mean([r['births_total'] / (r['pop_mean'] * r['days'])
                              for r in rs]))
        crowd = float(np.mean([float(r['crowd_max']) for r in rs]))
        push = float(np.mean([r['push_med'] for r in rs]))
        lines.append('%-10s %3d %4d %7.3f %7.3f %7.3f %7.3f %7.3f %7.3f'
                     ' %7.3f %7.3f %7.3f %7.3f %5d %7.4f %5d %7.1f'
                     % (_arm_name(*key), len(rs), int(rs[0]['k']),
                        vals['EA'], vals['EB'], vals['FA'], vals['FB'],
                        vals['m3'], vals['m3_null'], vals['dispA'],
                        vals['dispB'], vals['speedA'], vals['speedB'],
                        int(round(pop)), rate, int(round(crowd)), push))
    for r in runs:
        lines.append('run %-14s max_err=%d overflow=%s rows=%d secs=%.2f '
                     'fp=%.8s' % (r['name'], int(r['max_err']), r['overflow'],
                                  int(r['rows']), float(r['secs']),
                                  str(r['fingerprint'])[:8]))
    return lines


def report(dir, seeds=(2, 3, 4)):
    """Full report text as (lines, exit code) and write gate1_report.txt.

    lines are the table lines, then every line of gm.decide's res['lines'],
    then the last line 'GATE 1: <GATE>'. If decide raises KeyError the last
    line is 'GATE 1: INCOMPLETE <the missing run>' and the code is 2.
    """
    runs, P = load_all(dir)
    lines = table(runs)
    try:
        res = gm.decide(runs, P, seeds=seeds)
        lines.extend(res['lines'])
        lines.append('GATE 1: ' + res['GATE'])
        code = 0
    except KeyError as e:
        key = e.args[0]
        name = 'p%d_%s_s%d%s' % (key[0], key[1], key[3],
                                 '_scr' if key[2] else '')
        lines.append('GATE 1: INCOMPLETE ' + name)
        code = 2
    with open(os.path.join(dir, 'gate1_report.txt'), 'w') as fh:
        fh.write('\n'.join(lines) + '\n')
    return lines, code


def main(argv):
    ap = argparse.ArgumentParser(description='Chemistry Gate 1 report (CPU)')
    ap.add_argument('--selftest', action='store_true',
                    help='run the built-in self test')
    ap.add_argument('--dir', default=os.path.normpath(
        os.path.join(HERE, os.pardir, 'runs', 'gate1')),
        help='Gate 1 run folder (default ../runs/gate1)')
    ap.add_argument('--seeds', default='2,3,4',
                    help='comma-separated seeds for the verdict (default 2,3,4)')
    args = ap.parse_args(argv)
    if args.selftest:
        return _selftest()
    seeds = tuple(int(x) for x in args.seeds.split(','))
    lines, code = report(args.dir, seeds=seeds)
    for line in lines:
        print(line)
    return code


def _cell(x):
    """One snap.csv cell: int, 'nan', or 6 decimals."""
    if isinstance(x, int):
        return str(x)
    x = float(x)
    if np.isnan(x):
        return 'nan'
    return '%.6f' % x


def _build(dir):
    """Write calib.json (P 100.0) plus 19 fake runs in the exact on-disk
    format, and a 'badrun' folder with only summary.json (skipped with WARN).
    For seed s: w = rng(s).normal(0, 0.005, 12), the same 12 numbers for every
    arm of that seed. EB base 0.80 only for (1, kmid, 0); push_med 100 only
    for (1, kmid, 0); all preset-3 fingerprints equal."""
    os.makedirs(dir, exist_ok=True)
    with open(os.path.join(dir, 'calib.json'), 'w') as fh:
        json.dump({'P': 100.0}, fh)
    kvals = {'k0': 0, 'klow': 1024, 'kmid': 4096, 'khigh': 8192}
    arms = [(1, 'k0', 0, s) for s in (1, 2, 3)]
    arms += [(1, 'kmid', 0, s) for s in (1, 2, 3)]
    arms += [(1, 'kmid', 1, s) for s in (1, 2, 3)]
    arms += [(2, 'kmid', 0, s) for s in (1, 2, 3)]
    arms += [(2, 'kmid', 1, s) for s in (1, 2, 3)]
    arms += [(3, 'k0', 0, 1), (3, 'klow', 0, 1), (3, 'kmid', 0, 1),
             (3, 'khigh', 0, 1)]
    for preset, klabel, scr, seed in arms:
        w = np.random.default_rng(seed).normal(0.0, 0.005, 12)
        mid0 = (preset, klabel, scr) == (1, 'kmid', 0)
        base = 0.80 if mid0 else 1.00
        push = 100.0 if mid0 else 0.0
        name = 'p%d_%s_s%d%s' % (preset, klabel, seed, '_scr' if scr else '')
        folder = os.path.join(dir, name)
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, 'snap.csv'), 'w') as fh:
            fh.write(','.join(COLS) + '\n')
            for i in range(12):
                row = {'t': i * 10, 'n_alive': 1000, 'nA': 500, 'nB': 500,
                       'births': 80, 'push_med': push, 'pushA_med': push,
                       'pushB_med': push, 'EA': 1.0, 'EB': base + w[i],
                       'FA': 1.0, 'FB': 1.0,
                       'm3': 0.0 if preset == 1 else float('nan'),
                       'm3_null': float('nan'), 'dispA': 0.5, 'dispB': 0.5,
                       'reuse': 0, 'speedA': 1.0, 'speedB': 1.0,
                       'energyA': 100.0, 'energyB': 100.0, 'forestA': 0.5,
                       'forestB': 0.5, 'crowd_max': 10, 'crowd_p99': 9.0}
                fh.write(','.join(_cell(row[c]) for c in COLS) + '\n')
        fp = 'FP1234' if preset == 3 else 'FP%d' % seed
        summary = dict(preset=preset, klabel=klabel, k=kvals[klabel], scr=scr,
                       seed=seed, spinup=2.0, scale=64, floor=1024, days=2.0,
                       steps=8600, rows=12, secs=1.5, max_err=0,
                       overflow=False, births_total=4800, fingerprint=fp)
        with open(os.path.join(folder, 'summary.json'), 'w') as fh:
            json.dump(summary, fh, indent=1)
    os.makedirs(os.path.join(dir, 'badrun'), exist_ok=True)
    with open(os.path.join(dir, 'badrun', 'summary.json'), 'w') as fh:
        fh.write('{}')


def _selftest():
    ok = True

    def check(name, cond):
        nonlocal ok
        ok = ok and bool(cond)
        print('%s: %s' % (name, 'PASS' if cond else 'FAIL'))

    import kin_tmp; kin_tmp.use()
    d = tempfile.mkdtemp(prefix='g1_report_')
    _build(d)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        runs, P = load_all(d)
    warns = [ln for ln in buf.getvalue().splitlines()
             if ln.startswith('WARN')]
    check('R1 load_all', len(runs) == 19 and P == 100.0 and len(warns) == 1
          and 'badrun' in warns[0])
    r = load_run(os.path.join(d, 'p1_kmid_s1'))
    check('R2 EB stats', abs(r['EB_mean'] - 0.80) <= 0.01
          and 0.0 < r['EB_sd'] < 0.01)
    lines, code = report(d, seeds=(1, 2, 3))
    check('R3 PASS', lines[-1] == 'GATE 1: PASS' and code == 0
          and os.path.isfile(os.path.join(d, 'gate1_report.txt')))
    path = os.path.join(d, 'p3_klow_s1', 'summary.json')
    with open(path) as fh:
        sm = json.load(fh)
    sm['fingerprint'] = 'FF00'
    with open(path, 'w') as fh:
        json.dump(sm, fh, indent=1)
    lines, code = report(d, seeds=(1, 2, 3))
    check('R4 CODE-FAIL', lines[-1] == 'GATE 1: CODE-FAIL' and code == 0)
    d2 = tempfile.mkdtemp(prefix='g1_report_')
    _build(d2)
    shutil.rmtree(os.path.join(d2, 'p1_k0_s2'))
    lines, code = report(d2, seeds=(1, 2, 3))
    check('R5 INCOMPLETE', lines[-1].startswith('GATE 1: INCOMPLETE')
          and code == 2)
    shutil.rmtree(d, ignore_errors=True)
    shutil.rmtree(d2, ignore_errors=True)
    if ok:
        print('G1 REPORT SELFTEST OK')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
