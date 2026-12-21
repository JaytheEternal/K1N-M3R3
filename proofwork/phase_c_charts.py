"""Phase C / C2 charts for runs/IMPACT-STUDY-S1.md (Claude, 12/13). Plain SVG, no extra packages.
Reads only small files: runs/cr_*/eaten.csv and the P1 table in proofwork/phase-C-analysis.md.
Palette = dataviz reference slots 1-3 (validated all-pairs, light): contrast WARN -> every dot/line is direct-labelled
and the write-up carries the tables. Shapes (circle / square / triangle) are a second encoding besides colour.
Usage (repo root): python -B proofwork/phase_c_charts.py  -> writes 4 SVGs into runs/impact_s1_charts/"""
import csv
import os
import re
import statistics as stx

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
OUT = os.path.join(ROOT, 'runs', 'impact_s1_charts')
ARMS = (('S1-H64', 's1_h64', '#257de0', 'circle'), ('S1-H96', 's1_h96', '#f47230', 'square'),
        ('S0-H64', 's0_h64', '#00b894', 'triangle'))
SEEDS = (1, 2, 3)
DAY = 4300
SETTLED = 10000
TXT, TXT2, GRID = '#191919', '#666666', '#e6e6e6'
FONT = 'font-family="Segoe UI, Helvetica, Arial, sans-serif"'


def eaten_rows(arm_key, seed):
    path = os.path.join(ROOT, 'runs', f'cr_{arm_key}_s{seed}', 'eaten.csv')
    with open(path, newline='') as f:
        return [(int(r['t']), int(r['n_alive']), int(r['steps']), int(r['eaten_q'])) for r in csv.DictReader(f)]


def per_creature_day(t, n, steps, q):
    """Same formula as phase_c_analyze.eaten_summary: food units (quanta / 2**20) per creature per day."""
    return q / 2 ** 20 / max(1, n) * DAY / steps


def settled_mean(rows):
    return stx.mean(per_creature_day(*r) for r in rows if r[0] >= SETTLED)


def daily(rows):
    days = {}
    for r in rows:
        days.setdefault((r[0] - 1) // DAY + 1, []).append(per_creature_day(*r))
    return {d: stx.mean(v) for d, v in sorted(days.items())}


def p1_year_end():
    """{(arm, seed): (u%, v%)} at day 12, parsed from the P1 per-seed table."""
    out = {}
    pat = re.compile(r'^\| (S[01]-H\d+) \| (\d) \| 12 \| ([\d.]+)% \| ([\d.]+)% \|')
    with open(os.path.join(ROOT, 'proofwork', 'phase-C-analysis.md'), encoding='utf-8-sig') as f:
        for line in f:
            m = pat.match(line)
            if m:
                out[(m.group(1), int(m.group(2)))] = (float(m.group(3)), float(m.group(4)))
    return out


def marker(shape, x, y, color, r=5):
    ring = 'stroke="#ffffff" stroke-width="2"'
    if shape == 'circle':
        return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{color}" {ring}/>'
    if shape == 'square':
        return f'<rect x="{x - r:.1f}" y="{y - r:.1f}" width="{2 * r}" height="{2 * r}" rx="1.5" fill="{color}" {ring}/>'
    h = r * 1.25
    return (f'<polygon points="{x:.1f},{y - h:.1f} {x + h:.1f},{y + h * 0.8:.1f} {x - h:.1f},{y + h * 0.8:.1f}" '
            f'fill="{color}" {ring}/>')


def text(x, y, s, size=12, color=TXT2, anchor='start', weight='normal'):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{color}" text-anchor="{anchor}" '
            f'font-weight="{weight}" {FONT}>{s}</text>')


def frame(w, h, title, sub, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
            f'<rect width="{w}" height="{h}" fill="#ffffff"/>' + text(20, 28, title, 16, TXT, weight='600')
            + text(20, 48, sub, 12) + ''.join(body) + '</svg>')


def y_axis(x0, x1, ymap, ticks, fmt):
    out = []
    for v in ticks:
        y = ymap(v)
        out.append(f'<line x1="{x0}" y1="{y:.1f}" x2="{x1}" y2="{y:.1f}" stroke="{GRID}" stroke-width="1"/>')
        out.append(text(x0 - 8, y + 4, fmt(v), 11, anchor='end'))
    return out


def legend(x, y):
    out = []
    for label, _, color, shape in ARMS:
        out.append(marker(shape, x + 6, y - 4, color, 5))
        out.append(text(x + 16, y, label, 12, TXT))
        x += 92
    return out


def strip(values, title, sub, ylo, yhi, step, fmt, fname, ref=None, ref_label=''):
    """values: {arm label: [(seed, value)]}; one column per arm, a dot per seed, a short mean line."""
    w, h, left, top, bottom = 620, 380, 80, 90, 320
    ymap = lambda v: bottom - (v - ylo) / (yhi - ylo) * (bottom - top)
    ticks = [ylo + i * step for i in range(int(round((yhi - ylo) / step)) + 1)]
    body = y_axis(left, w - 30, ymap, ticks, fmt) + legend(left, 74)
    if ref is not None:
        y = ymap(ref)
        body.append(f'<line x1="{left}" y1="{y:.1f}" x2="{w - 30}" y2="{y:.1f}" stroke="{TXT2}" '
                    f'stroke-width="1" stroke-dasharray="4 4"/>')
        body.append(text(w - 30, y - 6, ref_label, 11, anchor='end'))
    col = (w - 30 - left) / len(ARMS)
    for i, (label, _, color, shape) in enumerate(ARMS):
        cx = left + col * (i + 0.5)
        vals = values.get(label, [])
        if vals:
            m = stx.mean(v for _, v in vals)
            body.append(f'<line x1="{cx - 34:.1f}" y1="{ymap(m):.1f}" x2="{cx + 34:.1f}" y2="{ymap(m):.1f}" '
                        f'stroke="{TXT}" stroke-width="2" stroke-linecap="round"/>')
            body.append(text(cx - 40, ymap(m) + 4, 'mean ' + fmt(m), 11, TXT, anchor='end'))
        for seed, v in vals:
            x = cx + (seed - 2) * 12
            body.append(marker(shape, x, ymap(v), color, 6))
            body.append(text(x + 10, ymap(v) + 4, f's{seed}', 10))
        body.append(text(cx, bottom + 22, label, 12, TXT, anchor='middle', weight='600'))
    svg = frame(w, h, title, sub, body)
    with open(os.path.join(OUT, fname), 'w', encoding='utf-8') as f:
        f.write(svg)


def lines(series, fname):
    """series: {arm label: {day: value}} (mean over seeds) -> one line per arm across the year."""
    w, h, left, top, bottom, right = 680, 380, 70, 90, 320, 590
    allv = [v for d in series.values() for v in d.values()]
    ylo, yhi = 10 * (min(allv) // 10), 10 * (max(allv) // 10 + 1)
    days = sorted({d for s in series.values() for d in s})
    xmap = lambda d: left + (d - days[0]) / (days[-1] - days[0]) * (right - left)
    ymap = lambda v: bottom - (v - ylo) / (yhi - ylo) * (bottom - top)
    body = y_axis(left, right, ymap, range(int(ylo), int(yhi) + 1, 10), lambda v: f'{v:.0f}') + legend(left, 74)
    for d in days:
        body.append(text(xmap(d), bottom + 18, str(d), 11, anchor='middle'))
    body.append(text((left + right) / 2, bottom + 38, 'sim day (12 days = 1 year; days 1-2 = growth from 5 founders)',
                     11, anchor='middle'))
    ends = []
    for label, _, color, shape in ARMS:
        s = series[label]
        pts = ' '.join(f'{xmap(d):.1f},{ymap(v):.1f}' for d, v in s.items())
        body.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2" '
                    f'stroke-linejoin="round" stroke-linecap="round"/>')
        body += [marker(shape, xmap(d), ymap(v), color, 4) for d, v in s.items()]
        ends.append([ymap(s[days[-1]]), label])
    ends.sort()
    for i in range(1, len(ends)):   # keep end labels at least 14 px apart
        ends[i][0] = max(ends[i][0], ends[i - 1][0] + 14)
    for y, label in ends:
        body.append(text(right + 10, y + 4, label, 11, TXT))
    svg = frame(w, h, 'Food eaten per creature per day, through the year',
                'mean of seeds 1-3 per arm (re-run cr_*, eaten.csv); all arms brain_gain 90', body)
    with open(os.path.join(OUT, fname), 'w', encoding='utf-8') as f:
        f.write(svg)


def main():
    os.makedirs(OUT, exist_ok=True)
    food, day_series = {}, {}
    for label, key, _, _ in ARMS:
        per_day = []
        for s in SEEDS:
            rows = eaten_rows(key, s)
            food.setdefault(label, []).append((s, settled_mean(rows)))
            per_day.append(daily(rows))
        day_series[label] = {d: stx.mean(p[d] for p in per_day) for d in per_day[0]}
    lo = 5 * (min(v for x in food.values() for _, v in x) // 5)
    hi = 5 * (max(v for x in food.values() for _, v in x) // 5 + 1)
    strip(food, 'Food eaten per creature per day (after step 10,000)',
          'one dot per seed (s1-s3), line = arm mean; food units = quanta / 2^20; all arms brain_gain 90',
          lo, hi, 5, lambda v: f'{v:.1f}' if v % 1 else f'{v:.0f}', 'food_eaten_by_arm.svg')
    lines(day_series, 'food_eaten_by_day.svg')
    p1 = p1_year_end()
    for axis, idx in (('u', 0), ('v', 1)):
        vals = {label: [(s, p1[(label, s)][idx]) for s in SEEDS if (label, s) in p1] for label, *_ in ARMS}
        strip(vals, f'Does the push follow the food slope? ({axis} axis, year end = day 12)',
              'share of creatures (non-zero sense) whose output has the same sign as the slope; 50% = no link',
              40, 62, 2, lambda v: f'{v:.0f}%', f'p1_agreement_{axis}.svg', ref=50, ref_label='50% = chance')
    for label, v in food.items():
        print(label, ' '.join(f's{s} {x:.3f}' for s, x in v), 'mean %.3f' % stx.mean(x for _, x in v))
    print('wrote', OUT)


if __name__ == '__main__':
    main()
