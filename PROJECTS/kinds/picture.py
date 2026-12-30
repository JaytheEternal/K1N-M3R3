# picture.py -- the "everything" creatures of day 37 as three groups, on a map laid out by the time of day. python -B PROJECTS/kinds/picture.py DATA_FOLDER
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "rings"))
import rings_lib as r
from bp_terrain import ways
from clumps import SIDE, cells, clumps, smooth

TRAVEL = (217394, 378260)                          # the two founder families of followed.py
z = np.load(sys.argv[1] + "/diet-N200-t0157147.npz")
share, sq, fam = z["diet"].astype(np.int64), z["sq"], z["fam"]
cell = cells(share)
peak = clumps(smooth(np.bincount(cell, minlength=SIDE ** 3), .03))[cell]
every = ways(share) == 4
ids = [q for q in np.unique(peak[every]) if (every & (peak == q)).sum() >= .1 * every.sum()]
lowmix = peak == max(ids, key=lambda q: z["low"][every & (peak == q)].mean())
assert not (np.isin(fam, TRAVEL) & lowmix & every).any()
groups = [np.isin(fam, TRAVEL), lowmix, ~np.isin(fam, TRAVEL) & ~lowmix]
nbr, cen, area = r.geom()
G = r.ground(np.load(r.DATA + "/rings-t0157147.npz")["tmap"])
lon = np.arctan2(cen[:, 1], cen[:, 0])
hour = ((lon + 2 * np.pi * (int(z["t"]) % 4300) / 4300 + np.pi) % (2 * np.pi)) * 12 / np.pi       # 0 = midnight, 12 = noon
assert abs(hour[np.argmax(r.height(z["t"], cen))] - 12) < .2
W, H, L = 1080, 400, 40
px, py = (hour / 24 * W).astype(int) % W, ((1 - cen[:, 2]) / 2 * H).astype(int).clip(0, H - 1)
# background: nearest square for every pixel, by filling the holes from the left
bg = np.full((H, W), -1)
bg[py, px] = np.arange(G.size)
for _ in range(60):
    hole = bg < 0
    if not hole.any():
        break
    for sh, ax in ((1, 1), (-1, 1), (1, 0), (-1, 0)):
        bg = np.where(bg < 0, np.roll(bg, sh, ax), bg)
night = r.height(z["t"], cen)[bg] < 0
base = np.where((G[bg] == 2)[..., None], [20, 20, 22], [66, 65, 60]) * np.where(night[..., None], .55, 1.)
font = lambda size, bold=False: ImageFont.truetype("C:/Windows/Fonts/" + ("segoeuib.ttf" if bold else "segoeui.ttf"), size)
WHITE, SOFT = (255, 255, 255), (195, 194, 183)
text = [("Sun travellers", "Two families. They eat fresh grass and fresh plains food.", (0xc9, 0x85, 0x00)),
        ("Lowland mixers", "Mostly waste, with some of everything.", (0x39, 0x87, 0xe5)),
        ("Stay-at-homes", "The broad edge of the ordinary grass and plains eaters.", (0xd5, 0x51, 0x81))]
img = Image.new("RGB", (W + 2 * L, 2000), (26, 26, 25))
d = ImageDraw.Draw(img)
d.text((L, 24), "Who is inside \u201ceats everything\u201d?", font=font(58, True), fill=WHITE)
d.text((L, 104), "Day 37 of the big cloud world. Each map is laid out by the time of day.", font=font(33), fill=SOFT)
rng = np.random.default_rng(3)
for i, (g, (name, words, colour)) in enumerate(zip(groups, text)):
    y = 185 + i * 590
    m = np.flatnonzero(g & every)
    d.text((L, y), "%s: %.0f %%" % (name, 100 * m.size / every.sum()), font=font(44, True), fill=WHITE)
    d.text((L, y + 56), words, font=font(33), fill=SOFT)
    im = base.copy()
    s = rng.choice(m, 14000, replace=False)
    for dx in (0, 1):
        for dy in (0, 1):
            im[(py[sq[s]] + dy).clip(0, H - 1), (px[sq[s]] + dx) % W] = np.array(colour)
    img.paste(Image.fromarray(im.astype(np.uint8)), (L, y + 110))
    for h, t in ((0, "midnight"), (6, "sunrise"), (12, "noon"), (18, "sunset"), (24, "midnight")):
        w = d.textlength(t, font=font(28))
        d.text((L + min(max(h / 24 * W - w / 2, 0), W - w), y + 512), t, font=font(28), fill=SOFT)
d.text((L, 1952), "14,000 dots in each map. Black ground = lowlands, dim = night.", font=font(29), fill=SOFT)
img.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), "kinds.png"))
print([int((g & every).sum()) for g in groups], int(every.sum()))
