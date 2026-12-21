# gate1_measures.py -- Chemistry Gate 1 measures, plain numpy, CPU only.
# Nothing prints unless --selftest is given.
import math
import sys

import numpy as np

from chem_world import rel_sense
from globe_geom import pos_to_dir


def alive_squares(P, N):
    """(idx, sq): int64 slot indices with P[5] == 1 (ascending), and their square ids."""
    P = np.asarray(P)
    idx = np.flatnonzero(P[5] == 1).astype(np.int64)
    if idx.size == 0:
        return idx, np.zeros(0, np.int64)
    PU = P[0, idx].astype(np.int64)
    PV = P[1, idx].astype(np.int64)
    FACE = P[6, idx].astype(np.int64)
    sq = FACE * (N * N) + (PU >> 16) * N + (PV >> 16)
    return idx, sq


def lineage(genes, idx):
    """int8 array (+1 / -1 / 0) of each idx slot's lineage from genes[:, 2]."""
    g = np.asarray(genes)[idx, 2].astype(np.int64)
    out = np.zeros(g.shape[0], np.int8)
    out[g > 0] = 1
    out[g < 0] = -1
    return out


def habitat(cover, nbr):
    """int8 (S,): 2 all-forest square, 0 all-bare square, 1 every other square."""
    c = np.asarray(cover) != 0
    f = c[np.asarray(nbr, np.int64)]  # (S, 4)
    out = np.ones(c.shape[0], np.int8)
    out[f.all(axis=1)] = 2
    out[(~f).all(axis=1)] = 0
    return out


def chem_push(field, nbr, sq, gains, k, scale, flr):
    """(cx, cy) int64 push per creature; gains = genes rows of those creatures, (n, F)."""
    f = np.asarray(field, np.int64)
    nbr = np.asarray(nbr, np.int64)
    gains = np.asarray(gains, np.int64)
    n = len(sq)
    sx = np.zeros(n, np.int64)
    sy = np.zeros(n, np.int64)
    for c in range(f.shape[0]):
        here = f[c, sq]
        ru = rel_sense(f[c, nbr[sq, 0]] - f[c, nbr[sq, 1]], here, scale, flr)
        rv = rel_sense(f[c, nbr[sq, 2]] - f[c, nbr[sq, 3]], here, scale, flr)
        sx += gains[:, c] * ru
        sy += gains[:, c] * rv
    return (sx * k) >> 16, (sy * k) >> 16


def exposure(ch2, sq, lin, cls):
    """Dict EA, EB, FA, FB (floats); cls is per square, ch2 = field[2] as int64."""
    ch2 = np.asarray(ch2, np.int64)
    sq = np.asarray(sq, np.int64)
    lin = np.asarray(lin)
    cls = np.asarray(cls)
    part = lin != 0
    sp, lp = sq[part], lin[part]
    cp = cls[sp]
    val = ch2[sp]
    means = {}
    for c in (0, 1, 2):
        sel = cp == c
        if sel.any():
            means[c] = float(val[sel].mean())
    out = dict(EA=float('nan'), EB=float('nan'), FA=float('nan'), FB=float('nan'))
    for L, key in ((1, 'EA'), (-1, 'EB')):
        sel = lp == L
        if not sel.any():
            continue
        obs = float(val[sel].sum())
        exp = float(sum(means[int(c)] for c in cp[sel]))
        out[key] = obs / exp if exp != 0.0 else float('nan')
        s2 = sel & (cp == 2)
        m2 = means.get(2)
        if m2 and s2.any():
            out['FA' if L == 1 else 'FB'] = float(val[s2].mean()) / m2
    return out


def segregation(sq, lin, cover, nbr, N, shuffles=5):
    """(m3, null): clustering of forest creatures, plus within-block shuffle null mean."""
    sq = np.asarray(sq, np.int64)
    lin = np.asarray(lin)
    cover = np.asarray(cover)
    nbr = np.asarray(nbr, np.int64)
    S = 6 * N * N
    m = (cover[sq] != 0) & (lin != 0)
    nb = nbr[:, :4]

    def m3_of(av, bv):
        NA = np.zeros(S, np.int64)
        NB = np.zeros(S, np.int64)
        for j in range(nb.shape[1]):
            NA += av[nb[:, j]]
            NB += bv[nb[:, j]]
        same = np.sum(av * (av - 1 + NA) + bv * (bv - 1 + NB))
        tot = np.sum((av + bv) * (av + bv - 1 + NA + NB))
        return float(same / tot) if tot else float('nan')

    a = np.bincount(sq[m & (lin == 1)], minlength=S).astype(np.int64)
    b = np.bincount(sq[m & (lin == -1)], minlength=S).astype(np.int64)
    obs = m3_of(a, b)
    W = int(math.ceil(N / 5.0))
    qn = sq % (N * N)
    key = (sq // (N * N)) * W * W + ((qn // N) // 5) * W + (qn % N // 5)
    nulls = []
    if m.any():
        csq, clab, ckey = sq[m], lin[m].astype(np.int64), key[m]
        o = np.argsort(ckey, kind='stable')
        csq, clab, ckey = csq[o], clab[o], ckey[o]
        bounds = np.flatnonzero(np.diff(ckey)) + 1
        starts = np.concatenate(([0], bounds, [len(csq)])) if bounds.size \
            else np.array([0, len(csq)])
        for r in range(1, int(shuffles) + 1):
            rng = np.random.default_rng(r)
            lab = clab.copy()
            for i in range(len(starts) - 1):
                lab[starts[i]:starts[i + 1]] = rng.permutation(
                    clab[starts[i]:starts[i + 1]])
            av = np.bincount(csq, weights=(lab == 1).astype(np.float64),
                             minlength=S).astype(np.int64)
            bv = np.bincount(csq, weights=(lab == -1).astype(np.float64),
                             minlength=S).astype(np.int64)
            nulls.append(m3_of(av, bv))
    null = float(np.mean(nulls)) if nulls else float('nan')
    return obs, null


def dispersal(P0, P1, N):
    """(mask, dist): mask = both alive; dist = angle in squares per masked slot."""
    P0 = np.asarray(P0)
    P1 = np.asarray(P1)
    mask = (P0[5] == 1) & (P1[5] == 1)
    idx = np.flatnonzero(mask)
    Lr = N * 65536
    p = pos_to_dir(P0[6, idx].astype(np.int64), P0[0, idx].astype(np.int64),
                   P0[1, idx].astype(np.int64), Lr)
    q = pos_to_dir(P1[6, idx].astype(np.int64), P1[0, idx].astype(np.int64),
                   P1[1, idx].astype(np.int64), Lr)
    dot = np.sum(p * q, axis=-1)
    cross = np.linalg.norm(np.cross(p, q, axis=-1), axis=-1)
    angle = np.arctan2(cross, dot)
    return mask, angle * N / (math.pi / 2.0)


def reuse_count(P0, P1, mask, split_q):
    """Masked slots whose energy gain exceeds split_q // 2."""
    P0 = np.asarray(P0)
    P1 = np.asarray(P1)
    e0 = P0[4].astype(np.int64)
    e1 = P1[4].astype(np.int64)
    return int(np.count_nonzero(mask & (e1 - e0 > split_q // 2)))


def speed(P, idx):
    """float64 speed per idx slot: sqrt(VU^2 + VV^2) / 65536, V read as int32."""
    P = np.asarray(P)
    vu = P[2].view(np.int32)[idx].astype(np.float64)
    vv = P[3].view(np.int32)[idx].astype(np.float64)
    return np.sqrt(vu * vu + vv * vv) / 65536.0


def crowding(sq, S):
    """(max_count, p99) over occupied squares; (0, 0.0) if there are no creatures."""
    counts = np.bincount(np.asarray(sq, np.int64), minlength=int(S))
    occ = counts[counts > 0]
    if occ.size == 0:
        return 0, 0.0
    return int(occ.max()), float(np.percentile(occ, 99))


def block_sd(x, block=6, reps=1000, seed=12345):
    """sd of the mean of x under a moving-block bootstrap; nan if len(x) < block."""
    x = np.asarray(x, np.float64)
    n = len(x)
    if n < block:
        return float('nan')
    nb = int(math.ceil(n / block))
    rng = np.random.default_rng(seed)
    means = np.empty(int(reps), np.float64)
    for i in range(int(reps)):
        starts = rng.integers(0, n - block + 1, nb)
        sample = np.concatenate([x[s:s + block] for s in starts])[:n]
        means[i] = sample.mean()
    return float(np.std(means, ddof=1))


def decide(runs, P, seeds=(1, 2, 3)):
    """Gate verdict from the calibration runs; raises KeyError on a missing run."""
    table = {}
    for r in runs:
        table[(r['preset'], r['klabel'], r['scr'], r['seed'])] = r

    def R(preset, klabel, scr, seed):
        key = (preset, klabel, scr, seed)
        if key not in table:
            raise KeyError(key)
        return table[key]

    lines = []
    m = float(np.median([R(1, 'kmid', 0, s)['push_med_early'] for s in seeds]))
    mw = float(np.median([R(1, 'kmid', 0, s)['push_med'] for s in seeds]))
    P1 = bool(0.5 * P <= m <= 2.0 * P)
    lines.append("P1: median early pull %.4g (t <= 2150; whole run %.4g) in [%.4g, %.4g] (ref P=%.4g): %s"
                 % (m, mw, 0.5 * P, 2.0 * P, P, 'ok' if P1 else 'bad'))
    P2 = True
    for s in seeds:
        x = R(1, 'kmid', 0, s)
        z = R(1, 'k0', 0, s)
        y = R(1, 'kmid', 1, s)
        e_zx = 2.0 * math.sqrt(x['EB_sd'] ** 2 + z['EB_sd'] ** 2)
        e_zy = 2.0 * math.sqrt(x['EB_sd'] ** 2 + y['EB_sd'] ** 2)
        P2 = P2 and (z['EB_mean'] - x['EB_mean']) > e_zx \
            and (y['EB_mean'] - x['EB_mean']) > e_zy
    lines.append("P2: kmid beats k0 and scr1 by > 2 sd for seeds %s: %s"
                 % (','.join(str(s) for s in seeds), 'ok' if P2 else 'bad'))
    P3 = True
    for s in seeds:
        x = R(1, 'kmid', 0, s)
        z = R(1, 'k0', 0, s)
        P3 = P3 and abs(x['pop_mean'] - z['pop_mean']) <= 0.10 * z['pop_mean'] \
            and x['crowd_max'] <= 5 * z['crowd_max']
    kmid = [r for r in runs if r['klabel'] == 'kmid']
    P3 = P3 and all(r['max_err'] == 0 and not r['overflow'] for r in kmid)
    lines.append("P3: pop within 10%%, crowd <= 5x, kmid runs exact and not "
                 "overflowing: %s" % ('ok' if P3 else 'bad'))
    VOID = True
    for s in seeds:
        y = R(1, 'kmid', 1, s)
        z = R(1, 'k0', 0, s)
        d = y['EB_mean'] - z['EB_mean']
        e = 2.0 * math.sqrt(y['EB_sd'] ** 2 + z['EB_sd'] ** 2)
        VOID = VOID and abs(d) > e
    first = R(1, 'kmid', 1, seeds[0])['EB_mean'] - R(1, 'k0', 0, seeds[0])['EB_mean']
    same_sign = all((R(1, 'kmid', 1, s)['EB_mean'] - R(1, 'k0', 0, s)['EB_mean']) * first > 0
                    for s in seeds)
    VOID = VOID and same_sign
    lines.append("VOID: scr1 EB differs from k0 by > 2 sd with same sign: %s"
                 % ('ok' if VOID else 'no'))
    ref = R(3, 'k0', 0, 1)['fingerprint']
    CODE = all(R(3, kl, 0, 1)['fingerprint'] == ref
               for kl in ('klow', 'kmid', 'khigh'))
    lines.append("CODE: preset-3 seed-1 klow/kmid/khigh fingerprints match k0: %s"
                 % ('ok' if CODE else 'bad'))
    if not CODE:
        gate = 'CODE-FAIL'
    elif VOID:
        gate = 'VOID'
    elif P1 and P2 and P3:
        gate = 'PASS'
    else:
        gate = 'FAIL'
    return dict(P1=P1, P2=P2, P3=P3, VOID=VOID, CODE=CODE, GATE=gate, lines=lines)


def _selftest():
    ok = True

    def check(name, cond):
        nonlocal ok
        ok = ok and bool(cond)
        print("%s: %s" % (name, 'PASS' if cond else 'FAIL'))

    field = np.array([[1000, 3000, 1000]], np.uint32)
    nbr = np.array([[1, 2, 0, 0]], np.int64)
    cx, cy = chem_push(field, nbr, np.array([0], np.int64),
                       np.array([[64]], np.int64), 4096, 64, 1024)
    check("chem_push example", int(cx[0]) == 252 and int(cy[0]) == 0)

    out = exposure(np.array([10, 40, 30], np.int64), np.array([1, 1, 0, 0, 2], np.int64),
                   np.array([1, 1, -1, -1, -1], np.int8), np.array([0, 0, 2], np.int8))
    check("exposure example", out['EA'] == 1.6 and out['EB'] == 0.625
          and math.isnan(out['FA']) and out['FB'] == 1.0)

    hab = habitat(np.array([1, 1, 0, 0], np.uint32),
                  np.array([[1, 1, 1, 1], [2, 3, 2, 3], [0, 1, 2, 3],
                            [0, 1, 2, 3]], np.int64))
    check("habitat 4 squares", list(hab) == [2, 0, 1, 1])

    check("block_sd constant", block_sd(np.zeros(20), block=6, reps=50) == 0.0)
    check("block_sd varying", block_sd(np.arange(42, dtype=np.float64)) > 0.0)
    check("block_sd short", math.isnan(block_sd(np.arange(3.0), block=6)))

    def run(preset, klabel, scr, seed, fp='FP0'):
        return dict(preset=preset, klabel=klabel, scr=scr, seed=seed,
                    EB_mean=1.0, EB_sd=0.1, pop_mean=100.0, crowd_max=3,
                    push_med=1.0, push_med_early=1.0, max_err=0, overflow=False,
                    fingerprint=fp)

    runs = []
    for s in (1, 2, 3):
        runs.append(dict(run(1, 'k0', 0, s), EB_mean=1.5))
        runs.append(run(1, 'kmid', 0, s))
        runs.append(dict(run(1, 'kmid', 1, s), EB_mean=1.45))
    for kl in ('k0', 'klow', 'kmid', 'khigh'):
        runs.append(run(3, kl, 0, 1))
    res = decide(runs, 1.0)
    check("decide PASS", res['GATE'] == 'PASS' and res['P1'] and res['P2']
          and res['P3'] and not res['VOID'] and res['CODE'])
    runs2 = [dict(r) for r in runs]
    for r in runs2:
        if (r['preset'], r['klabel'], r['scr'], r['seed']) == (3, 'klow', 0, 1):
            r['fingerprint'] = 'FP9'
    res2 = decide(runs2, 1.0)
    check("decide CODE-FAIL", res2['GATE'] == 'CODE-FAIL' and not res2['CODE'])
    try:
        decide([r for r in runs if (r['preset'], r['klabel'], r['scr'],
                                    r['seed']) != (1, 'k0', 0, 2)], 1.0)
        raised = False
    except KeyError as e:
        raised = (1, 'k0', 0, 2) in e.args
    check("decide KeyError", raised)

    P = np.zeros((7, 3), np.uint32)
    P[5, 0] = 1
    P[5, 2] = 1
    P[6, 2] = 1
    P[0, 2] = 2 * 65536
    P[1, 2] = 3 * 65536
    idx_a, sq_a = alive_squares(P, 4)
    check("alive_squares row layout", list(idx_a) == [0, 2] and int(sq_a[1]) == 27)

    import globe_geom
    nbr_g = globe_geom.build_geom(10)['nbr']
    cover_g = np.full(600, 255, np.uint32)
    m3, _ = segregation(np.array([22, 22, 22, 22, 32, 88, 88], np.int64),
                        np.array([1, 1, 1, -1, 1, -1, -1], np.int8),
                        cover_g, nbr_g, 10)
    check("segregation cover per square", abs(m3 - 14.0 / 22.0) < 1e-12)

    if ok:
        print("G1 MEASURES SELFTEST OK")
    return 0 if ok else 1


if __name__ == '__main__':
    if '--selftest' in sys.argv:
        sys.exit(_selftest())
