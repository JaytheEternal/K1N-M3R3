# pictures.py -- two pictures that read well on a phone.
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import rings_lib as r

nbr, cen, area = r.geom()
z = np.load(r.DATA + "/replay/s0157663.npz")
G = r.ground(np.load(r.DATA + "/rings-t0157147.npz")["tmap"])
s = np.array(r.gc.sun_vector(r.P, int(z["t"])), float); s /= np.linalg.norm(s)
look, up = -s, np.array([0, 0, 1.0])
right = np.cross(up, look)
n = 1100
g = np.linspace(-1, 1, n)
X, Y = np.meshgrid(g, g[::-1])
R2 = X ** 2 + Y ** 2
V = X[..., None] * right + Y[..., None] * up + np.sqrt(np.maximum(0, 1 - R2))[..., None] * look
def square(p):
    """the ground square under a direction"""
    F = np.asarray(r.gg.FRAMES, float)
    f = np.argmax(p @ F[:, 0].T, axis=1)
    n0 = (p * F[f, 0]).sum(1)
    k = [np.clip(((np.arctan((p * F[f, i]).sum(1) / n0) + np.pi / 4) / (np.pi / 2) * 200).astype(int), 0, 199) for i in (1, 2)]
    return (f * 200 + k[0]) * 200 + k[1]


assert np.array_equal(square(cen), np.arange(G.size))
sq = square(V.reshape(-1, 3)).reshape(n, n)
out = R2 > 1
tree = z["cover"] & (G < 2)
crowd = np.bincount(z["sq"], minlength=G.size).astype(float)
crowd[G == 2] = 0
for _ in range(2):
    crowd = (2 * crowd + crowd[nbr].sum(1)) / 6
crowd[G == 2] = 0
def base():
    im = np.zeros((n, n, 3)); im[:] = np.array([42, 42, 40]) / 255
    im[G[sq] == 2] = np.array([13, 13, 13]) / 255
    return im
a = base(); a[tree[sq]] = np.array([12, 163, 12]) / 255
b = base(); q = np.clip(crowd[sq] / 4, 0, 1)[..., None] ** .8
b = b * (1 - q) + np.array([1, .82, .35]) * q
for im in (a, b): im[out] = np.array([26, 26, 25]) / 255
font = lambda size, bold=False: ImageFont.truetype("C:/Windows/Fonts/" + ("segoeuib.ttf" if bold else "segoeui.ttf"), size)
img = Image.new("RGB", (1160, 2560), (26, 26, 25))
d = ImageDraw.Draw(img)
for i, (im, t) in enumerate(((a, "The forest that night (green)"), (b, "The creatures on land, same view (gold)"))):
    d.text((40, 24 + i * 1230), t, font=font(48, True), fill=(255, 255, 255))
    img.paste(Image.fromarray((im * 255).astype(np.uint8)), (30, 105 + i * 1230))
d.text((40, 2465), "Night side, day 37. Black patches are the lowlands, left out here.", font=font(34), fill=(195, 194, 183))
img.save("PROJECTS/rings/rings-night.png")

lab = ["On the trees", "1 square away", "2 squares", "3 to 4", "5 to 8", "9 to 14", "15 or more"]
v = [16.98, 30.18, 40.02, 47.98, 51.76, 41.07, 29.08]   # jay.py, second table
img = Image.new("RGB", (1160, 1096), (252, 252, 251))
d = ImageDraw.Draw(img)
d.text((40, 30), "Straying from the trees at night", font=font(54, True), fill=(11, 11, 11))
d.text((40, 105), "Creatures that had been on trees: dead within the next", font=font(36), fill=(82, 81, 78))
d.text((40, 150), "43 steps (14 minutes of a 24-hour day), out of 100", font=font(36), fill=(82, 81, 78))
for i, k in enumerate(v):
    y = 245 + i * 118
    d.text((40, y + 8), lab[i], font=font(40), fill=(11, 11, 11))
    d.rounded_rectangle((350, y, 350 + k * 12, y + 70), 8, fill=(42, 120, 214))
    d.rectangle((350, y, 360, y + 70), fill=(42, 120, 214))
    d.text((370 + k * 12, y + 6), "%.0f" % k, font=font(42, True), fill=(11, 11, 11))
img.save("PROJECTS/rings/rings-stray.png")
