# v10_reencode.py -- spec BV2 v2 V10 (Owner 12/18, consult 20): copy a sense bank with row 4 (cover) centred on its
# bank mean: row 4 = clip(cover - MEAN, -127, 127), MEAN = round(bank mean of row 4). Rows 1-3, 5-19 untouched.
# Same encode() as PROJECTS/v1a_cover_diag.py ('centred'). Writes traces.npz + bank.npz (all other keys kept).
#   python -B PROJECTS/v10_reencode.py --src runs/bv2-v2/sense-v9 --dst runs/bv2-v2/sense-v9-c19
import argparse
import os

import numpy as np


def centre(a, mean):
    return np.clip(a.astype(np.int64) - mean, -127, 127).astype(a.dtype)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', required=True)
    ap.add_argument('--dst', required=True)
    a = ap.parse_args()
    os.makedirs(a.dst, exist_ok=True)
    b = dict(np.load(os.path.join(a.src, 'bank.npz')))
    t = dict(np.load(os.path.join(a.src, 'traces.npz')))
    mean = int(np.round(b['rows'][:, 4].astype(np.float64).mean()))
    before = sorted(set(np.unique(b['rows'][:, 4]).tolist()))
    b['rows'] = b['rows'].copy()
    b['rows'][:, 4] = centre(b['rows'][:, 4], mean)
    t['rows'] = t['rows'].copy()
    t['rows'][:, :, 4] = centre(t['rows'][:, :, 4], mean)
    np.savez(os.path.join(a.dst, 'bank.npz'), **b)
    np.savez(os.path.join(a.dst, 'traces.npz'), **t)
    with open(os.path.join(a.dst, 'source.txt'), 'w', encoding='utf-8') as fh:
        fh.write('V10 re-encode of %s: row 4 = clip(cover - %d, -127, 127)\n' % (a.src, mean))
    print('MEAN', mean, 'bank row4 before', before, 'after', sorted(set(np.unique(b['rows'][:, 4]).tolist())),
          'traces row4 after', sorted(set(np.unique(t['rows'][:, :, 4]).tolist())),
          'bank mean after %.3f' % b['rows'][:, 4].astype(np.float64).mean())


if __name__ == '__main__':
    main()
