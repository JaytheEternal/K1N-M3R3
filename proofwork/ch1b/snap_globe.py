# snap_globe.py -- snapshot tool for the Kinmere globe (pictures for the Owner).
# Python 3.13; numpy, Pillow (PIL). Edit ONLY this file.

import argparse
import os

import numpy as np
import globe_geom as gg
import globe_cpu as gc
import globe_colors
from PIL import Image, ImageDraw

SPHERE_YAW = 60.0          # degrees; azimuth offset of the sphere camera
SPHERE_PITCH = 20.0        # degrees; elevation of the sphere camera


def dir_to_square(d, N):
    """Unit directions (..., 3) -> square index face*N*N + ui*N + vi."""
    dots = np.stack([(d * gg.FRAMES[f, 0]).sum(-1) for f in range(6)], 0)
    mface = np.argmax(dots, 0)
    nn = gg.FRAMES[mface]
    dn = (d * nn[..., 0, :]).sum(-1)
    du = (d * nn[..., 1, :]).sum(-1)
    dv = (d * nn[..., 2, :]).sum(-1)
    alpha = np.arctan(du / dn)
    beta = np.arctan(dv / dn)
    ui = np.clip(np.floor((alpha + np.pi / 4) / (np.pi / 2) * N), 0, N - 1).astype(np.int64)
    vi = np.clip(np.floor((beta + np.pi / 4) / (np.pi / 2) * N), 0, N - 1).astype(np.int64)
    return mface * N * N + ui * N + vi


def sphere_camera(world, yaw=None, pitch=None):
    """(c, r, u) float64 unit vectors; the camera follows the sun.
    yaw / pitch (degrees) override SPHERE_YAW / SPHERE_PITCH when given."""
    if yaw is None:
        yaw = SPHERE_YAW
    if pitch is None:
        pitch = SPHERE_PITCH
    sun = gc.sun_vector(world.p, world.t)
    sun = np.array(sun, dtype=np.float64)
    sun /= np.linalg.norm(sun)
    az = np.arctan2(sun[1], sun[0]) + np.radians(yaw)
    el = np.radians(pitch)
    c = np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)])
    r = np.array([-np.sin(az), np.cos(az), 0.0])
    u = np.cross(c, r)
    return c, r, u


def sphere_dirs(D, c, r, u):
    """(D, D, 3) float64 directions per pixel; nan outside the disk."""
    R = D / 2 - 2
    yy, xx = np.mgrid[0:D, 0:D]
    X = (xx + 0.5 - D / 2) / R
    Y = (D / 2 - (yy + 0.5)) / R
    inside = X * X + Y * Y <= 1.0
    Z = np.where(inside, np.sqrt(np.clip(1.0 - X * X - Y * Y, 0.0, 1.0)), 0.0)
    dirs = X[..., None] * r + Y[..., None] * u + Z[..., None] * c
    dirs[~inside] = np.nan
    return dirs


def render(world, view, pct, px, hue="relative", yaw=None, pitch=None, dim=1.0):
    """One frame picture: each square drawn as a px x px block; creature dots
    (1 x 1 px) coloured by diet genes (globe_colors.creature_rgb), clipped to
    the canvas. yaw / pitch orient the sphere camera; dim scales the ground
    colours (1.0 = unchanged, creature dots never dimmed)."""
    N = world.p.N
    field = world.get_field()
    F = field.shape[0]
    sun = gc.sun_vector(world.p, world.t)
    sun = np.array(sun, dtype=np.float64)
    sun /= np.linalg.norm(sun)
    colour = globe_colors.square_rgb(field, world.geom, sun, pct)
    if dim != 1.0:
        colour = (colour.astype(np.float32) * dim).astype(np.uint8)
    P = world.get_parts()
    live = P[gc.ROW_ALIVE] == 1
    fam = world.family() if hue == "family" else None   # spec CF1 C2: the family hue needs family ids
    _, colr = globe_colors.creature_rgb(P, F, mode=hue, family=fam)
    pu = P[gc.ROW_PU][live]
    pv = P[gc.ROW_PV][live]
    cu = (pu >> 16) % N
    cv = (pv >> 16) % N
    cface = P[gc.ROW_FACE][live].astype(np.int64)

    if view == "net":
        place = {3: (0, 1), 0: (1, 1), 1: (2, 1), 2: (3, 1), 4: (1, 0), 5: (1, 2)}
        H, W = 3 * N * px, 4 * N * px
        canvas = np.zeros((H, W, 3), np.uint8)
        for face, (col, row) in place.items():
            block = colour[face * N * N:(face + 1) * N * N].reshape(N, N, 3).transpose(1, 0, 2)[::-1]
            big = np.repeat(np.repeat(block, px, axis=0), px, axis=1)
            canvas[row * N * px:(row * N + N) * px,
                   col * N * px:(col * N + N) * px] = big
        ccol = np.array([1, 2, 3, 0, 1, 1], dtype=np.int64)[cface]
        crow = np.array([1, 1, 1, 1, 0, 2], dtype=np.int64)[cface]
        x = (ccol * N + cu) * px + ((pu & 65535) * px >> 16)
        y = (crow * N + N - 1 - cv) * px + (((65535 - (pv & 65535)) * px) >> 16)
        yy = np.clip(y, 0, H - 1)
        xx = np.clip(x, 0, W - 1)
        canvas[yy, xx] = colr
        return Image.fromarray(canvas)

    if view == "sphere":
        # globe seen from space; the camera follows the sun so the planet turns
        D = 3 * N * px
        R = D / 2 - 2
        c, r, u = sphere_camera(world, yaw, pitch)
        dirs = sphere_dirs(D, c, r, u)
        img = np.zeros((D, D, 3), np.uint8)
        inside = ~np.isnan(dirs[..., 0])
        img[inside] = colour[dir_to_square(dirs[inside], N)]
        p = gg.pos_to_dir(cface, pu, pv, N * 65536)
        front = (p @ c) > 0
        pf = p[front]
        xf = np.clip(np.floor(D / 2 + (pf @ r) * R).astype(np.int64), 0, D - 1)
        yf = np.clip(np.floor(D / 2 - (pf @ u) * R).astype(np.int64), 0, D - 1)
        img[yf, xf] = colr[front]
        return Image.fromarray(img)

    # view "map": equirectangular on the px-scaled pixel grid
    H, W = 2 * N * px, 4 * N * px
    xs = np.arange(W)
    ys = np.arange(H)
    lon = -np.pi + (xs + 0.5)[None, :] * 2 * np.pi / W
    lat = np.pi / 2 - (ys + 0.5)[:, None] * np.pi / H
    cl = np.cos(lat)
    sl = np.broadcast_to(np.sin(lat), (H, W))
    d = np.stack([cl * np.cos(lon), cl * np.sin(lon), sl], -1)            # (H, W, 3)
    img = colour[dir_to_square(d, N)]                                     # (H, W, 3)
    p = gg.pos_to_dir(cface, pu, pv, N * 65536)
    clon = np.arctan2(p[..., 1], p[..., 0])
    clat = np.arcsin(np.clip(p[..., 2], -1.0, 1.0))
    cx = np.clip(np.floor((clon + np.pi) / (2 * np.pi) * W), 0, W - 1).astype(np.int64)
    cy = np.clip(np.floor((np.pi / 2 - clat) / np.pi * H), 0, H - 1).astype(np.int64)
    yy = np.clip(cy, 0, H - 1)
    xx = np.clip(cx, 0, W - 1)
    img[yy, xx] = colr
    return Image.fromarray(img)


def contact_sheet(frames, fw, fh, path):
    """3 columns, 24 px caption strip + 16 px globe_colors legend strip."""
    cell_w, cell_h = fw, 24 + 16 + fh
    cols = 3
    rows = (len(frames) + cols - 1) // cols if frames else 1
    sheet = Image.new("RGB", (cols * cell_w, rows * cell_h), "black")
    for i, (s, alive, im) in enumerate(frames):
        r, c = divmod(i, cols)
        x0, y0 = c * cell_w, r * cell_h
        strip = Image.new("RGB", (cell_w, 24), "black")
        d = ImageDraw.Draw(strip)
        d.text((4, 4), f"step={s} alive={alive}", fill="white")
        sheet.paste(strip, (x0, y0))
        leg = Image.new("RGB", (cell_w, 16), "black")
        ld = ImageDraw.Draw(leg)
        lx = 4
        for name, rgb in globe_colors.LEGEND:
            ld.rectangle([lx, 4, lx + 7, 11], fill=rgb)
            lx += 11
            ld.text((lx, 2), name, fill="white")
            lx += ld.textlength(name) + 6
        sheet.paste(leg, (x0, y0 + 24))
        sheet.paste(im.resize((fw, fh), Image.NEAREST), (x0, y0 + 40))
    sheet.save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", choices=["cpu", "gpu"], default="gpu")
    ap.add_argument("--N", type=int, default=64)
    ap.add_argument("--F", type=int, default=4)
    ap.add_argument("--n0", type=int, default=5000)
    ap.add_argument("--cap", type=int, default=200000)
    ap.add_argument("--steps", type=int, default=600)
    ap.add_argument("--every", type=int, default=100)
    ap.add_argument("--scale", type=int, default=4)
    ap.add_argument("--px", type=int, default=4)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", default=None)
    ap.add_argument("--pct", type=float, default=99.9)
    ap.add_argument("--hue", choices=["relative", "absolute"], default="relative")
    args = ap.parse_args()

    world_name = args.world
    out = args.out if args.out is not None else f"snaps/globe-{world_name}-N{args.N}"

    if world_name == "gpu":
        import globe_gpu as gq
        world = gq.GpuGlobe(gc.GlobeParams(N=args.N, F=args.F, n0=args.n0,
                                           capacity=args.cap, seed=args.seed))
    else:
        world = gc.CpuGlobe(gc.GlobeParams(N=args.N, F=args.F, n0=args.n0,
                                           capacity=args.cap, seed=args.seed))

    px = args.px
    if 4 * args.N * px > 1024:
        px = max(1, 1024 // (4 * args.N))

    os.makedirs(out, exist_ok=True)
    net_frames = []                             # (s, alive, PIL.Image)
    map_frames = []

    for s in range(1, args.steps + 1):
        L = world.step()
        if s % args.every == 0:
            im_net = render(world, "net", args.pct, px, args.hue)
            im_map = render(world, "map", args.pct, px, args.hue)
            im_net.save(os.path.join(out, f"step_{s:06d}_net.png"))
            im_map.save(os.path.join(out, f"step_{s:06d}_map.png"))
            net_frames.append((s, int(L["n_alive"]), im_net))
            map_frames.append((s, int(L["n_alive"]), im_map))
            print(f"step={s} alive={L['n_alive']} total={L['total_after']} "
                  f"err={L['error']} births={L['births']} deaths={L['deaths']}")

    contact_sheet(net_frames, 480, 360, os.path.join(out, "sheet.png"))
    contact_sheet(map_frames, 480, 240, os.path.join(out, "sheet_map.png"))
    print(f"done {out}")


if __name__ == "__main__":
    main()
