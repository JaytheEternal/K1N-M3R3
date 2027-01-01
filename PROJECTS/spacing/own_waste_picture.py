# own_waste_picture.py FOLDER OUT.png: the diet maps of own-waste-diets.md, day 16 beside day 32 (bodies, real touch), from the counts own_waste_diets.py wrote to FOLDER.
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
BG, INK, SOFT, LINE = (252, 252, 251), (11, 11, 11), (82, 81, 78), (235, 104, 52)
STEPS = [(238, 244, 251), (205, 226, 251), (134, 182, 239), (57, 135, 229), (24, 79, 149), (13, 54, 107)]   # one blue, light to dark
TOP, C, GAP, X0, Y0 = 4.0, 22, 150, 190, 250                       # % of all at the darkest step; pixels per cell
font = lambda s, b=False: ImageFont.truetype("C:/Windows/Fonts/segoeui%s.ttf" % ("b" if b else ""), s)
P = 40 * C
W, H = X0 + 2 * P + GAP + 60, Y0 + 2 * P + 200 + 250
im = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(im)


def colour(v):
    t = min(v / TOP, 1) ** .5 * (len(STEPS) - 1)
    i = min(int(t), len(STEPS) - 2)
    return tuple(int(a + (b - a) * (t - i)) for a, b in zip(STEPS[i], STEPS[i + 1]))


d.text((X0, 30), "The crowd moved, and the line runs through it", INK, font(52, True))
d.text((X0, 102), "What creatures can take up (not what they ate). Darker = more creatures with that diet.", SOFT, font(32))
for r, (world, name) in enumerate((("mixed", "Mixed world"), ("spec", "Specialist world"))):
    z = np.load("%s/%s.npz" % (sys.argv[1], world))
    for c, (key, day) in enumerate((("start, day 16", "day 16, before bodies"), ("bodies, real touch", "day 32, with bodies"))):
        x, y = X0 + c * (P + GAP), Y0 + r * (P + 200)
        m = z["eat|%s|map" % key].T                                # [waste, plains side]
        m = 100 * m / m.sum()
        for i in range(40):
            for j in range(40):
                if m[i, j] > 0:
                    d.rectangle((x + j * C, y + (39 - i) * C, x + j * C + C - 1, y + (39 - i) * C + C - 1), fill=colour(m[i, j]))
        d.rectangle((x, y, x + P, y + P), outline=(195, 194, 183), width=2)
        for a, b in (((x, y + P * 3 // 4), (x + P // 4, y + P)), ((x + P, y + P * 3 // 4), (x + P * 3 // 4, y + P))):
            d.line((a, b), fill=LINE, width=5)
        d.text((x, y - 54), "%s, %s" % (name, day), INK, font(34, True))
        for v in (0, 25, 50, 75, 100):
            d.text((x - 14, y + P - v * P // 100), "%d %%" % v, SOFT, font(26), anchor="rm")
        d.text((x, y + P + 12), "all from grass", SOFT, font(28))
        d.text((x + P, y + P + 12), "all from plains", SOFT, font(28), anchor="ra")
        d.text((x + P // 2, y + P + 12), "half and half", SOFT, font(28), anchor="ma")
        if c == 0:
            t = Image.new("RGB", (P, 40), BG)
            ImageDraw.Draw(t).text((P // 2, 20), "share of the diet that is waste", SOFT, font(28), anchor="mm")
            im.paste(t.rotate(90, expand=True), (x - 150, y))
y = H - 190
d.line((X0, y + 18, X0 + 60, y + 18), fill=LINE, width=5)
d.text((X0 + 76, y), "The 75 % line. In the corner below it: grass or plains eaters. Just above it, along the side: own-waste eaters.", INK, font(28))
for k in range(200):
    d.rectangle((X0 + 2 * k, y + 62, X0 + 2 * k + 1, y + 92), fill=colour(TOP * k / 199))
d.text((X0, y + 98), "0 %", SOFT, font(26))
d.text((X0 + 400, y + 98), "%g %% or more" % TOP, SOFT, font(26), anchor="ma")
d.text((X0 + 520, y + 62), "of all creatures in one small square (white = nobody)", SOFT, font(28))
im.save(sys.argv[2], optimize=True)
