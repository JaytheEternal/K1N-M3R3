# slow_sun.py -- a slow, zoomed cut of a close-up with bonds: sun eaters bright, each body in its own colour, loners white, all others dark.
# Usage: python -B proofwork/slow_sun.py CLOSE.bin OUT.mp4 [fps]
import colorsys
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gpu"))
import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import closeup

SUN, S, PX = (1, 2), 10, 76   # grass and plains eaters; a cut of 10 x 10 squares, 76 pixels each
path, out, fps = sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 8
L, hd = list(closeup.looks(path)), closeup.head(path)
H = np.zeros((24, 24), int)
for t, slot, x, y, cls, bonds in L[::20]:
    b = bonds[np.isin(cls[bonds], SUN).all(1)]   # bonds between two sun eaters
    np.add.at(H, (x[b[:, 0]] // 256, y[b[:, 0]] // 256), 1)
u0, v0 = max(((u, v) for u in range(25 - S) for v in range(25 - S)), key=lambda q: H[q[0]:q[0] + S, q[1]:q[1] + S].sum())
font = ImageFont.load_default(size=18)
W = S * PX
gen = imageio_ffmpeg.write_frames(out, (W, W + 40), fps=fps, codec="libx264", macro_block_size=4, output_params=["-crf", "24"])
gen.send(None)
for t, slot, x, y, cls, bonds in L:
    root = np.arange(slot.size)
    while True:
        new = root.copy()
        np.minimum.at(new, bonds[:, 0], root[bonds[:, 1]])
        np.minimum.at(new, bonds[:, 1], root[bonds[:, 0]])
        if np.array_equal(new, root):
            break
        root = new
    size = np.bincount(root, minlength=slot.size)[root]
    img = Image.new("RGB", (W, W + 40), (12, 14, 16))
    d = ImageDraw.Draw(img)
    P = np.stack([(x / 256.0 - u0) * PX, 40 + (y / 256.0 - v0) * PX], 1)
    sun = np.isin(cls, SUN)

    def colour(i):
        if size[i] == 1:
            return (235, 235, 235)
        h = (int(slot[root[i]]) * 2654435761 % 2 ** 32) / 2 ** 32
        return tuple(int(255 * c) for c in colorsys.hsv_to_rgb(h, 0.85, 1.0))
    for i in np.flatnonzero(~sun):
        d.ellipse((P[i, 0] - 3, P[i, 1] - 3, P[i, 0] + 3, P[i, 1] + 3), fill=(60, 64, 70))
    for i, j in bonds.tolist():
        both = sun[i] or sun[j]
        d.line([tuple(P[i]), tuple(P[j])], fill=colour(i) if both else (60, 64, 70), width=4 if both else 1)
    for i in np.flatnonzero(sun):
        d.ellipse((P[i, 0] - 6, P[i, 1] - 6, P[i, 0] + 6, P[i, 1] + 6), fill=colour(i), outline=(0, 0, 0))
    d.rectangle((0, 0, W, 39), fill=(0, 0, 0))
    d.text((8, 9), "step %d   sun eaters: white = no partner in view, coloured = tied   dark = others" % t, font=font, fill=(230, 230, 235))
    gen.send(np.asarray(img))
gen.close()
img.save(out[:-4] + ".png")
print("cut at", u0, v0, "frames", len(L), "seconds", len(L) / fps, "size", os.path.getsize(out))
