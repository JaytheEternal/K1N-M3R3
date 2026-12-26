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
import savegame

ROW_PU, ROW_PV = gc.ROW_PU, gc.ROW_PV
ROW_E, ROW_ALIVE, ROW_FACE = gc.ROW_E, gc.ROW_ALIVE, gc.ROW_FACE

NAMES = ['noise', 'food_u', 'food_v', 'const', 'cover', 'light', 'energy', 'food_here', 'crowd',
         'crowd_u', 'crowd_v', 'ch2_u', 'ch2_v', 'ch1_u', 'ch1_v', 'ch3_u', 'ch3_v', 'ch1_here', 'ch2_here',
         'ch3_here']
NROWS = 20   # spec BV2 v2 V2: input slots 0-19 (slots 20-31 of a brain input stay 0)
KEYS = ('food_du', 'food_dv', 'food_here', 'cover', 'light', 'energy', 'crowd_others',
        'crowd_du', 'crowd_dv', 'crowd_here', 'ch2_du', 'ch2_dv', 'ch2_here',
        'ch1_du', 'ch1_dv', 'ch1_here', 'ch3_du', 'ch3_dv', 'ch3_here')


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
    """The 19 raw sense inputs, one value per column of cols: dict of int64 arrays of len(cols).
    crowd[q] counts LIVING columns of parts on square q; crowd_others = crowd[sq] - 1."""
    cols = np.asarray(cols, dtype=np.int64)
    sq_all = squares(parts, N)
    sq = sq_all[cols]
    f0 = field[0].astype(np.int64)
    f2 = field[2].astype(np.int64)
    f1 = field[1].astype(np.int64)
    f3 = field[3].astype(np.int64)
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
        'ch1_du': f1[ch[:, 0]] - f1[ch[:, 1]],
        'ch1_dv': f1[ch[:, 2]] - f1[ch[:, 3]],
        'ch1_here': f1[sq],
        'ch3_du': f3[ch[:, 0]] - f3[ch[:, 1]],
        'ch3_dv': f3[ch[:, 2]] - f3[ch[:, 3]],
        'ch3_here': f3[sq],
    }
    return {k: np.asarray(v, dtype=np.int64) for k, v in out.items()}


def calib_slope(d, here):
    """SLOPE calibration (spec BV2 v2 V9, CH RULE v2) -> (CS, CF, flags). CF = max(1, median of here);
    CS = median of 32*(here+CF)/|d| over d != 0, then the saturation loop (<= 15 % of samples at 127).
    GUARD: DEGENERATE (usable in no bar) if the loop ends at CS 1 or > 25 % of samples read 0."""
    d = np.asarray(d, dtype=np.int64)
    here = np.asarray(here, dtype=np.int64)
    if d.size == 0:
        return 0, 1, 'NO SIGNAL'
    CF = max(1, int(np.median(here)))
    nz = d != 0
    if not nz.any():
        return 0, CF, 'NO SIGNAL'
    ratio = 32.0 * (here[nz] + CF) / np.abs(d[nz])
    CS = max(1, min(65535, int(np.round(np.median(ratio)))))
    fl = '-'
    while (np.abs(rel_sense(d, here, CS, CF)) == 127).mean() > 0.15 and CS > 1:
        CS = max(1, CS * 7 // 8)
        fl = 'SAT-ADJUSTED'
    if CS == 1 or zero_share(d, here, CS, CF) > 0.25:
        fl = 'DEGENERATE'
    return CS, CF, fl


def zero_share(d, here, CS, CF):
    """Share of samples whose SLOPE value is 0 (V9 guard; printed per row in calib.txt)."""
    d = np.asarray(d, dtype=np.int64)
    if d.size == 0:
        return 0.0
    return float((rel_sense(d, here, CS, CF) == 0).mean())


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
    """cal dict from the pooled raw_rows of every snapshot sample: food, crowd_slope, ch2, ch1 and ch3
    slopes (u and v pooled: d = concat, here repeated twice), cover/light/energy/food_here/crowd levels,
    ch1/ch2/ch3 here levels, and flags per key."""
    cal, flags = {}, {}
    for key, du, dv, here in (('food', 'food_du', 'food_dv', 'food_here'),
                              ('crowd_slope', 'crowd_du', 'crowd_dv', 'crowd_here'),
                              ('ch2', 'ch2_du', 'ch2_dv', 'ch2_here'),
                              ('ch1', 'ch1_du', 'ch1_dv', 'ch1_here'),
                              ('ch3', 'ch3_du', 'ch3_dv', 'ch3_here')):
        d = np.concatenate([raw[du], raw[dv]])
        h = np.concatenate([raw[here], raw[here]])
        CS, CF, fl = calib_slope(d, h)
        cal[key] = (CS, CF)
        flags[key] = fl
    for key, rk in (('cover', 'cover'), ('light', 'light'), ('energy', 'energy'),
                    ('food_here', 'food_here'), ('crowd', 'crowd_others'),
                    ('ch1_here', 'ch1_here'), ('ch2_here', 'ch2_here'), ('ch3_here', 'ch3_here')):
        MED, DIV, fl = calib_level(raw[rk])
        cal[key] = (MED, DIV)
        flags[key] = fl
    cal['flags'] = flags
    return cal


def sense_rows(raw, cal):
    """The 20 input rows (slots 0-19) of every column of raw, int16 (n, 20); slots 20-31 are 0."""
    n = int(np.asarray(raw['cover']).shape[0])
    rows = np.zeros((NROWS, n), dtype=np.int16)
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
    for key, a, b in (('ch1', 13, 14), ('ch3', 15, 16)):
        cs, cf = cal[key]
        rows[a] = rel_sense(raw[key + '_du'], raw[key + '_here'], cs, cf)
        rows[b] = rel_sense(raw[key + '_dv'], raw[key + '_here'], cs, cf)
    for key, k in (('ch1_here', 17), ('ch2_here', 18), ('ch3_here', 19)):
        rows[k] = level_value(raw[key], *cal[key])
    return rows.T


def habitat(cover, nbr, sq):
    """int8 per square: 2 forest (cover == 255 here), 1 edge (any of the 4 neighbours differs
    from here), else 0 bare."""
    sq = np.asarray(sq, dtype=np.int64)
    f = np.asarray(cover) == 255
    edge = ~(f[nbr[sq]] == f[sq][:, None]).all(axis=1)
    return np.where(edge, 1, np.where(f[sq], 2, 0)).astype(np.int8)


def run(p, out, settle, hours, hour_steps, window_hours, win_len, track, sample, seed, world=None):
    """Calibration run (spec Part 2, W4 smell 0 / brains 0, W5 traces): settle, then one day of
    snapshots + samples + tracked windows. world = an already-built world (from a save); None builds
    gg.GpuGlobe(p). Every step must end with error 0 and no overflow."""
    if world is None:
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
    t0 = int(world.t)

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
                 if bank_raws else np.zeros((0, NROWS), dtype=np.int16))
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
                else np.zeros((0, win_len, NROWS), dtype=np.int16))
    alive_all = (np.concatenate(alive_l, axis=0) if alive_l
                 else np.zeros((0, win_len), dtype=bool))
    np.savez_compressed(os.path.join(out, 'traces.npz'), rows=rows_all, alive=alive_all,
                        habitat=np.concatenate(win_hab).astype(np.int8) if win_hab else np.zeros(0, np.int8),
                        window=np.repeat(np.asarray(win_idx, dtype=np.int8),
                                         [len(t) for t in win_slots]),
                        slots=np.concatenate(win_slots),
                        start=np.asarray(win_start, dtype=np.int64))

    # spec BV2 v2 V10 (Gemini finding 4, GPU job (6)): row 4's centre = round(bank mean of row 4), recomputed at
    # every recalibration and saved with the calibration (round half up; the bank's row 4 is never negative here).
    cover_centre = int(np.floor(float(bank_rows[:, 4].astype(np.int64).mean()) + 0.5)) if len(bank_rows) else 0
    np.savez_compressed(os.path.join(out, 'calib.npz'), food_cs=cal['food'][0], food_cf=cal['food'][1],
                        cover_centre=cover_centre,
                        crowd_cs=cal['crowd_slope'][0], crowd_cf=cal['crowd_slope'][1],
                        ch2_cs=cal['ch2'][0], ch2_cf=cal['ch2'][1],
                        cover_div=cal['cover'][1], light_div=cal['light'][1], energy_div=cal['energy'][1],
                        food_here_div=cal['food_here'][1], crowd_div=cal['crowd'][1],
                        cover_med=cal['cover'][0], light_med=cal['light'][0], energy_med=cal['energy'][0],
                        food_here_med=cal['food_here'][0], crowd_med=cal['crowd'][0],
                        ch1_cs=cal['ch1'][0], ch1_cf=cal['ch1'][1], ch3_cs=cal['ch3'][0], ch3_cf=cal['ch3'][1],
                        ch1_here_med=cal['ch1_here'][0], ch1_here_div=cal['ch1_here'][1],
                        ch2_here_med=cal['ch2_here'][0], ch2_here_div=cal['ch2_here'][1],
                        ch3_here_med=cal['ch3_here'][0], ch3_here_div=cal['ch3_here'][1])

    lines = []
    for k in range(NROWS):
        v = bank_rows[:, k].astype(np.int64) if len(bank_rows) else np.zeros(0, np.int64)
        M = int(np.median(np.abs(v))) if len(v) else 0
        Z = float((np.abs(v) == 127).mean()) if len(v) else 0.0
        Z0 = float((v == 0).mean()) if len(v) else 0.0
        fl = cal['flags']
        if k in (0, 3):
            rule, X, Y, F = 'exempt', 0, 0, '-'
        elif k in (1, 2, 9, 10, 11, 12, 13, 14, 15, 16):
            key = {1: 'food', 2: 'food', 9: 'crowd_slope', 10: 'crowd_slope', 11: 'ch2', 12: 'ch2',
                   13: 'ch1', 14: 'ch1', 15: 'ch3', 16: 'ch3'}[k]
            rule, X, Y, F = 'slope', cal[key][0], cal[key][1], fl[key]
        else:
            key = {4: 'cover', 5: 'light', 6: 'energy', 7: 'food_here', 8: 'crowd', 17: 'ch1_here',
                   18: 'ch2_here', 19: 'ch3_here'}[k]
            rule, X, Y, F = 'level', cal[key][1], cal[key][0], fl[key]
        if k >= 11:
            F = 'REPORTED ' + F   # spec BV2 v2 V2: rows 11-19 are reported per row, outside every pass bar
        lines.append('row %d %s %s scale %d floor %d median %d sat %.3f zero %.3f flags %s'
                     % (k, NAMES[k], rule, X, Y, M, Z, Z0, F)
                     + (' centre %d' % cover_centre if k == 4 else ''))
    txt = '\n'.join(lines) + '\n'
    with open(os.path.join(out, 'calib.txt'), 'w') as fh:
        fh.write(txt)
    print(txt, end='')
    return {'snapshots': n_snap, 'samples': len(bank_rows), 'tracks': n_tracks,
            'windows': len(win_raws), 't0': t0}


def from_save(path, out, settle=0, hours=24, hour_steps=179, window_hours=(4, 12, 20), win_len=128, track=667,
              sample=20000, seed=1):
    """spec BV2 v2 V1: calibrate from a saved world, loaded EXACTLY AS SAVED (its own settings and capacity;
    settle 0 because the save IS the spin-up). Writes out/source.txt: the save path, its t and its settings."""
    world, _ = savegame.load(path)
    p = world.p
    t_save = int(world.t)
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, 'source.txt'), 'w') as fh:
        fh.write('save %s\nt %d\ncapacity %d\nsettings %r\n' % (path, t_save, p.capacity, vars(p)))
    res = run(p, out, settle, hours, hour_steps, window_hours, win_len, track, sample, seed, world=world)
    res['t_save'] = t_save
    res['capacity'] = int(p.capacity)
    return res


def _hand_world():
    """The hand world of check 1 (CPU only): returns (field, parts, cover, light, nbr, N)."""
    geom = globe_geom.build_geom(4)
    N = 4
    nbr = np.asarray(geom['nbr']).astype(np.int64)
    S = int(geom['S'])
    field = np.zeros((4, S), np.uint32)
    field[0, [9, 1, 6, 4, 5]] = [9000, 1000, 500, 2500, 4000]
    field[2, [9, 1, 6, 4, 5]] = [300, 100, 0, 700, 50]
    field[1, [9, 1, 6, 4, 5]] = [600, 200, 100, 900, 300]
    field[3, [9, 1, 6, 4, 5]] = [0, 50, 400, 100, 20]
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
            'ch2_du': 200, 'ch2_dv': -700, 'ch2_here': 50,
            'ch1_du': 400, 'ch1_dv': -800, 'ch1_here': 300, 'ch3_du': -50, 'ch3_dv': 300,
            'ch3_here': 20}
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
    cal = {'food': (64, 1024), 'crowd_slope': (32, 1), 'ch2': (64, 1024), 'ch1': (64, 1024),
           'ch3': (32, 16), 'cover': (0, 255), 'light': (0, 777), 'energy': (2000, 1000),
           'food_here': (0, 4000), 'crowd': (0, 1), 'ch1_here': (0, 300), 'ch2_here': (0, 50),
           'ch3_here': (100, 10), 'flags': {}}
    raw = raw_rows(field, parts, cover, light, nbr, N, [0, 1])
    rows = sense_rows(raw, cal)
    want = [[0, 101, -25, 64, 32, 32, -32, 32, 32, 10, 10, 11, -41, 19, -38, -44, 127, 32, 32, -127],
            [0, 101, -25, 64, 32, 32, 32, 32, 32, 10, 10, 11, -41, 19, -38, -44, 127, 32, 32, -127]]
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
    if (CS, CF, fl) != (600, 750, '-'):   # V9: CF = median of here; zero share 0.25 is not > 0.25
        print('slope1 = %r' % ((CS, CF, fl),))
        return False
    v = rel_sense(d, h, CS, CF)
    if list(v) != [80, -17, 0, 32]:
        print('slope1 values = %s' % list(v))
        return False
    d = [100, -50, 0, 200, 30, -30, 10, 5]
    h = [0, 1000, 500, 3000, 900, 900, 100, 100]
    CS, CF, fl = calib_slope(d, h)
    if (CS, CF, fl) != (1707, 700, '-'):
        print('slope2 = %r' % ((CS, CF, fl),))
        return False
    v = rel_sense(d, h, CS, CF)
    if list(v) != [127, -50, 0, 92, 32, -32, 21, 10]:
        print('slope2 values = %s' % list(v))
        return False
    if calib_slope([1000] * 10, [0] * 10) != (1, 1, 'DEGENERATE'):   # V9 guard: loop ends at CS 1
        print('slope3 = %r' % (calib_slope([1000] * 10, [0] * 10),))
        return False
    if calib_slope([0, 0, 0, 10], [100] * 4) != (640, 100, 'DEGENERATE'):   # V9 guard: 75 % read 0
        print('slope4 = %r' % (calib_slope([0, 0, 0, 10], [100] * 4),))
        return False
    field, parts, cover, light, nbr, N = _hand_world()
    raw = raw_rows(field, parts, cover, light, nbr, N, [0, 1])
    cal = calibrate(raw)
    need = ['food', 'crowd_slope', 'ch2', 'ch1', 'ch3', 'cover', 'light', 'energy', 'food_here',
            'crowd', 'ch1_here', 'ch2_here', 'ch3_here', 'flags']
    if sorted(cal) != sorted(need):
        print('cal keys = %s' % sorted(cal))
        return False
    return True


def _centre_ok(d, rows):
    """spec V10: calib.npz carries cover_centre = round half up of the bank mean of row 4, and calib.txt row 4
    names it."""
    cal = np.load(os.path.join(d, 'calib.npz'))
    if 'cover_centre' not in cal.files:
        print('calib.npz has no cover_centre')
        return False
    want = int(np.floor(float(rows[:, 4].astype(np.int64).mean()) + 0.5))
    if int(cal['cover_centre']) != want:
        print('cover_centre %d, bank mean rounds to %d' % (int(cal['cover_centre']), want))
        return False
    with open(os.path.join(d, 'calib.txt')) as fh:
        r4 = [l for l in fh.read().splitlines() if l.startswith('row 4 ')]
    if len(r4) != 1 or not r4[0].endswith(' centre %d' % want):
        print('calib.txt row 4 does not name centre %d' % want)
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
    if len(lines) != 20:
        print('calib.txt has %d lines' % len(lines))
        return False
    for l in lines:
        if int(l.split()[1]) >= 11 and 'REPORTED' not in l:
            print('row %s lacks REPORTED' % l.split()[1])
            return False
    bank = np.load(os.path.join(d, 'bank.npz'))
    rows = bank['rows']
    if rows.ndim != 2 or rows.shape[1] != 20 or len(rows) == 0:
        print('bank rows shape %s' % (rows.shape,))
        return False
    if int(rows.min()) < -127 or int(rows.max()) > 127:
        print('bank range %d..%d' % (int(rows.min()), int(rows.max())))
        return False
    if not (np.all(rows[:, 0] == 0) and np.all(rows[:, 3] == 64)):
        print('bank rows 0/3 wrong')
        return False
    if not _centre_ok(d, rows):
        return False
    if len(np.unique(rows[:, 4])) > 2:
        print('bank row 4 has %d values' % len(np.unique(rows[:, 4])))
        return False
    tr = np.load(os.path.join(d, 'traces.npz'))
    if tr['rows'].ndim != 3 or tr['rows'].shape[1] != 16 or tr['rows'].shape[2] != 20:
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
          'ch1': (int(cal['ch1_cs']), int(cal['ch1_cf'])),
          'ch3': (int(cal['ch3_cs']), int(cal['ch3_cf'])),
          'ch1_here': (int(cal['ch1_here_med']), int(cal['ch1_here_div'])),
          'ch2_here': (int(cal['ch2_here_med']), int(cal['ch2_here_div'])),
          'ch3_here': (int(cal['ch3_here_med']), int(cal['ch3_here_div'])),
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


def _test_from_save(d2):
    """spec BV2 v2 V1: a saved BP world is loaded EXACTLY AS SAVED and calibrated from it (settle 0)."""
    p = gc.GlobeParams(N=16, F=4, n0=200, capacity=800, seed=3, forests=1, forest_share=0.5, forest_spinup=1.0,
                       taxis_gain=0.0, bp_on=1, bp_link=1, sun_split16=32768, energy_cap=4.0)
    w = gg.GpuGlobe(p)
    for t in range(60):
        r = w.step()
        if r['error'] != 0 or r['overflow']:
            print('step %d: error %r overflow %r' % (t, r['error'], r['overflow']))
            return False
    path = os.path.join(d2, 's.npz')
    savegame.save(w, path)
    out = os.path.join(d2, 'out')
    res = from_save(path, out, settle=0, hours=2, hour_steps=10, window_hours=(0, 1), win_len=8,
                    track=10, sample=200, seed=1)
    if res['t_save'] != 60 or res['t0'] != 60:
        print('t_save %r t0 %r' % (res['t_save'], res['t0']))
        return False
    if res['capacity'] != 800:
        print('capacity %r' % res['capacity'])
        return False
    names = ['snap_00.npz', 'snap_01.npz', 'bank.npz', 'traces.npz', 'calib.npz', 'calib.txt', 'source.txt']
    for nm in names:
        if not os.path.exists(os.path.join(out, nm)):
            print('missing %s' % nm)
            return False
    if int(np.load(os.path.join(out, 'snap_00.npz'))['t']) != 60:
        print('snap_00 t is not 60')
        return False
    with open(os.path.join(out, 'calib.txt')) as fh:
        lines = [l for l in fh.read().splitlines() if l.strip()]
    if len(lines) != 20:
        print('calib.txt has %d lines' % len(lines))
        return False
    bank = np.load(os.path.join(out, 'bank.npz'))
    rows = bank['rows']
    if rows.ndim != 2 or rows.shape[1] != 20 or rows.shape[0] == 0:
        print('bank rows shape %s' % (rows.shape,))
        return False
    if int(rows.min()) < -127 or int(rows.max()) > 127:
        print('bank range %d..%d' % (int(rows.min()), int(rows.max())))
        return False
    if not (np.all(rows[:, 0] == 0) and np.all(rows[:, 3] == 64)):
        print('bank rows 0/3 wrong')
        return False
    if not _centre_ok(out, rows):
        return False
    w2, _ = savegame.load(path)
    if not np.array_equal(np.load(os.path.join(out, 'snap_00.npz'))['field'], w2.get_field()):
        print('the world was changed by loading')
        return False
    return True


def selftest():
    import kin_tmp; kin_tmp.use()
    d = tempfile.mkdtemp(prefix='bv2_sense_')
    d2 = tempfile.mkdtemp(prefix='bv2_sense2_')
    p = gc.GlobeParams(N=16, F=4, n0=200, capacity=800, seed=3, forests=1, forest_spinup=1.0,
                       taxis_gain=0.0)
    try:
        results = [('1 HAND WORLD', _test_hand()), ('2 ROWS', _test_rows()),
                   ('3 CALIBRATION', _test_calib()), ('4 SMALL GPU RUN', _test_gpu(d)),
                   ('5 RELOAD', _test_reload(d, p)), ('6 FROM SAVE', _test_from_save(d2))]
    finally:
        for d in (d, d2):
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
    ap.add_argument('--from-save', default=None, help='spec BV2 v2 V1: calibrate from this save')
    a = ap.parse_args()
    if a.selftest:
        selftest()
        return
    if a.from_save:
        print(from_save(a.from_save, a.out, seed=a.seed))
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
