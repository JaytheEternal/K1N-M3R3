"""Read-only chart: 2x2 poison grid, B share over time, one line per seed (PIL only).

usage: python -B pz_grid_chart.py GRID_DIR OUT_PNG
"""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

DAY = 4300
SEEDS = (2, 3, 4)
COLORS = {2: (31, 119, 180), 3: (214, 39, 40), 4: (44, 160, 44)}


def load(folder):
    with open(os.path.join(folder, 'snap.csv')) as fh:
        lines = fh.read().strip().split('\n')
    head = lines[0].split(',')
    out = []
    for ln in lines[1:]:
        r = dict(zip(head, ln.split(',')))
        na, nb = int(r['nA']), int(r['nB'])
        if na + nb:
            out.append((int(r['t']) / DAY, nb / (na + nb)))
    return out


def font(size):
    for f in ('C:/Windows/Fonts/segoeui.ttf', 'C:/Windows/Fonts/arial.ttf'):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def main(grid_dir, out_png):
    rep = json.load(open(os.path.join(grid_dir, 'report.json')))
    fmid = max(v['f16'] for k, v in rep.items() if k != 'predictions')
    W, H = 1400, 1000
    img = Image.new('RGB', (W, H), 'white')
    d = ImageDraw.Draw(img)
    big, mid, small = font(30), font(22), font(17)
    d.text((40, 15), 'Poison 2x2: share of type B over 4 days (seeds 2, 3, 4)', fill='black', font=big)
    pw, ph = 600, 380
    origins = {(0, 0): (110, 110), (0, 1024): (760, 110), (fmid, 0): (110, 560), (fmid, 1024): (760, 560)}
    titles = {0: 'poison OFF', fmid: 'poison 1/%d' % (65536 // fmid)}
    ktitle = {0: 'forces OFF', 1024: 'forces ON (k 1024)'}
    for (f, k), (x0, y0) in origins.items():
        d.rectangle([x0, y0, x0 + pw, y0 + ph], outline='black', width=2)
        d.text((x0, y0 - 32), '%s  |  %s' % (titles[f], ktitle[k]), fill='black', font=mid)
        for frac in (0.0, 0.25, 0.5, 0.75, 1.0):
            y = y0 + ph - frac * ph
            d.line([x0, y, x0 + pw, y], fill=(225, 225, 225) if frac != 0.5 else (150, 150, 150), width=1)
            d.text((x0 - 48, y - 10), '%.2f' % frac, fill='black', font=small)
        for day in range(5):
            x = x0 + day / 4 * pw
            d.text((x - 5, y0 + ph + 6), str(day), fill='black', font=small)
        for s in SEEDS:
            key = 'f%d_k%d_s%d' % (f, k, s)
            pts = load(os.path.join(grid_dir, key))
            xy = [(x0 + min(t, 4) / 4 * pw, y0 + ph - b * ph) for t, b in pts]
            if len(xy) > 1:
                d.line(xy, fill=COLORS[s], width=3)
            fx = rep[key]['fixation_day']
            if fx is not None:
                x = x0 + min(fx, 4) / 4 * pw
                d.line([x, y0, x, y0 + ph], fill=COLORS[s], width=1)
                d.text((x + 3, y0 + 4 + 20 * SEEDS.index(s)), 'takeover d%.2f' % fx, fill=COLORS[s], font=small)
    d.text((W // 2 - 30, H - 40), 'sim day', fill='black', font=mid)
    lx = 1000
    for s in SEEDS:
        d.line([lx, 40, lx + 40, 40], fill=COLORS[s], width=4)
        d.text((lx + 48, 28), 'seed %d' % s, fill='black', font=small)
        lx += 120
    img.save(out_png)
    print('wrote', out_png)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
