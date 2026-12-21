"""Pictures for phase CT (snapshots/13): SVG charts from runs/ CSVs + land-rush maps (a short GPU re-run of ct_f5_s1).
Palette: dataviz reference, dark surface, validated (blue #338ced = followers / 10 %, orange #e76624 = wanderers / 50 %,
aqua #00a888 = 90 %).  python -B proofwork/ct_pictures.py"""
import csv
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
OUT = os.path.join(ROOT, "snapshots", "13_2026-12-13_competition-test")
BG, INK, INK2, GRID = "#191919", "#efefef", "#9c9c9c", "#383838"
C = ["#338ced", "#e76624", "#00a888"]


def rd(name, f):
    with open(os.path.join(ROOT, "runs", name, f)) as fh:
        return list(csv.DictReader(fh))


def svg_chart(path, title, sub, series, xlog, xr, yr, xticks, yticks, xlab, ylab, w=900, h=520):
    L, R, T, B = 80, 150, 80, 70
    pw, ph = w - L - R, h - T - B
    fx = (lambda x: L + pw * (math.log10(x) - math.log10(xr[0])) / (math.log10(xr[1]) - math.log10(xr[0]))) if xlog \
        else (lambda x: L + pw * (x - xr[0]) / (xr[1] - xr[0]))
    fy = lambda y: T + ph * (1 - (y - yr[0]) / (yr[1] - yr[0]))  # noqa: E731
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
         f'font-family="Segoe UI, Arial, sans-serif"><rect width="100%" height="100%" fill="{BG}"/>',
         f'<text x="{L}" y="34" fill="{INK}" font-size="20" font-weight="600">{title}</text>',
         f'<text x="{L}" y="58" fill="{INK2}" font-size="13">{sub}</text>']
    for v, lab in yticks:
        o.append(f'<line x1="{L}" x2="{L + pw}" y1="{fy(v):.1f}" y2="{fy(v):.1f}" stroke="{GRID}" stroke-width="1"/>'
                 f'<text x="{L - 8}" y="{fy(v) + 4:.1f}" fill="{INK2}" font-size="12" text-anchor="end">{lab}</text>')
    for v, lab in xticks:
        o.append(f'<text x="{fx(v):.1f}" y="{T + ph + 20}" fill="{INK2}" font-size="12" text-anchor="middle">{lab}</text>')
    o.append(f'<text x="{L + pw / 2}" y="{h - 18}" fill="{INK2}" font-size="13" text-anchor="middle">{xlab}</text>')
    o.append(f'<text x="18" y="{T + ph / 2}" fill="{INK2}" font-size="13" text-anchor="middle" '
             f'transform="rotate(-90 18 {T + ph / 2})">{ylab}</text>')
    for s in series:
        pts = " ".join(f"{fx(x):.1f},{fy(y):.1f}" for x, y in s["pts"])
        dash = ' stroke-dasharray="6 4"' if s.get("dash") else ""
        if s.get("line", True):
            o.append(f'<polyline points="{pts}" fill="none" stroke="{s["c"]}" stroke-width="2"{dash}/>')
        for x, y in s["pts"] if s.get("dots") else []:
            o.append(f'<circle cx="{fx(x):.1f}" cy="{fy(y):.1f}" r="5" fill="{s["c"]}" stroke="{BG}" stroke-width="2"/>')
        if s.get("label"):
            x, y = s["pts"][-1]
            o.append(f'<text x="{fx(x) + 10:.1f}" y="{fy(y) + 4 + s.get("dy", 0):.1f}" fill="{INK}" font-size="13">'
                     f'{s["label"]}</text>')
    o.append("</svg>")
    open(path, "w", encoding="utf-8").write("\n".join(o))


# 1. followers' share over time (log time axis: the land rush and the year on one chart)
ser = []
for k, f in enumerate((1, 5, 9)):
    for s in (1, 2):
        e, d = rd(f"ct_f{f}_s{s}", "early.csv"), rd(f"ct_f{f}_s{s}", "days.csv")
        pts = [(1, f * 10.0)] + [(int(r["t"]), 100 * int(r["followers"]) / int(r["n_alive"])) for r in e] \
            + [(int(r["t"]), 100 * int(r["followers"]) / int(r["n_alive"])) for r in d[1:]]
        ser.append(dict(pts=pts, c=C[k], dash=(s == 2), label=(f"start {f * 10} %" if s == 1 else None),
                        dy={1: 14, 5: 2, 9: -10}[f]))
svg_chart(os.path.join(OUT, "share_over_time.svg"),
          "Food-smell followers take over from every starting share",
          "Followers' share of the living. No-brain world, 1,000 founder families, smell 0.5. Solid = seed 1, dashed = seed 2.",
          ser, True, (1, 51600), (0, 100),
          [(1, "start"), (10, "10"), (100, "100"), (1000, "1,000"), (4300, "1 day"), (51600, "1 year")],
          [(0, "0 %"), (25, "25 %"), (50, "50 %"), (75, "75 %"), (100, "100 %")], "steps (log scale)", "followers' share")

# 3. smell strength: population change vs smell 0 (per seed dots + mean line)
gains = (0, 10, 25, 50)
pop, cost, dec = {}, {}, {}
for g in gains:
    for s in (1, 2, 3):
        d = rd(f"tg{g}_s{s}", "days.csv")[5:]
        cs = sum(int(r["creature_steps"]) for r in d)
        pop[g, s] = cs
        cost[g, s] = sum(int(r["metabolism_out"]) for r in d) / cs
        dec[g, s] = sum(int(r["decay_out"]) for r in d)
rel = lambda m, g, s: 100 * (m[g, s] / m[0, s] - 1)  # noqa: E731
mean = lambda m, g: sum(rel(m, g, s) for s in (1, 2, 3)) / 3  # noqa: E731
svg_chart(os.path.join(OUT, "smell_strength.svg"),
          "Stronger food smell = fewer creatures, because moving costs more",
          "Change vs smell off, days 6-12, mean of 3 seeds. Wasted food (decay) FALLS: -0.7 / -2.3 / -9.8 %, so it is not the cause.",
          [dict(pts=[(g / 100, mean(pop, g)) for g in gains], c=C[1], dots=True, label="population"),
           dict(pts=[(g / 100, mean(cost, g)) for g in gains], c=C[0], dots=True, label="cost per creature")],
          False, (0, 0.5), (-1.0, 1.0),
          [(0, "0 (off)"), (0.1, "0.1"), (0.25, "0.25"), (0.5, "0.5 (default)")],
          [(1.0, "+1 %"), (0.5, "+0.5 %"), (0, "0 %"), (-0.5, "-0.5 %"), (-1.0, "-1 %")], "food-smell strength (taxis gain)",
          "change vs smell off")
print("charts ok", {g: (round(mean(pop, g), 3), round(mean(cost, g), 3), round(mean(dec, g), 2)) for g in gains})

# 2. land-rush maps: re-run ct_f5_s1 (deterministic) and draw the 6 cube faces, each square = follower / wanderer mix
sys.path.insert(0, os.path.join(ROOT, "gpu"))
import globe_cpu as gc   # noqa: E402
import globe_gpu         # noqa: E402
p = gc.GlobeParams(N=128, F=4, n0=1000, capacity=450000, seed=1, sun_total=6000.0, brains=0, taxis_gain=0.5)
w = globe_gpu.GpuGlobe(p)
w.set_follow(5)
fol_rgb, wan_rgb = np.array([0x33, 0x8c, 0xed]), np.array([0xe7, 0x66, 0x24])
font = ImageFont.load_default()
for stop in (60, 200, 1000):
    while w.t < stop:
        w.step()
    P = w.get_parts()
    a = P[gc.ROW_ALIVE] == 1
    fol = (w.family()[a] % 10) < 5
    sq = P[gc.ROW_FACE, a].astype(np.int64) * p.N * p.N + (P[gc.ROW_PU, a].astype(np.int64) >> 16) * p.N \
        + (P[gc.ROW_PV, a].astype(np.int64) >> 16)
    nf = np.bincount(sq[fol], minlength=p.S)
    nw = np.bincount(sq[~fol], minlength=p.S)
    n = nf + nw
    frac = np.where(n > 0, nf / np.maximum(n, 1), 0)
    bright = np.clip(np.sqrt(n / 12.0), 0, 1)
    rgb = (frac[:, None] * fol_rgb + (1 - frac[:, None]) * wan_rgb) * bright[:, None] + 25 * (1 - bright[:, None])
    img = rgb.reshape(6, p.N, p.N, 3).astype(np.uint8)
    sc, gap = 3, 6
    W, H = 3 * p.N * sc + 4 * gap, 2 * p.N * sc + 3 * gap + 40
    canvas = Image.new("RGB", (W, H), (25, 25, 25))
    for f in range(6):
        tile = Image.fromarray(img[f]).resize((p.N * sc, p.N * sc), Image.NEAREST)
        canvas.paste(tile, (gap + (f % 3) * (p.N * sc + gap), 40 + gap + (f // 3) * (p.N * sc + gap)))
    dr = ImageDraw.Draw(canvas)
    share = 100 * fol.sum() / max(1, a.sum())
    dr.text((gap, 8), f"step {w.t}: {int(a.sum()):,} alive, followers {share:.1f} % (started 50 %).  BLUE = followers, "
            f"ORANGE = wanderers, brightness = crowding. 6 cube faces side by side.", fill=(239, 239, 239), font=font)
    canvas.save(os.path.join(OUT, f"land_rush_step{w.t:04d}.png"))
    print("map", w.t, int(a.sum()), round(share, 1))
