# globe_colors.py -- colour mapping for the Kinmere globe.
# numpy + math only (no PIL) so a future live viewer can call this every frame.

import math

import numpy as np

# parts row indices (mirror globe_cpu; kept local so this module stays light).
_ROW_E = 4          # energy
_ROW_ALIVE = 5      # alive flag
_ROW_A = 7          # first diet-gene (affinity) row; there are F of them

LEGEND = [("night", (12, 16, 40)),
          ("day", (52, 56, 68)),
          ("food", (0, 190, 40)),
          ("detritus", (170, 90, 20)),
          ("chemicals", (20, 40, 190)),
          ("creature hue = diet genes (relative), brightness = energy", (255, 255, 255))]


def _stretch(x, pct):
    """0..1 ramp of x between its 1st and pct percentiles."""
    x = np.asarray(x, np.float64)
    p1 = np.percentile(x, 1.0)
    pP = np.percentile(x, pct)
    if pP <= p1:
        return np.zeros_like(x)
    return np.clip((x - p1) / (pP - p1), 0.0, 1.0)


def square_rgb(field, geom, sun_dir, pct=99.5):
    """(S, 3) uint8 background per square: night navy -> soft day, tinted by
    per-area food / detritus / chemicals stretched over the 1..pct range."""
    field = np.asarray(field)
    F, S = field.shape
    nq = np.asarray(geom["nq"], np.float64).reshape(-1, 3) / 32768.0
    sd = np.asarray(sun_dir, np.float64).ravel()
    sd /= np.linalg.norm(sd)
    s = np.clip(nq @ sd, 0.0, 1.0)
    img = np.array([12.0, 16.0, 40.0]) + s[:, None] * np.array([40.0, 40.0, 28.0])
    aq = np.asarray(geom["aq"], np.float64)
    food = _stretch(field[0].astype(np.float64) / aq, pct)
    img += food[:, None] * np.array([0.0, 190.0, 40.0])
    det = _stretch(field[1].astype(np.float64) / aq, pct)
    img += det[:, None] * np.array([170.0, 90.0, 20.0])
    if F > 2:
        chem = _stretch(field[2:].astype(np.float64).sum(0) / aq, pct)
        img += chem[:, None] * np.array([20.0, 40.0, 190.0])
    return np.clip(img, 0.0, 255.0).astype(np.uint8)


def _hsv_to_rgb(h, s, v):
    """Vectorised HSV -> RGB (standard 6-sector formula); inputs in 0..1."""
    h = np.mod(h, 1.0)
    i = np.floor(h * 6.0).astype(np.int64) % 6
    f = h * 6.0 - i
    p = v * (1.0 - s)
    q = v * (1.0 - s * f)
    t = v * (1.0 - s * (1.0 - f))
    r = np.zeros_like(h)
    g = np.zeros_like(h)
    b = np.zeros_like(h)
    for k in range(6):
        m = i == k
        if k == 0:
            r[m], g[m], b[m] = v[m], t[m], p[m]
        elif k == 1:
            r[m], g[m], b[m] = q[m], v[m], p[m]
        elif k == 2:
            r[m], g[m], b[m] = p[m], v[m], t[m]
        elif k == 3:
            r[m], g[m], b[m] = p[m], q[m], v[m]
        elif k == 4:
            r[m], g[m], b[m] = t[m], p[m], v[m]
        else:
            r[m], g[m], b[m] = v[m], p[m], q[m]
    return r, g, b


def family_hue(fam):
    """Spec CF1 C1: one stable hue per family id, in [0, 1). (pcg(fam ^ 0x9E3779B9) >> 8) / 2^24 is exact in f32,
    so paint_globe.wgsl fam_hue() gives the same value bit for bit."""
    import field_cpu
    h = field_cpu.pcg(np.asarray(fam).astype(np.uint64) ^ np.uint64(0x9E3779B9)) >> np.uint64(8)
    return h.astype(np.float64) / 16777216.0


def creature_rgb(parts, F, group=None, mode="relative", family=None):
    """For alive slots (ROW_ALIVE == 1) in slot order: (idx, (n, 3) uint8 RGB).
    Hue comes from the diet genes so relatives match; `group` (array of group
    ids, for future bonded bodies) overrides the hue. Value from energy.
    mode="relative" shows SMALL genetic differences: hue from each creature's
    angle relative to the population mean diet angle, ranked among the alive;
    mode="absolute" is today's hue (angle of the diet vector itself)."""
    if mode == "family" and family is None:   # spec CF1 C2: checked before anything else
        raise ValueError("family mode needs family ids")
    parts = np.asarray(parts)
    idx = np.flatnonzero(parts[_ROW_ALIVE] == 1)
    n = int(idx.size)
    if n == 0:
        return idx, np.zeros((0, 3), np.uint8)
    E = parts[_ROW_E][idx].astype(np.float64)
    if mode == "family":   # spec CF1 C2
        hue = family_hue(np.asarray(family)[idx])
    elif group is None:
        aff = parts[_ROW_A:_ROW_A + F].view(np.int32)      # (F, capacity)
        a = aff[:, idx].astype(np.float64)                 # (F, n)
        c = np.arange(F, dtype=np.float64)
        x = (np.cos(2.0 * math.pi * c / F)[:, None] * a).sum(0)
        y = (np.sin(2.0 * math.pi * c / F)[:, None] * a).sum(0)
        if mode == "relative":
            mx = x.mean()
            my = y.mean()
            if mx == 0.0 and my == 0.0:
                hue = np.mod(np.arctan2(y, x) / (2.0 * math.pi), 1.0)
            else:
                d = np.arctan2(x * my - y * mx, x * mx + y * my)
                r = np.argsort(np.argsort(d))
                hue = 0.85 * r / max(n - 1, 1)
        else:
            hue = np.mod(np.arctan2(y, x) / (2.0 * math.pi), 1.0)
    else:
        hue = np.mod(np.asarray(group, np.float64) * 0.61803398875, 1.0)
    sat = np.full(n, 0.85)
    le = np.log1p(E)
    lo = np.percentile(le, 5.0)
    hi = np.percentile(le, 99.0)
    if hi <= lo:
        val = np.full(n, 0.75)
    else:
        val = 0.45 + 0.55 * np.clip((le - lo) / (hi - lo), 0.0, 1.0)
    r, g, b = _hsv_to_rgb(hue, sat, val)
    rgb = np.stack([r, g, b], -1)
    return idx, np.clip(rgb * 255.0, 0.0, 255.0).astype(np.uint8)
