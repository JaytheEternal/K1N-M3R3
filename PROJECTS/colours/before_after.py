"""before_after.py FILM.bin CLOSE.bin OUT.png -- today's colours beside the new ones, in ordinary and in red-blind sight.
Films keep their colours in the file, so the same recorded moment is drawn twice. No graphics card."""
import copy
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "gpu"))
import closeup
import film

OLD = [[255, 45, 45], [70, 255, 40], [255, 225, 0], [255, 60, 235], [0, 235, 255]]
NEW = [[255, 45, 45], [60, 110, 255], [255, 225, 0], [240, 120, 180], [0, 235, 255]]
RED_BLIND = np.array([[.152286, 1.052583, -.204868], [.114503, .786281, .099216], [-.003882, -.048116, 1.051998]])   # Machado 2009, full


def red_blind(img):
    c = np.asarray(img.convert("RGB"), float) / 255
    c = np.clip(np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4) @ RED_BLIND.T, 0, 1)
    return Image.fromarray((255 * np.where(c <= .0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - .055)).round().astype(np.uint8))


def drawn(mod, path, colors, **kw):
    hd, look = copy.deepcopy(mod.head(path)), list(mod.looks(path))
    hd["colors"] = colors
    return mod.picture(*look[len(look) // 2], hd, **kw)


def main(far, close, out):
    w = 760
    fit = lambda im: im.convert("RGB").resize((w, im.height * w // im.width), Image.LANCZOS)
    a = [fit(drawn(film, far, c, W=1520)) for c in (OLD, NEW)]
    b = [fit(drawn(closeup, close, c)) for c in (OLD, NEW)]
    rows = [("ordinary sight", a), ("ordinary sight, close up", b), ("the same, as a red-blind viewer sees it", [red_blind(i) for i in b])]
    font = ImageFont.truetype("arial.ttf", 22)
    sheet = Image.new("RGB", (2 * w + 30, sum(r[0].height + 40 for _, r in rows) + 10), (20, 20, 22))
    pen, y = ImageDraw.Draw(sheet), 6
    for text, pair in rows:
        for k, im in enumerate(pair):
            pen.text((10 + k * (w + 10), y + 4), ("BEFORE, " if k == 0 else "AFTER, ") + text, fill=(235, 235, 235), font=font)
            sheet.paste(im, (10 + k * (w + 10), y + 34))
        y += pair[0].height + 40
    sheet.save(out)


if __name__ == "__main__":
    main(*sys.argv[1:4])
