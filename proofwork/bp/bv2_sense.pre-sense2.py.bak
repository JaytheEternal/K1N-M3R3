# bv2_sense.py -- job BV2-SENSE: the v2 SENSE TABLE computed on the CPU from GPU world snapshots
# (spec BV2 Part 2 + W4, W5, F1, F6). Every sense row is computed here on the CPU; job BV2-EVO (4)
# reads the files written by run(): bank.npz, traces.npz, calib.npz, calib.txt, snap_HH.npz.
import argparse
import os
import tempfile

import numpy as np

import globe_cpu as gc
import globe_gpu as gg
import globe_geom

ROW_PU, ROW_PV = gc.ROW_PU, gc.ROW_PV
ROW_E, ROW_ALIVE, ROW_FACE = gc.ROW_E, gc.ROW_ALIVE, gc.ROW_FACE

NAMES = ['noise', 'food_u', 'food_v', 'const', 'cover', 'light', 'energy', 'food_here', 'crowd',
         'crowd_u', 'crowd_v', 'ch2_u', 'ch2_v']
KEYS = ('food_du', 'food_dv', 'food_here', 'cover', 'light', 'energy', 'crowd_others',
        'crowd_du', 'crowd_dv', 'crowd_here', 'ch2_du', 'ch2_dv', 'ch2_here')


def squares(parts, N):
    """Square of every column of parts: face * N * N + (pu >> 16) * N + (pv >> 16), int64."""
    return (parts[ROW_FACE].astype(np.int64) * (N * N)
            + (parts[ROW_PU].astype(np.int64) >> 16) * N
            + (parts[ROW_PV].astype(np.int64) >> 16))


def rel_sense(d, here, scale, flr):
    """SLOPE rule: sign(d*scale) * (|d*scale| // max(here+flr, 1)), clipped to -127..127, int64."""
    d = np.asarray(d, dtype=np.int64)
    h = np.asarray(here, dtype=np.int64)
    v = np.sign(d * scale) * (np.abs(d * scale) // np.maximum(h + flr, 1))
    return np.clip(v, -127, 127).astype(np.int16)


def level_value(raw, med, div):
    """LEVEL rule, CENTRED (CS 21): c = (raw - med) * 32; value = sign(c) * (|c| // div), clipped.
    div <= 0 (NO SIGNAL) gives value 0."""
    raw = np.asarray(raw, dtype=np.int64)
    if div <= 0:
        return np.zeros(raw.shape, dtype=np.int16)
    c = (raw - med) * 32
    v = np.sign(c) * (np.abs(c) // div)
    return np.clip(v, -127, 127).astype(np.int16)


def raw_rows(field, parts, cover, light, nbr, N, cols):
    """The 13 raw sense inputs, one value per column of cols: dict of int64 arrays of len(cols).
    crowd[q] counts LIVING columns of parts on square q; crowd_others = crowd[sq] - 1."""
    cols = np.asarray(cols, dtype=np.int64)
    sq_all = squares(parts, N)
    sq = sq_all[cols]
    f0 = field[0].astype(np.int64)
    f2 = field[2].astype(np.int64)
    alive = parts[ROW_ALIVE] == 1
    crowd = np.bincount(sq_all[alive].astype(np.int64), minlength=int(nbr.shape[0]))
    ch = nbr[sq]
    out = {
        'food_du': f0[ch[:, 0]] - f0[ch[:, 1]],
        'food_dv': f0[ch[:, 2]] - f0[ch[:, 3]],
        'food_here': f0[sq],
        'cover': np.asarray(cover, dtype=np.int64)[sq],
        'light': np.asarray(light, dtype=np.int64)[sq],
        'energy': parts[ROW_E].astype(np.int64)[cols],
        'crowd_others': crowd[sq] - 1,
        'crowd_du': crowd[ch[:, 0]] - crowd[ch[:, 1]],
        'crowd_dv': crowd[ch[:, 2]] - crowd[ch[:, 3]],
        'crowd_here': crowd[sq],
        'ch2_du': f2[ch[:, 0]] - f2[ch[:, 1]],
        'ch2_dv': f2[ch[:, 2]] - f2[ch[:, 3]],
        'ch2_here': f2[sq],
    }
    return {k: np.asarray(v, dtype=np.int64) for k, v in out.items()}


def calib_slope(d, here):
    """SLOPE calibration -> (CS, CF, flags). CF = max(1, 5th percentile of here); CS = median of
    32*(here+CF)/|d| over d != 0, then the saturation loop (<= 15 % of samples at 127)."""
    d = np.asarray(d, dtype=np.int64)
    here = np.asarray(here, dtype=np.int64)
    if d.size == 0:
        return 0, 1, 'NO SIGNAL'
    CF = max(1, int(np.percentile(here, 5)))
    nz = d != 0
    if not nz.any():
        return 0, CF, 'NO SIGNAL'
    ratio = 32.0 * (here[nz] + CF) / np.abs(d[nz])
    CS = max(1, min(65535, int(np.round(np.median(ratio)))))
    fl = '-'
    while (np.abs(rel_sense(d, here, CS, CF)) == 127).mean() > 0.15 and CS > 1:
        CS = max(1, CS * 7 // 8)
        fl = 'SAT-ADJUSTED'
    return CS, CF, fl


def calib_level(raw):
    """LEVEL calibration -> (MED, DIV, flags): MED = median, DIV = MAD = median |raw - MED| (>= 1),
    then the saturation loop (DIV = DIV * 8 // 7 + 1)."""
    raw = np.asarray(raw, dtype=np.int64)
    if raw.size == 0 or raw.max() == raw.min():
        return 0, 0, 'NO SIGNAL'
    MED = int(np.median(raw))
    DIV = max(1, int(np.median(np.abs(raw - MED))))
    fl = '-'
    while (np.abs(level_value(raw, MED, DIV)) == 127).mean() > 0.15:
        DIV = DIV * 8 // 7 + 1
        fl = 'SAT-ADJUSTED'
    return MED, DIV, fl


def calibrate(raw):
    """cal dict from the pooled raw_rows of every snapshot sample: food, crowd_slope, ch2 slopes
    (u and v pooled: d = concat, here repeated twice), cover/light/energy/food_here/crowd levels,
    and flags per key."""
    cal, flags = {}, {}
    for key, du, dv, here in (('food', 'food_du', 'food_dv', 'food_here'),
                              ('crowd_slope', 'crowd_du', 'crowd_dv', 'crowd_here'),
                              ('ch2', 'ch2_du', 'ch2_dv', 'ch2_here')):
        d = np.concatenate([raw[du], raw[dv]])
        h = np.concatenate([raw[here], raw[here]])
        CS, CF, fl = calib_slope(d, h)
        cal[key] = (CS, CF)
        flags[key] = fl
    for key, rk in (('cover', 'cover'), ('light', 'light'), ('energy', 'energy'),
                    ('food_here', 'food_here'), ('crowd', 'crowd_others')):
        MED, DIV, fl = calib_level(raw[rk])
        cal[key] = (MED, DIV)
        flags[key] = fl
    cal['flags'] = flags
    return cal


def sense_rows(raw, cal):
    """The 13 input rows (slots 0-12) of every column of raw, int16 (n, 13); slots 13+ are 0."""
    n = int(np.asarray(raw['cover']).shape[0])
    rows = np.zeros((13, n), dtype=np.int16)
    rows[3] = 64
    fcs, fcf = cal['food']
    rows[1] = rel_sense(raw['food_du'], raw['food_here'], fcs, fcf)
    rows[2] = rel_sense(raw['food_dv'], raw['food_here'], fcs, fcf)
    rows[4] = level_value(raw['cover'], *cal['cover'])
    rows[5] = level_value(raw['light'], *cal['light'])
    rows[6] = level_value(raw['energy'], *cal['energy'])
    rows[7] = level_value(raw['food_here'], *cal['food_here'])
    rows[8] = level_value(raw['crowd_others'], *cal['crowd'])
    ccs, ccf = cal['crowd_slope']
    rows[9] = rel_sense(raw['crowd_du'], raw['crowd_here'], ccs, ccf)
    rows[10] = rel_sense(raw['crowd_dv'], raw['crowd_here'], ccs, ccf)
    hcs, hcf = cal['ch2']
    rows[11] = rel_sense(raw['ch2_du'], raw['ch2_here'], hcs, hcf)
    rows[12] = rel_sense(raw['ch2_dv'], raw['ch2_here'], hcs, hcf)
    return rows.T


def habitat(cover, nbr, sq):
    """int8 per square: 2 forest (cover == 255 here), 1 edge (any of the 4 neighbours differs
    from here), else 0 bare."""
    sq = np.asarray(sq, dtype=np.int64)
    f = np.asarray(cover) == 255
    edge = ~(f[nbr[sq]] == f[sq][:, None]).all(axis=1)
    return np.where(edge, 1, np.where(f[sq], 2, 0)).astype(np.int8)


def run(p, out, settle, hours, hour_steps, window_hours, win_len, track, sample, seed):
    """Calibration run (spec Part 2, W4 smell 0 / brains 0, W5 traces): settle, then one day of
    snapshots + samples + tracked windows. Every step must end with error 0 and no overflow."""
    world = gg.GpuGlobe(p)
    geom = world.geom
    N = int(p.N)
    nbr = np.asarray(geom['nbr']).astype(np.int64)
    os.makedirs(out, exist_ok=True)

    def ok(res, t):
        if res['error'] != 0 or res['overflow']:
            raise RuntimeError('step %d: error %r overflow %r' % (t, res['error'], res['overflow']))

    for i in range(settle):
        ok(world.step(), i)

    bank_raws, bank_snap, bank_col, bank_hab = [], [], [], []
    win_raws, win_alive, win_hab, win_slots, win_start, win_idx = [], [], [], [], [], []
    wlist = list(window_hours)
    cur, cur_o = -1, 0
    n_snap = 0
    for s in range(hours * hour_steps):
        field = world.get_field()
        parts = world.get_parts()
        cover = world.forest.cover_soil()[0] if world.forest is not None else np.zeros(p.S, np.uint32)
        light = world.light()
        alive = parts[ROW_ALIVE] == 1

        if s % hour_steps == 0:
            h = s // hour_steps
            slots = np.nonzero(alive)[0]
            parts8 = parts[0:8][:, slots]
            np.savez_compressed(os.path.join(out, 'snap_%02d.npz' % h), field=field, parts8=parts8,
                                slots=slots, cover=cover, light=light, t=int(world.t))
            n_snap += 1
            if len(slots):
                rng = np.random.default_rng(seed * 100 + h)
                cols = np.sort(rng.choice(len(slots), min(sample, len(slots)), replace=False))
                raw = raw_rows(field, parts8, cover, light, nbr, N, cols)
                bank_raws.append(raw)
                bank_snap.append(h)
                bank_col.append(cols)
                bank_hab.append(habitat(cover, nbr, squares(parts8, N)[cols]))

        for k, wh in enumerate(wlist):
            if s == wh * hour_steps:
                sq = squares(parts, N)
                hab = habitat(cover, nbr, sq)
                rng = np.random.default_rng(seed * 1000 + k)
                tracked = []
                for hc in (0, 1, 2):
                    cand = np.nonzero(alive & (hab == hc))[0]
                    if len(cand):
                        tracked.append(np.sort(rng.choice(cand, min(track, len(cand)), replace=False)))
                tracked = np.sort(np.concatenate(tracked)) if tracked else np.zeros(0, np.int64)
                win_raws.append([])
                win_alive.append([])
                win_hab.append(hab[tracked])
                win_slots.append(tracked)
                win_start.append(int(world.t))
                win_idx.append(k)
                cur, cur_o = len(win_raws) - 1, 0

        if cur >= 0 and cur_o < win_len:
            raw = raw_rows(field, parts, cover, light, nbr, N, win_slots[cur])
            win_raws[cur].append(raw)
            if cur_o == 0:
                a = np.ones(len(win_slots[cur]), dtype=bool)
            else:
                a = win_alive[cur][-1] & alive[win_slots[cur]]
            win_alive[cur].append(a)
            cur_o += 1
            if cur_o == win_len:
                cur = -1

        ok(world.step(), s)

    cal = calibrate({k: (np.concatenate([r[k] for r in bank_raws]) if bank_raws
                         else np.zeros(0, np.int64)) for k in KEYS})
    # One row per sampled column: K = total columns, snap/col/habitat aligned per column.
    lens = [len(c) for c in bank_col]
    bank_rows = (np.concatenate([sense_rows(r, cal) for r in bank_raws], axis=0).astype(np.int16)
                 if bank_raws else np.zeros((0, 13), dtype=np.int16))
    bank_col = np.concatenate(bank_col) if bank_col else np.zeros(0, np.int64)
    bank_snap = (np.concatenate([np.full(n, h, dtype=np.int16) for h, n in zip(bank_snap, lens)])
                 if lens else np.zeros(0, np.int16))
    np.savez_compressed(os.path.join(out, 'bank.npz'), rows=bank_rows, snap=bank_snap,
                        col=bank_col,
                        habitat=(np.concatenate(bank_hab).astype(np.int8) if bank_hab
                                 else np.zeros(0, np.int8)))

    rows_l, alive_l = [], []
    n_tracks = 0
    for wi in range(len(win_raws)):
        rl = []
        for o in range(win_len):
            rr = sense_rows(win_raws[wi][o], cal).astype(np.int16)
            rr[~win_alive[wi][o]] = 0
            rl.append(rr)
        rows_l.append(np.stack(rl, axis=1))
        alive_l.append(np.stack(win_alive[wi], axis=1))
        n_tracks += len(win_slots[wi])
    rows_all = (np.concatenate(rows_l, axis=0) if rows_l
                else np.zeros((0, win_len, 13), dtype=np.int16))
    alive_all = (np.concatenate(alive_l, axis=0) if alive_l
                 else np.zeros((0, win_len), dtype=bool))
    np.savez_compressed(os.path.join(out, 'traces.npz'), rows=rows_all, alive=alive_all,
                        habitat=np.concatenate(win_hab).astype(np.int8) if win_hab else np.zeros(0, np.int8),
                        window=np.repeat(np.asarray(win_idx, dtype=np.int8),
                                         [len(t) for t in win_slots]),
                        slots=np.concatenate(win_slots),
                        start=np.asarray(win_start, dtype=np.int64))

    np.savez_compressed(os.path.join(out, 'calib.npz'), food_cs=cal['food'][0], food_cf=cal['food'][1],
                        crowd_cs=cal['crowd_slope'][0], crowd_cf=cal['crowd_slope'][1],
                        ch2_cs=cal['ch2'][0], ch2_cf=cal['ch2'][1],
                        cover_div=cal['cover'][1], light_div=cal['light'][1], energy_div=cal['energy'][1],
                        food_here_div=cal['food_here'][1], crowd_div=cal['crowd'][1],
                        cover_med=cal['cover'][0], light_med=cal['light'][0], energy_med=cal['energy'][0],
                        food_here_med=cal['food_here'][0], crowd_med=cal['crowd'][0])

    lines = []
    for k in range(13):
        v = bank_rows[:, k].astype(np.int64) if len(bank_rows) else np.zeros(0, np.int64)
        M = int(np.median(np.abs(v))) if len(v) else 0
        Z = float((np.abs(v) == 127).mean()) if len(v) else 0.0
        fl = cal['flags']
        if k in (0, 3):
            rule, X, Y, F = 'exempt', 0, 0, '-'
        elif k in (1, 2):
            rule, X, Y, F = 'slope', cal['food'][0], cal['food'][1], fl['food']
        elif k in (4, 5, 6, 7, 8):
            key = ('cover', 'light', 'energy', 'food_here', 'crowd')[k - 4]
            rule, X, Y, F = 'level', cal[key][1], cal[key][0], fl[key]
        elif k in (9, 10):
            rule, X, Y, F = 'slope', cal['crowd_slope'][0], cal['crowd_slope'][1], fl['crowd_slope']
        else:
            rule, X, Y, F = 'slope', cal['ch2'][0], cal['ch2'][1], 'PROVISIONAL ' + fl['ch2']
        lines.append('row %d %s %s scale %d floor %d median %d sat %.3f flags %s' % (k, NAMES[k], rule, X, Y, M, Z, F))
    txt = '\n'.join(lines) + '\n'
    with open(os.path.join(out, 'calib.txt'), 'w') as fh:
        fh.write(txt)
    print(txt, end='')
    return {'snapshots': n_snap, 'samples': len(bank_rows), 'tracks': n_tracks, 'windows': len(win_raws)}


def _hand_world():
    """The hand world of check 1 (CPU only): returns (field, parts, cover, light, nbr, N)."""
    geom = globe_geom.build_geom(4)
    N = 4
    nbr = np.asarray(geom['nbr']).astype(np.int64)
    S = int(geom['S'])
    field = np.zeros((4, S), np.uint32)
    field[0, [9, 1, 6, 4, 5]] = [9000, 1000, 500, 2500, 4000]
    field[2, [9, 1, 6, 4, 5]] = [300, 100, 0, 700, 50]
    cover = np.zeros(S, np.uint32)
    cover[[5, 8, 9, 10, 13]] = 255
    light = np.zeros(S, np.uint32)
    light[5] = 777
    parts = np.zeros((8, 5), np.uint32)
    spec = [((1 << 16) + 100, (1 << 16) + 200, 1000, 1), ((1 << 16) + 5000, (1 << 16) + 60000, 3000, 1),
            (2 << 16, 1 << 16, 500, 1), (1 << 16, 2 << 16, 0, 1), (0, 1 << 16, 700, 0)]
    for i, (pu, pv, e, a) in enumerate(spec):
        parts[ROW_PU, i] = pu
        parts[ROW_PV, i] = pv
        parts[ROW_E, i] = e
        parts[ROW_ALIVE, i] = a
    return field, parts, cover, light, nbr, N


def _test_hand():
    field, parts, cover, light, nbr, N = _hand_world()
    if list(nbr[5]) != [9, 1, 6, 4]:
        print('nbr[5] = %s' % list(nbr[5]))
        return False
    if list(squares(parts, N)) != [5, 5, 9, 6, 1]:
        print('squares = %s' % list(squares(parts, N)))
        return False
    raw = raw_rows(field, parts, cover, light, nbr, N, [0])
    want = {'food_du': 8000, 'food_dv': -2000, 'food_here': 4000, 'cover': 255, 'light': 777,
            'energy': 1000, 'crowd_others': 1, 'crowd_du': 1, 'crowd_dv': 1, 'crowd_here': 2,
            'ch2_du': 200, 'ch2_dv': -700, 'ch2_here': 50}
    for k, v in want.items():
        if int(raw[k][0]) != v:
            print('raw %s = %d, want %d' % (k, int(raw[k][0]), v))
            return False
    hab = habitat(cover, nbr, [9, 5, 6, 1, 50])
    if list(hab) != [2, 1, 1, 1, 0]:
        print('habitat = %s' % list(hab))
        return False
    return True


def _test_rows():
    field, parts, cover, light, nbr, N = _hand_world()
    cal = {'food': (64, 1024), 'crowd_slope': (32, 1), 'ch2': (64, 1024),
           'cover': (0, 255), 'light': (0, 777), 'energy': (2000, 1000),
           'food_here': (0, 4000), 'crowd': (0, 1), 'flags': {}}
    raw = raw_rows(field, parts, cover, light, nbr, N, [0, 1])
    rows = sense_rows(raw, cal)
    want = [[0, 101, -25, 64, 32, 32, -32, 32, 32, 10, 10, 11, -41],
            [0, 101, -25, 64, 32, 32, 32, 32, 32, 10, 10, 11, -41]]
    if rows.tolist() != want:
        print('rows = %s' % rows.tolist())
        return False
    return True


def _test_calib():
    MED, DIV, fl = calib_level([0, 0, 10, 20, 30, 40])
    if (MED, DIV, fl) != (15, 15, '-'):
        print('level1 = %r' % ((MED, DIV, fl),))
        return False
    vals = level_value([0, 0, 10, 20, 30, 40], MED, DIV)
    if list(vals) != [-32, -32, -10, 10, 32, 53]:
        print('level1 values = %s' % list(vals))
        return False
    r = np.concatenate([np.full(80, 1), np.full(20, 1000)])
    MED, DIV, fl = calib_level(r)
    if (MED, DIV, fl) != (1, 274, 'SAT-ADJUSTED'):
        print('level2 = %r' % ((MED, DIV, fl),))
        return False
    v = level_value(r, MED, DIV)
    if sorted(set(v.tolist())) != [0, 116]:
        print('level2 values = %s' % sorted(set(v.tolist())))
        return False
    r = np.concatenate([np.full(8, 0), np.full(2, 255)])
    MED, DIV, fl = calib_level(r)
    if (MED, DIV, fl) != (0, 69, 'SAT-ADJUSTED'):
        print('level3 = %r' % ((MED, DIV, fl),))
        return False
    for a in (np.zeros(5, np.int64), np.full(5, 5, np.int64)):
        if calib_level(a) != (0, 0, 'NO SIGNAL'):
            print('level4 = %r' % (calib_level(a),))
            return False
    d, h = [100, -50, 0, 200], [0, 1000, 500, 3000]
    CS, CF, fl = calib_slope(d, h)
    if (CS, CF, fl) != (84, 75, 'SAT-ADJUSTED'):
        print('slope1 = %r' % ((CS, CF, fl),))
        return False
    v = rel_sense(d, h, CS, CF)
    if list(v) != [112, -3, 0, 5]:
        print('slope1 values = %s' % list(v))
        return False
    d = [100, -50, 0, 200, 30, -30, 10, 5]
    h = [0, 1000, 500, 3000, 900, 900, 100, 100]
    CS, CF, fl = calib_slope(d, h)
    if (CS, CF, fl) != (662, 35, '-'):
        print('slope2 = %r' % ((CS, CF, fl),))
        return False
    v = rel_sense(d, h, CS, CF)
    if list(v) != [127, -31, 0, 43, 21, -21, 49, 24]:
        print('slope2 values = %s' % list(v))
        return False
    field, parts, cover, light, nbr, N = _hand_world()
    raw = raw_rows(field, parts, cover, light, nbr, N, [0, 1])
    cal = calibrate(raw)
    need = ['food', 'crowd_slope', 'ch2', 'cover', 'light', 'energy', 'food_here', 'crowd', 'flags']
    if sorted(cal) != sorted(need):
        print('cal keys = %s' % sorted(cal))
        return False
    return True


def _test_gpu(d):
    p = gc.GlobeParams(N=16, F=4, n0=200, capacity=800, seed=3, forests=1, forest_spinup=1.0,
                       taxis_gain=0.0)
    run(p, d, settle=40, hours=6, hour_steps=20, window_hours=(1, 3, 5), win_len=16,
        track=20, sample=300, seed=1)
    names = ['snap_%02d.npz' % h for h in range(6)]
    names += ['bank.npz', 'traces.npz', 'calib.npz', 'calib.txt']
    for nm in names:
        if not os.path.exists(os.path.join(d, nm)):
            print('missing %s' % nm)
            return False
    with open(os.path.join(d, 'calib.txt')) as fh:
        lines = [l for l in fh.read().splitlines() if l.strip()]
    if len(lines) != 13:
        print('calib.txt has %d lines' % len(lines))
        return False
    bank = np.load(os.path.join(d, 'bank.npz'))
    rows = bank['rows']
    if rows.ndim != 2 or rows.shape[1] != 13 or len(rows) == 0:
        print('bank rows shape %s' % (rows.shape,))
        return False
    if int(rows.min()) < -127 or int(rows.max()) > 127:
        print('bank range %d..%d' % (int(rows.min()), int(rows.max())))
        return False
    if not (np.all(rows[:, 0] == 0) and np.all(rows[:, 3] == 64)):
        print('bank rows 0/3 wrong')
        return False
    if len(np.unique(rows[:, 4])) > 2:
        print('bank row 4 has %d values' % len(np.unique(rows[:, 4])))
        return False
    tr = np.load(os.path.join(d, 'traces.npz'))
    if tr['rows'].ndim != 3 or tr['rows'].shape[1] != 16 or tr['rows'].shape[2] != 13:
        print('traces rows shape %s' % (tr['rows'].shape,))
        return False
    if tr['rows'].shape[0] <= 0:
        print('no tracks')
        return False
    av = tr['alive'].astype(np.int8)
    if (np.diff(av, axis=1) > 0).any():
        print('alive goes False -> True')
        return False
    if sorted(set(np.unique(tr['habitat']).tolist())) not in ([], [0], [0, 1], [0, 2], [0, 1, 2]):
        print('habitat %s' % sorted(np.unique(tr['habitat']).tolist()))
        return False
    return True


def _test_reload(d, p):
    geom = globe_geom.build_geom(p.N, d16=p.d16, init_amount=p.field_init * p.Q)
    nbr = np.asarray(geom['nbr']).astype(np.int64)
    snap = np.load(os.path.join(d, 'snap_00.npz'))
    bank = np.load(os.path.join(d, 'bank.npz'))
    cal = np.load(os.path.join(d, 'calib.npz'))
    cd = {'food': (int(cal['food_cs']), int(cal['food_cf'])),
          'crowd_slope': (int(cal['crowd_cs']), int(cal['crowd_cf'])),
          'ch2': (int(cal['ch2_cs']), int(cal['ch2_cf'])),
          'cover': (int(cal['cover_med']), int(cal['cover_div'])),
          'light': (int(cal['light_med']), int(cal['light_div'])),
          'energy': (int(cal['energy_med']), int(cal['energy_div'])),
          'food_here': (int(cal['food_here_med']), int(cal['food_here_div'])),
          'crowd': (int(cal['crowd_med']), int(cal['crowd_div'])), 'flags': {}}
    sel = bank['snap'] == 0
    n0 = int(sel.sum())
    if n0:
        raw = raw_rows(snap['field'], snap['parts8'], snap['cover'], snap['light'], nbr, int(p.N), bank['col'][sel])
        if not np.array_equal(sense_rows(raw, cd), bank['rows'][sel]):
            print('reload mismatch')
            return False
    if n0 == 0:
        print('no bank samples of snapshot 0')
        return False
    return True


def selftest():
    d = tempfile.mkdtemp(prefix='bv2_sense_')
    p = gc.GlobeParams(N=16, F=4, n0=200, capacity=800, seed=3, forests=1, forest_spinup=1.0,
                       taxis_gain=0.0)
    try:
        results = [('1 HAND WORLD', _test_hand()), ('2 ROWS', _test_rows()),
                   ('3 CALIBRATION', _test_calib()), ('4 SMALL GPU RUN', _test_gpu(d)),
                   ('5 RELOAD', _test_reload(d, p))]
    finally:
        for root, dirs, files in os.walk(d, topdown=False):
            for f in files:
                os.remove(os.path.join(root, f))
            for sub in dirs:
                os.rmdir(os.path.join(root, sub))
        os.rmdir(d)
    for name, ok in results:
        print('%s: %s' % (name, 'PASS' if ok else 'FAIL'))
    if all(ok for _, ok in results):
        print('BV2 SENSE OK')
    raise SystemExit(0 if all(ok for _, ok in results) else 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--selftest', action='store_true')
    ap.add_argument('--run', action='store_true')
    ap.add_argument('--out', default='bv2_data')
    ap.add_argument('--spinup', type=float, default=30.0)
    ap.add_argument('--seed', type=int, default=1)
    a = ap.parse_args()
    if a.selftest:
        selftest()
        return
    if a.run:
        p = gc.GlobeParams(N=128, F=4, n0=5, capacity=450000, seed=a.seed, sun_total=6000.0,
                           brains=0, taxis_gain=0.0, forests=1, forest_share=0.5, forest_spinup=a.spinup)
        counts = run(p, a.out, settle=2150, hours=24, hour_steps=179, window_hours=(4, 12, 20),
                     win_len=128, track=667, sample=20000, seed=a.seed)
        print(counts)
        return
    ap.print_help()


if __name__ == '__main__':
    main()
