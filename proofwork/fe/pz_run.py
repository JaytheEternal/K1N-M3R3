# pz_run.py -- Poison study runner and report (spec PZ v1 Part 2, job PZ-RUN).
# Titration, then the 2 x 2. Imports: stdlib + numpy + gate1_run / gate1_measures / savegame.
import argparse
import dataclasses
import hashlib
import json
import math
import os
import sys
import time

import numpy as np

import gate1_run as gr
import gate1_measures as gm
import savegame

DAY = 4300   # one sim day = 4300 steps
COLS = ['t', 'n_alive', 'nA', 'nB', 'births_a', 'births_b', 'poison',
        'foodA', 'foodB', 'otherA', 'otherB']


def params(f16, k, seed, spinup=30.0, **kw):
    """Spec A1: the Gate 1 preset-1 world with this poison share."""
    p = gr.world_params(1, k, 0, seed, spinup, 415, 75368, **kw)
    return dataclasses.replace(p, poison_f16=f16)


def fmt6(x):
    """One CSV cell: ints as ints, floats with 6 decimals, nan for nan."""
    if isinstance(x, (int, np.integer)):
        return str(int(x))
    x = float(x)
    if math.isnan(x):
        return 'nan'
    return '%.6f' % x


def row_line(row):
    return ','.join(fmt6(row[c]) for c in COLS) + '\n'


def family_mean(P, chan, idx, sel):
    """Mean of part row `chan` over the slots of one family (0.0 when empty)."""
    sub = idx[sel]
    if sub.size == 0:
        return 0.0
    return float(np.mean(np.asarray(P)[chan, sub]))


def front_counts(sq, lin, nbr, S):
    """Spec PZ STEP 3: per-square family counts + mixed share + border/occ.

    sq: int array (n,) square of each living creature; lin: +1 A / -1 B / 0;
    nbr: int array (S, 4) the 4 neighbour squares of each square; S = squares.
    -> (nA, nB, mixed, border, occ).
    """
    sq = np.asarray(sq, np.int64)
    nbr = np.asarray(nbr, np.int64)
    nA = np.bincount(sq[lin == 1], minlength=S)
    nB = np.bincount(sq[lin == -1], minlength=S)
    tot = nA + nB
    sum_tot = int(tot.sum())
    if sum_tot == 0:
        mixed = 0.0
    else:
        occ = tot > 0
        mixed = float(tot[occ & (10 * np.minimum(nA, nB) >= tot)].sum()) / sum_tot
    hasA = (nA + nA[nbr].sum(axis=1)) > 0
    hasB = (nB + nB[nbr].sum(axis=1)) > 0
    border = int(((tot > 0) & hasA & hasB).sum())
    occ_n = int((tot > 0).sum())
    return nA, nB, float(mixed), border, occ_n


def write_summary(folder, summary):
    with open(os.path.join(folder, 'summary.json'), 'w') as fh:
        json.dump(summary, fh, indent=1)


def arm(f16, k, seed, days, out, every=179, spinup=30.0, space=False, **kw):
    """Spec A2: one arm; snap.csv rows every `every` steps + summary.json.
    space=True also writes space.csv beside snap.csv (read-only on the world)."""
    folder = os.path.join(out, 'f%d_k%d_s%d' % (f16, k, seed))
    os.makedirs(folder, exist_ok=True)
    t0 = time.perf_counter()
    p = params(f16, k, seed, spinup, **kw)
    world = savegame.make('gpu', p)
    steps = int(round(days * DAY))
    N = p.N
    fh = open(os.path.join(folder, 'snap.csv'), 'w')
    fh.write(','.join(COLS) + '\n')
    sfh = None
    if space:
        sfh = open(os.path.join(folder, 'space.csv'), 'w')
        sfh.write('t,mixed,border,occ\n')
    rows = 0
    max_err = 0
    ba_since = 0
    bb_since = 0
    po_since = 0
    births_total = 0
    poison_total = 0
    done = False
    try:
        while world.t < steps:
            L = world.step()
            ba = int(L['births_a'])
            bb = int(L['births_b'])
            po = int(L['poison_out'])
            ba_since += ba
            bb_since += bb
            po_since += po
            births_total += ba + bb
            poison_total += po
            max_err = max(max_err, abs(int(L['error'])))
            if L['overflow']:
                summary = dict(f16=f16, k=k, seed=seed, days=days, steps=steps,
                               every=every, rows=rows,
                               secs=time.perf_counter() - t0, max_err=max_err,
                               overflow=True, births_total=births_total,
                               poison_total=poison_total, fingerprint='')
                write_summary(folder, summary)
                print('OVERFLOW f%d k%d s%d' % (f16, k, seed), flush=True)
                raise RuntimeError('overflow at t %d' % world.t)
            if world.t % every == 0:
                P = world.get_parts()
                idx, _sq = gm.alive_squares(P, N)
                lin = gm.lineage(world.genes(), idx)
                sel_a = lin == 1
                sel_b = lin == -1
                row = dict(t=int(world.t), n_alive=int(idx.size),
                           nA=int(np.count_nonzero(sel_a)),
                           nB=int(np.count_nonzero(sel_b)),
                           births_a=ba_since, births_b=bb_since,
                           poison=po_since)
                ba_since = 0
                bb_since = 0
                po_since = 0
                row['foodA'] = family_mean(P, 15, idx, sel_a)
                row['foodB'] = family_mean(P, 15, idx, sel_b)
                row['otherA'] = family_mean(P, 18, idx, sel_a)
                row['otherB'] = family_mean(P, 17, idx, sel_b)
                fh.write(row_line(row))
                rows += 1
                if space:
                    nA_s, nB_s, mixed_s, border_s, occ_s = front_counts(
                        _sq, lin, world.geom['nbr'], 6 * N * N)
                    sfh.write('%d,%.6f,%d,%d\n' % (int(world.t), mixed_s,
                                                   border_s, occ_s))
        done = True
    finally:
        if not done:
            fh.close()
            if space:
                sfh.close()
    secs = time.perf_counter() - t0
    fp = hashlib.md5()
    fp.update(world.get_parts().tobytes())
    fp.update(world.get_field().tobytes())
    fp.update(world.genome().tobytes())
    summary = dict(f16=f16, k=k, seed=seed, days=days, steps=steps, every=every,
                   rows=rows, secs=secs, max_err=max_err, overflow=False,
                   births_total=births_total, poison_total=poison_total,
                   fingerprint=fp.hexdigest())
    write_summary(folder, summary)
    return summary


def load(folder):
    """Spec A3: snap.csv -> list of row dicts (ints and floats as their types)."""
    path = os.path.join(folder, 'snap.csv')
    with open(path) as fh:
        lines = fh.read().strip().split('\n')
    rows = []
    for line in lines[1:]:
        v = line.split(',')
        rows.append(dict(t=int(v[0]), n_alive=int(v[1]), nA=int(v[2]), nB=int(v[3]),
                         births_a=int(v[4]), births_b=int(v[5]), poison=int(v[6]),
                         foodA=float(v[7]), foodB=float(v[8]), otherA=float(v[9]),
                         otherB=float(v[10])))
    return rows


def load_space(folder):
    """space.csv -> list of dicts (t int, mixed float, border int, occ int)."""
    path = os.path.join(folder, 'space.csv')
    with open(path) as fh:
        lines = fh.read().strip().split('\n')
    rows = []
    for line in lines[1:]:
        v = line.split(',')
        rows.append(dict(t=int(v[0]), mixed=float(v[1]), border=int(v[2]),
                         occ=int(v[3])))
    return rows


def gaps(rows, every):
    """Spec B1: (gaps, mean_rates), one entry per row r >= 1 with nA != nB at r-1."""
    G = []
    MR = []
    for r in range(1, len(rows)):
        prev = rows[r - 1]
        cur = rows[r]
        na0 = prev['nA']
        nb0 = prev['nB']
        if na0 == nb0:
            continue   # only rows whose previous row has nA != nB count
        if na0 == 0 or nb0 == 0:
            continue   # avoid division by zero
        rate_a = cur['births_a'] / (na0 * every)
        rate_b = cur['births_b'] / (nb0 * every)
        if na0 >= nb0:
            G.append(rate_a - rate_b)
        else:
            G.append(rate_b - rate_a)
        MR.append((cur['births_a'] + cur['births_b']) /
                  (prev['n_alive'] * every))
    return G, MR


def gaps_t(rows, every):
    """Like gaps() but each entry is (t, gap) of the row it is computed for."""
    out = []
    for r in range(1, len(rows)):
        prev = rows[r - 1]
        cur = rows[r]
        na0 = prev['nA']
        nb0 = prev['nB']
        if na0 == nb0:
            continue
        if na0 == 0 or nb0 == 0:
            continue
        rate_a = cur['births_a'] / (na0 * every)
        rate_b = cur['births_b'] / (nb0 * every)
        if na0 >= nb0:
            out.append((cur['t'], rate_a - rate_b))
        else:
            out.append((cur['t'], rate_b - rate_a))
    return out


def decide(stats, S0):
    """Spec B2 helper: T1..T4 on stats = {f: dict(G, R, minN, alive)} -> (f_mid, per_f)."""
    g0 = stats[0]
    per_f = {}
    for f in sorted(stats):
        st = stats[f]
        t1 = st['G'] - g0['G'] > 2.0 * S0
        t2 = st['G'] / st['R'] > 0.0092
        t3 = st['minN'] > 0
        t4 = st['alive'] >= 0.70 * g0['alive']
        per_f[f] = dict(G=st['G'], R=st['R'], minN=st['minN'], alive=st['alive'],
                        T1=t1, T2=t2, T3=t3, T4=t4,
                        passes=(t1 and t2 and t3 and t4))
    f_mid = None
    for f in sorted(per_f):
        if f > 0 and per_f[f]['passes']:
            f_mid = f
            break
    return f_mid, per_f


def pick(table, every):
    """Spec B2: stats per f + the first passing positive f."""
    stats = {}
    gaps0 = []
    for f in sorted(table):
        rows = table[f]
        g, mr = gaps(rows, every)
        if f == 0:
            gaps0 = g
        stats[f] = dict(
            G=float(np.mean(g)) if g else float('nan'),
            R=float(np.mean(mr)) if mr else float('nan'),
            minN=min((min(r['nA'], r['nB']) for r in rows), default=0),
            alive=float(np.mean([r['n_alive'] for r in rows])) if rows
            else float('nan'))
    s0 = float(np.std(gaps0, ddof=1)) if len(gaps0) > 1 else 0.0
    f_mid, per_f = decide(stats, s0)
    return dict(f_mid=f_mid, per_f=per_f, S0=s0)


def fixation_day(rows, day=DAY):
    """Spec B3: t/day of the first row with min(nA, nB)/(nA+nB) < 0.01, else None."""
    for r in rows:
        n = r['nA'] + r['nB']
        if n == 0:
            continue
        if min(r['nA'], r['nB']) / n < 0.01:
            return r['t'] / day
    return None


def _mean(vals):
    return float(np.mean(vals)) if vals else float('nan')


def _b_at(rows, d):
    """B share of the LAST row with t <= d*DAY, nan when it has nA + nB == 0."""
    cut = d * DAY
    last = None
    for r in rows:
        if r['t'] <= cut:
            last = r
    if last is None:
        return float('nan')
    n = last['nA'] + last['nB']
    if n == 0:
        return float('nan')
    return last['nB'] / n


def front_verdict(rows, srows, every):
    """Spec PZ STEP 3: day-8 stalled-front verdict from snap + space rows."""
    lo_e, hi_e = 1.5 * DAY, 2.5 * DAY
    lo_l, hi_l = 7.0 * DAY, 8.0 * DAY
    late = [r for r in rows if lo_l < r['t'] <= hi_l]
    searly = [r for r in srows if lo_e < r['t'] <= hi_e]
    b4 = _b_at(rows, 4)
    b8 = _b_at(rows, 8)
    fday = fixation_day(rows)
    if fday is not None:
        verdict = 'FIXED'
    elif not (math.isnan(b4) or math.isnan(b8)) and abs(b8 - b4) < 0.05:
        verdict = 'STALLED'
    else:
        verdict = 'DRIFTING'
    mixed_early = _mean([r['mixed'] for r in searly])
    slate = [r for r in srows if lo_l < r['t'] <= hi_l]
    mixed_late = _mean([r['mixed'] for r in slate])
    bfrac_early = _mean([r['border'] / r['occ'] for r in searly
                         if r['occ'] > 0])
    bfrac_late = _mean([r['border'] / r['occ'] for r in slate
                        if r['occ'] > 0])
    minority = 'A' if rows[-1]['nA'] <= rows[-1]['nB'] else 'B'
    if minority == 'A':
        okey, fkey = 'otherA', 'foodA'
    else:
        okey, fkey = 'otherB', 'foodB'
    for_early = _mean([r[okey] / r[fkey] for r in rows
                       if lo_e < r['t'] <= hi_e and r[fkey] != 0])
    for_late = _mean([r[okey] / r[fkey] for r in late
                      if r[fkey] != 0])
    gaps = gaps_t(rows, every)
    gap_early = _mean([g for (t, g) in gaps if lo_e < t <= hi_e])
    gap_late = _mean([g for (t, g) in gaps if lo_l < t <= hi_l])
    vals = [mixed_early, mixed_late, bfrac_early, bfrac_late,
            for_early, for_late, gap_early, gap_late]
    stall_holds = False
    if not any(math.isnan(v) for v in vals):
        stall_holds = (verdict == 'STALLED' and mixed_late <= mixed_early
                       and bfrac_late <= bfrac_early and for_late <= for_early
                       and abs(gap_late) <= abs(gap_early))
    return dict(fixation_day=fday, b4=b4, b8=b8, verdict=verdict,
                mixed_early=mixed_early, mixed_late=mixed_late,
                bfrac_early=bfrac_early, bfrac_late=bfrac_late,
                minority=minority, for_early=for_early, for_late=for_late,
                gap_early=gap_early, gap_late=gap_late,
                stall_holds=stall_holds)


def front_predictions(vmap):
    """Spec PZ STEP 3: STALL / CS1-8 counts from the verdict map.

    vmap: {(f16, k, seed): verdict dict from front_verdict}.
    """
    stall_count = sum(1 for (f16, _k, _s), v in vmap.items()
                      if f16 == 65536 and v['stall_holds'])
    cs1_count = sum(1 for (f16, _k, _s), v in vmap.items()
                    if f16 == 4096 and v['fixation_day'] is not None)
    return dict(STALL_count=stall_count,
                PRED_STALL_holds=stall_count >= 2,
                CS1_8_count=cs1_count,
                PRED_CS1_8_holds=cs1_count >= 2)


def eff_families(rows, days, day=DAY):
    """Mean of 1/(sA^2 + sB^2) over rows with t > (days - 1) * day."""
    cut = (days - 1) * day
    vals = []
    for r in rows:
        if r['t'] <= cut:
            continue
        n = r['nA'] + r['nB']
        if n == 0:
            continue
        sa = r['nA'] / n
        sb = r['nB'] / n
        vals.append(1.0 / (sa * sa + sb * sb))
    return float(np.mean(vals)) if vals else float('nan')


def swing(rows, day=DAY):
    """max - min of the B share over rows with t >= day."""
    bs = [r['nB'] / (r['nA'] + r['nB']) for r in rows
          if r['t'] >= day and (r['nA'] + r['nB']) > 0]
    if not bs:
        return None
    return max(bs) - min(bs)


def switches(rows):
    """Spec B3: number of rows whose majority differs from the previous row's."""
    n = 0
    prev = None
    for r in rows:
        if r['nA'] > r['nB']:
            m = 1
        elif r['nB'] > r['nA']:
            m = -1
        else:
            m = prev   # tie keeps the previous majority
        if prev is not None and m is not None and m != prev:
            n += 1
        if m is not None:
            prev = m
    return n


def predictions(grid, f_mid, seeds=(2, 3, 4)):
    """Spec B4: CS1 / CS2 / CONTROL on the grid {(f16, k, seed): rows}."""
    cs1 = 0
    cs2 = {}
    control = True
    for s in seeds:
        f0 = fixation_day(grid[(f_mid, 0, s)])
        if f0 is not None:
            cs1 += 1
        fk = fixation_day(grid[(f_mid, 1024, s)])
        if fk is None:
            cs2[s] = True
        else:
            cs2[s] = (f0 is not None) and (fk > f0)
        if fixation_day(grid[(0, 0, s)]) is not None:
            control = False
        if fixation_day(grid[(0, 1024, s)]) is not None:
            control = False
    return dict(CS1=cs1, CS1_holds=cs1 >= 2, CS2_per_seed=cs2,
                CS2_holds=all(cs2.values()), CONTROL_ok=control)


def mean_ratio(rows, num, den):
    vals = [r[num] / r[den] for r in rows if r[den] != 0]
    return float(np.mean(vals)) if vals else float('nan')


def bshare_extremes(rows):
    """(row of the first highest B share, row of the first lowest), or (None, None)."""
    idxs = [i for i, r in enumerate(rows) if (r['nA'] + r['nB']) > 0]
    if not idxs:
        return None, None
    vals = [rows[i]['nB'] / (rows[i]['nA'] + rows[i]['nB']) for i in idxs]
    hi = idxs[int(np.argmax(vals))]
    lo = idxs[int(np.argmin(vals))]
    return rows[hi], rows[lo]


def run_arms(out, arms, days, space=False):
    grid = {}
    for (f16, k, seed) in arms:
        summary = arm(f16, k, seed, days, out, space=space)
        grid[(f16, k, seed)] = load(os.path.join(out, 'f%d_k%d_s%d' % (f16, k, seed)))
        print('ARM DONE f%d k%d s%d rows %d' % (f16, k, seed, summary['rows']),
              flush=True)
    return grid


def bshare(n_a, n_b):
    """nB / (nA + nB) for one family count, nan when both are zero."""
    n = n_a + n_b
    if n == 0:
        return float('nan')
    return n_b / n


def titrate(run):
    """Spec C --titrate: 5 arms, pick, pick.json + bshare.csv, F_MID / NO PICK."""
    out = os.path.join(run, 'titration')
    os.makedirs(out, exist_ok=True)
    fs = (0, 1024, 4096, 16384, 65536)
    grid = run_arms(out, [(f16, 0, 1) for f16 in fs], 2.0)
    table = {}
    for f16 in fs:
        table[f16] = grid[(f16, 0, 1)]
    res = pick(table, 179)
    with open(os.path.join(out, 'pick.json'), 'w') as fh:
        json.dump(res, fh, indent=1)
    for f in sorted(res['per_f']):
        st = res['per_f'][f]
        print('f%d G=%.6f R=%.6f minN=%d alive=%.3f T1=%d T2=%d T3=%d T4=%d'
              % (f, st['G'], st['R'], st['minN'], st['alive'], st['T1'],
                 st['T2'], st['T3'], st['T4']), flush=True)
    pos = {}
    for f in fs:
        pos[f] = {}
        for rr in table[f]:
            pos[f][rr['t']] = rr
    with open(os.path.join(out, 'bshare.csv'), 'w') as fh:
        base = table[fs[0]]
        head = ['t']
        for f in fs:
            head.append('f%d' % f)
        fh.write(','.join(head) + '\n')
        for r in base:
            cells = [str(r['t'])]
            for f in fs:
                rr = pos[f].get(r['t'])
                if rr is None:
                    cells.append('nan')
                else:
                    cells.append(fmt6(bshare(rr['nA'], rr['nB'])))
            fh.write(','.join(cells) + '\n')
    if res['f_mid'] is None:
        print('NO PICK', flush=True)
    else:
        print('F_MID %d' % res['f_mid'], flush=True)


def fmt_val(x):
    if x is None:
        return 'None'
    if isinstance(x, float) and math.isnan(x):
        return 'nan'
    return '%.6f' % x


def grid_run(run, fmid):
    """Spec C --grid: the 2 x 2 x 3-seed grid, per-arm stats + report.json."""
    out = os.path.join(run, 'grid')
    os.makedirs(out, exist_ok=True)
    arms = []
    for f16 in (0, fmid):
        for k in (0, 1024):
            for s in (2, 3, 4):
                arms.append((f16, k, s))
    grid = run_arms(out, arms, 4.0)
    report = {}
    for key in arms:
        f16, k, s = key
        rows = grid[key]
        rec = dict(f16=f16, k=k, seed=s)
        rec['fixation_day'] = fixation_day(rows)
        rec['eff_families'] = eff_families(rows, 4.0)
        rec['swing'] = swing(rows)
        rec['switches'] = switches(rows)
        rec['mean_otherA_over_foodA'] = mean_ratio(rows, 'otherA', 'foodA')
        rec['mean_otherB_over_foodB'] = mean_ratio(rows, 'otherB', 'foodB')
        hi, lo = bshare_extremes(rows)
        if hi is not None:
            rec['hi_oA_fA'] = hi['otherA'] / hi['foodA'] if hi['foodA'] else float('nan')
            rec['hi_oB_fB'] = hi['otherB'] / hi['foodB'] if hi['foodB'] else float('nan')
            rec['lo_oA_fA'] = lo['otherA'] / lo['foodA'] if lo['foodA'] else float('nan')
            rec['lo_oB_fB'] = lo['otherB'] / lo['foodB'] if lo['foodB'] else float('nan')
        report['f%d_k%d_s%d' % key] = rec
        print('f%d k%d s%d fixation=%s eff=%s swing=%s switches=%d oA/fA=%s oB/fB=%s '
              'hi(oA/fA=%s oB/fB=%s) lo(oA/fA=%s oB/fB=%s)'
              % (f16, k, s, fmt_val(rec['fixation_day']),
                 fmt_val(rec['eff_families']), fmt_val(rec['swing']),
                 rec['switches'], fmt_val(rec['mean_otherA_over_foodA']),
                 fmt_val(rec['mean_otherB_over_foodB']),
                 fmt_val(rec.get('hi_oA_fA')), fmt_val(rec.get('hi_oB_fB')),
                 fmt_val(rec.get('lo_oA_fA')), fmt_val(rec.get('lo_oB_fB'))),
              flush=True)
    preds = predictions(grid, fmid)
    report['predictions'] = preds
    with open(os.path.join(out, 'report.json'), 'w') as fh:
        json.dump(report, fh, indent=1)
    print('GRID DONE', flush=True)


def front_run(run):
    """Spec PZ STEP 3 --front: 3 FULL + 3 MID arms, space logging, verdicts."""
    out = os.path.join(run, 'front')
    os.makedirs(out, exist_ok=True)
    arms = [(65536, 0, s) for s in (2, 3, 4)]
    arms += [(4096, 0, s) for s in (2, 3, 4)]
    grid = run_arms(out, arms, 8.0, space=True)
    report = {}
    vmap = {}
    for key in arms:
        f16, k, s = key
        rows = grid[key]
        folder = os.path.join(out, 'f%d_k%d_s%d' % key)
        v = front_verdict(rows, load_space(folder), 179)
        report['f%d_k%d_s%d' % key] = v
        vmap[key] = v
        print('f%d k%d s%d verdict %s fix %s b4 %s b8 %s mixed %s->%s border %s->%s '
              'foreign(%s) %s->%s gap %s->%s stall %s'
              % (f16, k, s, v['verdict'], fmt_val(v['fixation_day']),
                 fmt_val(v['b4']), fmt_val(v['b8']),
                 fmt_val(v['mixed_early']), fmt_val(v['mixed_late']),
                 fmt_val(v['bfrac_early']), fmt_val(v['bfrac_late']),
                 v['minority'], fmt_val(v['for_early']), fmt_val(v['for_late']),
                 fmt_val(v['gap_early']), fmt_val(v['gap_late']),
                 'True' if v['stall_holds'] else 'False'), flush=True)
    report['predictions'] = front_predictions(vmap)
    with open(os.path.join(out, 'report.json'), 'w') as fh:
        json.dump(report, fh, indent=1)
    print('FRONT DONE', flush=True)


def selftest():
    """Spec: selftest; prints PASS/FAIL per check; last line PZ RUN SELFTEST OK."""
    ok = True

    def check(name, cond):
        nonlocal ok
        ok = ok and bool(cond)
        print('%s: %s' % (name, 'PASS' if cond else 'FAIL'), flush=True)

    def close(a, b, tol=1e-9):
        return abs(a - b) <= tol

    # S1: gaps on the B1 worked example
    rows = [dict(t=1, n_alive=150, nA=100, nB=50, births_a=0, births_b=0),
            dict(t=2, n_alive=150, nA=110, nB=40, births_a=4, births_b=1),
            dict(t=3, n_alive=150, nA=75, nB=75, births_a=11, births_b=8),
            dict(t=4, n_alive=150, nA=80, nB=70, births_a=5, births_b=5)]
    g, mr = gaps(rows, 1)
    check('S1 gaps', len(g) == 2 and close(g[0], 0.02) and close(g[1], -0.1)
          and len(mr) == 2 and close(mr[0], 5.0 / 150.0) and close(mr[1], 19.0 / 150.0))

    # F1: front_counts on the STEP 3 worked example (ring of 5 squares)
    nbrF = np.array([[1, 4, 1, 4], [0, 2, 0, 2], [1, 3, 1, 3],
                     [2, 4, 2, 4], [3, 0, 3, 0]], np.int64)
    sqF = np.array([0, 1, 2, 2, 2, 4, 4], np.int64)
    linF = np.array([1, 1, -1, -1, 1, 1, 1])
    nAf, nBf, mixedf, borderf, occf = front_counts(sqF, linF, nbrF, 5)
    check('F1 front_counts',
          list(nAf) == [1, 1, 1, 0, 2] and list(nBf) == [0, 0, 2, 0, 0]
          and abs(mixedf - 3.0 / 7.0) < 1e-12 and borderf == 2 and occf == 4)

    # F1b: one square holding 9 A + 1 B -- exactly on the 10 % mixed line
    nAf1b, nBf1b, mixedf1b, borderf1b, occf1b = front_counts(
        [0] * 10, np.array([1] * 9 + [-1]), [[0, 0, 0, 0]], 1)
    check('F1b front_counts',
          list(nAf1b) == [9] and list(nBf1b) == [1] and mixedf1b == 1.0
          and borderf1b == 1 and occf1b == 1)

    # F2: gaps_t on S1's rows: the same gaps gaps() gives, each with its t
    gt = gaps_t(rows, 1)
    check('F2 gaps_t', len(gt) == 2 and gt[0][0] == 2 and close(gt[0][1], 0.02)
          and gt[1][0] == 3 and close(gt[1][1], -0.1))

    # F3: front_verdict on the STEP 3 worked example (8 days, every = DAY)
    sharesF = [0.48, 0.45, 0.35, 0.30, 0.31, 0.30, 0.29, 0.28]
    birthsF = [(100, 100), (120, 80), (110, 90), (105, 95),
               (102, 98), (101, 99), (100, 100), (100, 100)]
    otherBf = [40.0, 30.0, 20.0, 15.0, 10.0, 8.0, 6.0, 5.0]
    mixedFs = [0.9, 0.5, 0.4, 0.35, 0.3, 0.3, 0.3, 0.25]
    borderFs = [50, 30, 25, 20, 18, 15, 12, 10]
    rowsF = []
    srowsF = []
    for dd in range(1, 9):
        nb = int(round(sharesF[dd - 1] * 1000))
        rowsF.append(dict(t=dd * DAY, n_alive=1000, nA=1000 - nb, nB=nb,
                          births_a=birthsF[dd - 1][0],
                          births_b=birthsF[dd - 1][1], poison=0,
                          foodA=100.0, foodB=100.0, otherA=10.0,
                          otherB=otherBf[dd - 1]))
        srowsF.append(dict(t=dd * DAY, mixed=mixedFs[dd - 1],
                           border=borderFs[dd - 1], occ=100))
    vf = front_verdict(rowsF, srowsF, DAY)
    check('F3 front_verdict',
          vf['fixation_day'] is None and vf['verdict'] == 'STALLED'
          and vf['minority'] == 'B' and vf['stall_holds'] is False
          and close(vf['b4'], 0.30) and close(vf['b8'], 0.28)
          and close(vf['mixed_early'], 0.5) and close(vf['mixed_late'], 0.25)
          and close(vf['bfrac_early'], 0.3) and close(vf['bfrac_late'], 0.1)
          and close(vf['for_early'], 0.3) and close(vf['for_late'], 0.05)
          and close(vf['gap_early'], 120.0 / (520 * DAY) - 80.0 / (480 * DAY)))
    # F3b: the second example (day-8 births (100, 41)) -> stall_holds True
    rowsF2 = [dict(r) for r in rowsF]
    rowsF2[-1]['births_b'] = 41
    vf2 = front_verdict(rowsF2, srowsF, DAY)
    check('F3b front_verdict',
          vf2['stall_holds'] is True
          and close(vf2['gap_late'], 100.0 / (710 * DAY) - 41.0 / (290 * DAY))
          and vf2['verdict'] == vf['verdict'] and vf2['b8'] == vf['b8']
          and vf2['minority'] == vf['minority'])
    # F3c: only the day-8 B share changed to 0.24 -> |b8 - b4| = 0.06 >= 0.05
    rowsF3c = [dict(r) for r in rowsF]
    rowsF3c[-1]['nA'] = 760
    rowsF3c[-1]['nB'] = 240
    vf3c = front_verdict(rowsF3c, srowsF, DAY)
    check('F3c front_verdict',
          close(vf3c['b8'], 0.24) and vf3c['verdict'] == 'DRIFTING'
          and vf3c['minority'] == 'B' and vf3c['stall_holds'] is False)

    # S1b: mean_rates must use the PREVIOUS row's n_alive (population changes)
    rows1b = [dict(t=1, n_alive=100, nA=60, nB=40, births_a=0, births_b=0),
              dict(t=2, n_alive=200, nA=70, nB=30, births_a=6, births_b=2)]
    g1b, mr1b = gaps(rows1b, 1)
    check('S1b gaps', len(g1b) == 1 and close(g1b[0], 0.05)
          and len(mr1b) == 1 and close(mr1b[0], 0.08))

    # S2: decide()
    st = {}
    st[0] = dict(G=0.0, R=1.0, minN=10, alive=100)
    st[1024] = dict(G=0.015, R=1.0, minN=10, alive=100)
    st[4096] = dict(G=0.03, R=1.0, minN=5, alive=90)
    st[16384] = dict(G=0.05, R=1.0, minN=0, alive=90)
    s0 = 0.01
    f_mid, per_f = decide(st, s0)
    good = (per_f[1024]['T1'] is False and per_f[1024]['passes'] is False
            and per_f[4096]['passes'] is True and per_f[16384]['T3'] is False
            and per_f[16384]['passes'] is False and f_mid == 4096)
    st2 = {}
    st2[0] = st[0]
    st2[1024] = st[1024]
    st2[4096] = dict(G=0.03, R=1.0, minN=5, alive=60)
    st2[16384] = st[16384]
    f_mid2, per_f2 = decide(st2, s0)
    good = good and per_f2[4096]['T4'] is False and per_f2[4096]['passes'] is False
    good = good and f_mid2 is None
    check('S2 decide', good)

    # S2b: decide() picks the SMALLEST passing f (4096 AND 16384 both pass)
    stb = {}
    stb[0] = dict(G=0.0, R=1.0, minN=10, alive=100)
    stb[1024] = dict(G=0.015, R=1.0, minN=10, alive=100)
    stb[4096] = dict(G=0.03, R=1.0, minN=5, alive=90)
    stb[16384] = dict(G=0.05, R=1.0, minN=5, alive=90)
    f_midb, per_fb = decide(stb, 0.01)
    check('S2b decide', per_fb[4096]['passes'] is True and per_fb[16384]['passes']
          is True and f_midb == 4096)

    # S3: fixation_day, eff_families, swing, switches on the B3 worked example
    rows3 = [dict(t=1, nA=50, nB=50), dict(t=2, nA=60, nB=40),
             dict(t=3, nA=99, nB=1), dict(t=4, nA=100, nB=0)]
    check('S3 fixation_day', fixation_day(rows3, day=1) == 4.0)
    check('S3 eff_families', close(eff_families(rows3, 4, day=1), 1.0))
    check('S3 swing', close(swing(rows3, day=1), 0.5))
    check('S3 switches', switches(rows3) == 0)

    # S4: predictions() on a hand-made grid
    d = DAY
    fix2 = [dict(t=d, nA=90, nB=10), dict(t=2 * d, nA=100, nB=0)]
    none = [dict(t=d, nA=90, nB=10)]
    fix1 = [dict(t=d, nA=100, nB=0)]
    grid = {}
    for s in (2, 3, 4):
        grid[(4096, 0, s)] = fix2 if s in (2, 3) else none
        grid[(4096, 1024, s)] = none if s in (2, 3) else fix1
        grid[(0, 0, s)] = none
        grid[(0, 1024, s)] = none
    preds = predictions(grid, 4096)
    check('S4 predictions', preds['CS1'] == 2 and preds['CS1_holds'] is True
          and preds['CS2_per_seed'][2] is True and preds['CS2_per_seed'][3] is True
          and preds['CS2_per_seed'][4] is False and preds['CS2_holds'] is False
          and preds['CONTROL_ok'] is True)

    # S4b: equal fixation days -> k 1024 does NOT count as later
    gridb = {}
    for s in (2, 3, 4):
        gridb[(4096, 0, s)] = fix2 if s == 2 else (fix2 if s == 3 else none)
        gridb[(4096, 1024, s)] = fix2 if s == 2 else none
        gridb[(0, 0, s)] = none
        gridb[(0, 1024, s)] = none
    predb = predictions(gridb, 4096)
    check('S4b predictions', predb['CS2_per_seed'][2] is False)

    # S5: one tiny GPU arm
    here = os.path.dirname(os.path.abspath(__file__))
    run = os.path.normpath(os.path.join(here, os.pardir, 'runs', 'pz'))
    tmp = os.path.join(run, 'selftest')
    os.makedirs(tmp, exist_ok=True)
    summary5 = arm(65536, 0, 1, 358.0 / 4300.0, tmp, every=179, spinup=1.0,
                   N=32, n0=400, capacity=30000, sun=375.0)
    with open(os.path.join(tmp, 'f65536_k0_s1', 'snap.csv')) as fh:
        lines = fh.read().strip().split('\n')
    good = len(lines) == 3 and lines[0] == ','.join(COLS)
    fields = []
    if good:
        fields = [ln.split(',') for ln in lines[1:]]
        good = [int(f[0]) for f in fields] == [179, 358]
        good = good and all(len(f) == 11 for f in fields)
    good = good and summary5['max_err'] == 0 and summary5['poison_total'] > 0
    if good:
        tot = 0
        for f in fields:
            tot += int(f[4]) + int(f[5])
        good = summary5['births_total'] == tot
    check('S5 tiny arm', good)

    # F4: the same tiny arm WITH space logging (read-only on the world)
    tmpF = os.path.join(run, 'selftest_front')
    summaryF = arm(65536, 0, 1, 358.0 / 4300.0, tmpF, every=179, spinup=1.0,
                   space=True, N=32, n0=400, capacity=30000, sun=375.0)
    with open(os.path.join(tmpF, 'f65536_k0_s1', 'space.csv')) as fh:
        linesF = fh.read().strip().split('\n')
    good = len(linesF) == 3 and linesF[0] == 't,mixed,border,occ'
    if good:
        fieldsF = [ln.split(',') for ln in linesF[1:]]
        good = [int(f[0]) for f in fieldsF] == [179, 358]
        for f in fieldsF:
            m = float(f[1])
            b = int(f[2])
            o = int(f[3])
            good = good and 0.0 <= m <= 1.0 and 0 <= b <= o and o > 0
    good = good and summaryF['fingerprint'] == summary5['fingerprint']
    check('F4 tiny arm space', good)

    # F5: front_predictions on a verdict map (STALL among f16 65536,
    #     CS1-8 among f16 4096)
    vmapF = {(65536, 0, 2): dict(stall_holds=True, fixation_day=None),
             (65536, 0, 3): dict(stall_holds=True, fixation_day=None),
             (65536, 0, 4): dict(stall_holds=False, fixation_day=None),
             (4096, 0, 2): dict(stall_holds=True, fixation_day=5.0),
             (4096, 0, 3): dict(stall_holds=True, fixation_day=None),
             (4096, 0, 4): dict(stall_holds=True, fixation_day=3.54)}
    predsF5 = front_predictions(vmapF)
    check('F5 front_predictions',
          predsF5['STALL_count'] == 2 and predsF5['PRED_STALL_holds'] is True
          and predsF5['CS1_8_count'] == 2 and predsF5['PRED_CS1_8_holds']
          is True)

    if ok:
        print('PZ RUN SELFTEST OK', flush=True)
        return 0
    return 1


def main(argv):
    ap = argparse.ArgumentParser(description='Poison study runner (spec PZ v1)')
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument('--titrate', action='store_true')
    mode.add_argument('--grid', action='store_true')
    mode.add_argument('--front', action='store_true')
    mode.add_argument('--selftest', action='store_true')
    ap.add_argument('--fmid', type=int, default=4096)
    ap.add_argument('--out', default=None)
    args = ap.parse_args(argv)
    run = args.out
    if run is None:
        here = os.path.dirname(os.path.abspath(__file__))
        run = os.path.normpath(os.path.join(here, os.pardir, 'runs', 'pz'))
    if args.titrate:
        titrate(run)
    elif args.grid:
        grid_run(run, args.fmid)
    elif args.front:
        front_run(run)
    else:
        return selftest()
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
