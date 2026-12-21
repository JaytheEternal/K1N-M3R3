"""Study A main grid: maker share (solid) and tolerant share (dashed) over time, mean of seeds. PIL only.
usage: python sa_main_chart.py MAIN_DIR OUT_PNG"""
import csv, glob, os, sys
from PIL import Image, ImageDraw

main, out = sys.argv[1], sys.argv[2]
ARMS = {'OFF': (220, 80, 60), 'ON': (60, 120, 220), 'SCR': (150, 90, 200), 'CTRL': (110, 110, 110)}
W, H, PAD = 560, 330, 50
img = Image.new('RGB', (2 * W, H + 60), 'white')
d = ImageDraw.Draw(img)

def series(arm, speed):
    runs = []
    for f in glob.glob(os.path.join(main, f'{arm}_{speed}_s*_hz128', 'snap.csv')):
        rows = list(csv.DictReader(open(f)))
        runs.append([(float(r['t']), (int(r['nM']) + int(r['nX'])) / max(1, int(r['n_alive'])),
                      (int(r['nM']) + int(r['nR'])) / max(1, int(r['n_alive']))) for r in rows])
    n = min(len(r) for r in runs)
    return [(runs[0][i][0], sum(r[i][1] for r in runs) / len(runs), sum(r[i][2] for r in runs) / len(runs))
            for i in range(n)]

for k, speed in enumerate(['SLOW', 'FAST']):
    x0 = k * W
    d.text((x0 + PAD, 10), f'{speed}: maker share (solid), tolerant share (dashed); mean of 3 seeds', fill='black')
    d.rectangle([x0 + PAD, 30, x0 + W - 10, H], outline='black')
    for y in (0.25, 0.5, 0.75):
        yy = H - y * (H - 30)
        d.line([x0 + PAD, yy, x0 + W - 10, yy], fill=(225, 225, 225))
        d.text((x0 + 18, yy - 6), f'{y:.2f}', fill='black')
    allp = {a: series(a, speed) for a in ARMS}
    tmax = max(p[-1][0] for p in allp.values())
    sx = lambda t: x0 + PAD + t / tmax * (W - 10 - PAD)
    sy = lambda v: H - v * (H - 30)
    for a, col in ARMS.items():
        p = allp[a]
        d.line([(sx(t), sy(m)) for t, m, _ in p], fill=col, width=3)
        for i in range(0, len(p) - 1, 2):
            d.line([(sx(p[i][0]), sy(p[i][2])), (sx(p[i + 1][0]), sy(p[i + 1][2]))], fill=col, width=1)
    d.text((x0 + PAD, H + 6), 'day 0', fill='black'); d.text((x0 + W - 50, H + 6), 'day 16', fill='black')
for i, (a, col) in enumerate(ARMS.items()):
    d.rectangle([PAD + i * 110, H + 32, PAD + i * 110 + 14, H + 44], fill=col)
    d.text((PAD + i * 110 + 20, H + 32), a, fill='black')
img.save(out)
print('saved', out)
