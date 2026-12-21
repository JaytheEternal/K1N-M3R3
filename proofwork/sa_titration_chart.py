"""PIL chart of the Study A titration: mean toxin-write share (w3) and mean tolerance (tau) per hz, by day.
usage: python sa_titration_chart.py TITRATION_DIR OUT_PNG"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "sa"))
from PIL import Image, ImageDraw
import sa_run as S

src, out = sys.argv[1], sys.argv[2]
W, H, PAD = 1200, 520, 60
img = Image.new("RGB", (W, H), (22, 22, 26))
dr = ImageDraw.Draw(img)
cols = {0: (150, 150, 150), 32: (90, 160, 255), 128: (80, 220, 120), 512: (255, 190, 60), 2048: (255, 90, 90)}
panels = [("mean_w3", "toxin-making share of writing (w3)", 0.0, 0.30), ("mean_tau", "mean tolerance (tau, 0-127)", 0.0, 100.0)]
pw = (W - 3 * PAD) // 2
for pi, (key, title, lo, hi) in enumerate(panels):
    x0 = PAD + pi * (pw + PAD); y0, y1 = PAD, H - PAD
    dr.rectangle([x0, y0, x0 + pw, y1], outline=(90, 90, 100))
    dr.text((x0, y0 - 22), title, fill=(230, 230, 230))
    for d in range(5):
        x = x0 + pw * d / 4.0
        dr.text((x - 10, y1 + 6), "day %d" % d, fill=(160, 160, 160))
    for v in (lo, (lo + hi) / 2, hi):
        y = y1 - (v - lo) / (hi - lo) * (y1 - y0)
        dr.text((x0 - 45, y - 6), ("%.2f" % v) if hi < 1 else ("%d" % v), fill=(160, 160, 160))
    for hz in S.HZ_LADDER:
        rows = S.load(os.path.join(src, "OFF_SLOW_s1_hz%d" % hz))
        pts = [(x0 + pw * r["t"] / (4.0 * S.DAY), y1 - (min(max(r[key], lo), hi) - lo) / (hi - lo) * (y1 - y0))
               for r in rows]
        dr.line(pts, fill=cols[hz], width=2)
for i, hz in enumerate(S.HZ_LADDER):
    dr.text((PAD + i * 150, H - 22), "hz %d%s" % (hz, "  (PICK)" if hz == 128 else ""), fill=cols[hz])
img.save(out)
print("wrote", out)
