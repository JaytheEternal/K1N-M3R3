# v1a_cover_diag.py -- spec BV2 v2 V1(a): CS 23 Q3 cover diagnostic on the V9 bank.
# Designs today + H32 L0 R0 J1, group cover only, x cover encodings, on all traces and per habitat.
# Measures per cell: V, L, V/L, M, M/V, split-half (bv2_evo.measure), share of row 4 at +-127.
# Encodings of row 4 (the V9 bank has cover in {0, 118}; MED 0, so the V2 centred level equals the raw level):
#   as-is   = the bank row as calibrated (V2 centred level, MED 0, DIV 69)
#   half    = as-is // 2
#   centred = as-is minus its bank mean (rounded), so the row has mean 0 (open squares read negative)
# Founders: seed 1 (the diagnostic); V1b reruns the unchanged rule on fresh founders (seed 2).
#   cd proofwork/bv2 && python -B ../../PROJECTS/v1a_cover_diag.py --data ../../runs/bv2-v2/sense-v9 --out ../../PROJECTS/BV2-V1a-cover.md
import argparse
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.getcwd())
import bv2_evo as ev  # noqa: E402

DESIGNS = ('today', 'H32 L0 R0 J1')


def encode(a, enc, mean):
    a = a.astype(np.int64)
    if enc == 'half':
        a = a // 2
    elif enc == 'centred':
        a = a - mean
    return np.clip(a, -127, 127).astype(np.int16)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--n', type=int, default=2000)
    ap.add_argument('--m', type=int, default=200)
    ap.add_argument('--kids', type=int, default=20)
    ap.add_argument('--fseed', type=int, default=1)
    a = ap.parse_args()
    tr = np.load(os.path.join(a.data, 'traces.npz'))
    traces0, alive0, hab = tr['rows'], tr['alive'], tr['habitat']
    bank0 = np.load(os.path.join(a.data, 'bank.npz'))['rows']
    mean = int(np.round(bank0[:, 4].astype(np.float64).mean()))
    ds = {d['name']: d for d in ev.build_designs(32)}
    ev.TODAY_MS = ev.measure_today_ms(200)
    lines = ['# BV2 v2 V1a - cover diagnostic (CS 23 Q3) on %s' % a.data, '',
             'n %d, m %d, kids %d, mutation per birth, founder seed %d; cover bank mean %d; read rule (CS 23):'
             ' M/V >= 0.03 when saturation falls -> encoding artefact -> adopt; else keep NO PICK for cover.'
             % (a.n, a.m, a.kids, a.fseed, mean), '',
             '| encoding | habitat | traces | row-4 values | sat +-127 | design | V | L | V/L | M | M/V | split-half |',
             '|---|---|---|---|---|---|---|---|---|---|---|---|']
    t0 = time.time()
    for enc in ('as-is', 'half', 'centred'):
        traces = traces0.copy()
        traces[:, :, 4] = encode(traces0[:, :, 4], enc, mean)
        bank = bank0.copy()
        bank[:, 4] = encode(bank0[:, 4], enc, mean)
        for hsel in ('all', 0, 1, 2):
            keep = np.ones(len(hab), bool) if hsel == 'all' else hab == hsel
            T, A = traces[keep], alive0[keep]
            if int(np.all(A, axis=1).sum()) == 0:
                lines.append('| %s | %s | %d | - | - | - | no complete tracks |' % (enc, hsel, keep.sum()))
                continue
            vals = sorted(set(np.unique(T[:, :, 4]).tolist()))
            sat = float((np.abs(T[:, :, 4][A]) == 127).mean())
            for dn in DESIGNS:
                r = ev.measure(ds[dn], T, A, bank, a.n, a.m, a.kids, ['cover'], 0, 200, 'birth', a.fseed)
                g = r['groups']['cover']
                lines.append('| %s | %s | %d | %s | %.3f | %s | %s | %s | %s | %s | %s | %s |'
                             % (enc, hsel, keep.sum(), vals[:6], sat, dn, ev.fmt(g['V']), ev.fmt(g['L']),
                                ev.fmt(g['VL']), ev.fmt(g['M']), ev.fmt(g['MV']), ev.fmt(g['split'])))
                print(lines[-1], flush=True)
    lines += ['', 'wall %.0f s' % (time.time() - t0)]
    with open(a.out, 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(lines) + '\n')


if __name__ == '__main__':
    main()
