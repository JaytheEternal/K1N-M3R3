# Join two creature sprites with a bond sprite, using only the socket formula (as a viewer would). Needs numpy, Pillow.
import numpy as np
from PIL import Image

D = __file__.replace("\\", "/").rsplit("/", 1)[0] + "/"
PX = 1024 / 4.5          # pixels per unit, fixed for all sprites
GAP = 0.5                # as in bond.pipe
LOBES = [3, 2, 5, 4]


def face(size, guild, a):
    """Distance from body centre to the mating face of the socket at angle a (degrees)."""
    t = np.radians(a)
    R = 0.65 + 0.55 * size
    return R * (1 + 0.045 * np.cos(LOBES[guild] * t) + 0.02 * np.sin(2 * t + np.radians(40))) + 0.11


def turned(name, deg):
    im = Image.open(D + name).convert("RGB")
    return np.asarray(im.rotate(deg, Image.BICUBIC), np.float32) / 255     # + = counterclockwise


def put(canvas, img, cx, cy):
    """Screen blend: light adds up, as on a black darkfield background."""
    x, y = int(round(cx)) - 512, int(round(cy)) - 512
    H, W = canvas.shape[:2]
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + 1024, W), min(y + 1024, H)
    part = canvas[y0:y1, x0:x1]
    part[:] = 1 - (1 - part) * (1 - img[y0 - y:y1 - y, x0 - x:x1 - x])


a_sock, b_sock = 30, 330                     # green's socket 5, purple's socket 2
fa, fb = face(0.55, 0, a_sock) * PX, face(0.2, 3, b_sock) * PX
A = turned("sprite-food.png", -a_sock)       # socket now points right
B = turned("sprite-partner.png", 180 - b_sock)   # socket now points left
W, H = 1600, 1024
xa = (W - (fa + GAP * PX + fb)) / 2
xb = xa + fa + GAP * PX + fb
out = np.zeros((H, W, 3), np.float32)
put(out, A, xa, H / 2)
put(out, B, xb, H / 2)
put(out, turned("bond.png", 0), xa + fa + GAP * PX / 2, H / 2)
Image.fromarray((out * 255).round().astype(np.uint8)).save(D + "pair.png")

# Alignment, measured in the sprites: where the socket really ends along the bond line, and its sideways offset.
for n, img, f, sgn in (("green", A, fa, 1), ("purple", B, fb, -1)):
    m = img.max(2) > 0.35
    band = m[506:518] if sgn > 0 else m[506:518, ::-1]
    end = np.where(band.any(0))[0].max() + 1 - 512
    col = int(512 + sgn * (f - 4))
    rows = np.where(m[490 - 20:534 + 20, col])[0] + 470
    print("%s: socket ends %d px out, formula %.1f; sideways offset %.1f px" % (n, end, f, (rows.min() + rows.max() + 1) / 2 - 512))
