"""Read-only chart: day-8 front check, B share over time (every snap row), FULL panel above MID panel (PIL only).

usage: python -B pz_front_chart.py FRONT_DIR OUT_PNG
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

DAY = 4300
SEEDS = (2, 3, 4)
COLORS = {2: (31, 119, 180), 3: (214, 39, 40), 4: (44, 160, 44)}
PANELS = ((65536, 'poison FULL (65536)'), (4096, 'poison 1/16 (4096) - the standard'))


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


def main(front_dir, out_png):
    W, H = 1400, 1050
    img = Image.new('RGB', (W, H), 'white')
    d = ImageDraw.Draw(img)
    ft, fl, fs = font(30), font(22), font(18)
    d.text((40, 15), 'Day-8 check: share of family B over 8 days (forces off, one line per seed)', fill='black', font=ft)
    L, R = 110, W - 230
    for i, (f16, title) in enumerate(PANELS):
        top = 90 + i * 470
        bot = top + 380
        d.text((L, top - 34), title, fill='black', font=fl)
        d.rectangle((L, top, R, bot), outline=(120, 120, 120))
        for y in (0.0, 0.25, 0.5, 0.75, 1.0):
            yy = bot - y * (bot - top)
            d.line((L, yy, R, yy), fill=(225, 225, 225))
            d.text((L - 60, yy - 11), '%.2f' % y, fill='black', font=fs)
        for x in range(0, 9):
            xx = L + x / 8.0 * (R - L)
            d.line((xx, top, xx, bot), fill=(235, 235, 235))
            d.text((xx - 5, bot + 6), str(x), fill='black', font=fs)
        d.text(((L + R) // 2 - 20, bot + 28), 'day', fill='black', font=fs)
        for s in SEEDS:
            pts = load(os.path.join(front_dir, 'f%d_k0_s%d' % (f16, s)))
            xy = [(L + t / 8.0 * (R - L), bot - b * (bot - top)) for t, b in pts]
            d.line(xy, fill=COLORS[s], width=3)
        for j, s in enumerate(SEEDS):
            y = top + 20 + j * 34
            d.line((R + 25, y + 11, R + 65, y + 11), fill=COLORS[s], width=4)
            d.text((R + 75, y), 'seed %d' % s, fill='black', font=fl)
    d.text((40, H - 40), '1.00 = all family B, 0.00 = all family A. Rows every 1/24 day; the wiggles inside a day follow the sun.',
           fill=(80, 80, 80), font=fs)
    img.save(out_png)
    print('WROTE', out_png)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
