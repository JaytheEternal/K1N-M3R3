# snap_globe.py -- snapshot tool for the Kinmere globe (pictures for the Owner).
# Python 3.13; numpy, Pillow (PIL). Edit ONLY this file.

import argparse
import os

import numpy as np
import globe_geom as gg
import globe_cpu as gc
from PIL import Image, ImageDraw


def square_colour(world, pct):
    """(S, 3) uint8 colour per square: amount PER AREA, 1..pct percentile."""
    f = world.get_field()                       # (F, S), uint32
    F, S = f.shape
    aq = world.geom["aq"]
    colour = np.zeros((S, 3), np.uint8)
    for ch in range(min(3, F)):
        v = f[ch].astype(np.float64) / aq
        lo = np.percentile(v, 1.0)
        hi = np.percentile(v, pct)
        if hi > lo:
            colour[:, ch] = np.clip((v - lo) / (hi - lo) * 255.0, 0, 255).astype(np.uint8)
    return colour


def render(world, view, pct):
    """One frame picture: 1 pixel per square, field colour + white creature dots."""
    N = world.p.N
    colour = square_colour(world, pct)
    place = {3: (0, 1), 0: (1, 1), 1: (2, 1), 2: (3, 1), 4: (1, 0), 5: (1, 2)}
    ar = np.arange(N * N)
    iu, iv = ar // N, ar % N

    if view == "net":
        canvas = np.zeros((3 * N, 4 * N, 3), np.uint8)
        for face, (col, row) in place.items():
            y = row * N + (N - 1 - iv)
            x = col * N + iu
            canvas[y, x] = colour[face * N * N:(face + 1) * N * N]
        P = world.get_parts()
        live = P[gc.ROW_ALIVE] == 1
        cu = (P[gc.ROW_PU][live] >> 16) % N
        cv = (P[gc.ROW_PV][live] >> 16) % N
        face = P[gc.ROW_FACE][live]
        col = np.array([1, 2, 3, 0, 1, 1], dtype=np.int64)[face]
        row = np.array([1, 1, 1, 1, 0, 2], dtype=np.int64)[face]
        canvas[row * N + (N - 1 - cv), col * N + cu] = 255
        return Image.fromarray(canvas)

    # view "map": equirectangular
    H, W = 2 * N, 4 * N
    xs = np.arange(W)
    ys = np.arange(H)
    lon = -np.pi + (xs + 0.5)[None, :] * 2 * np.pi / W
    lat = np.pi / 2 - (ys + 0.5)[:, None] * np.pi / H
    cl = np.cos(lat)
    sl = np.broadcast_to(np.sin(lat), (H, W))
    d = np.stack([cl * np.cos(lon), cl * np.sin(lon), sl], -1)            # (H, W, 3)
    dots = np.stack([(d * gg.FRAMES[f, 0]).sum(-1) for f in range(6)], 0)
    face = np.argmax(dots, 0)                                             # (H, W)
    nn = gg.FRAMES[face]                                                  # (H, W, 3, 3)
    dn = (d * nn[..., 0, :]).sum(-1)
    du = (d * nn[..., 1, :]).sum(-1)
    dv = (d * nn[..., 2, :]).sum(-1)
    alpha = np.arctan(du / dn)
    beta = np.arctan(dv / dn)
    ui = np.clip(np.floor((alpha + np.pi / 4) / (np.pi / 2) * N), 0, N - 1).astype(np.int64)
    vi = np.clip(np.floor((beta + np.pi / 4) / (np.pi / 2) * N), 0, N - 1).astype(np.int64)
    img = colour[face * N * N + ui * N + vi]                              # (H, W, 3)
    P = world.get_parts()
    live = P[gc.ROW_ALIVE] == 1
    pu = P[gc.ROW_PU][live]
    pv = P[gc.ROW_PV][live]
    face = P[gc.ROW_FACE][live].astype(np.int64)
    p = gg.pos_to_dir(face, pu, pv, N * 65536)
    lon = np.arctan2(p[..., 1], p[..., 0])
    lat = np.arcsin(np.clip(p[..., 2], -1.0, 1.0))
    x = np.clip(np.floor((lon + np.pi) / (2 * np.pi) * W), 0, W - 1).astype(np.int64)
    y = np.clip(np.floor((np.pi / 2 - lat) / np.pi * H), 0, H - 1).astype(np.int64)
    img[y, x] = 255
    return Image.fromarray(img)


def contact_sheet(frames, fw, fh, path):
    """3 columns, 24 px caption strip "step=.. alive=.."."""
    cell_w, cell_h = fw, 24 + fh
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
        sheet.paste(im.resize((fw, fh), Image.NEAREST), (x0, y0 + 24))
    sheet.save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", choices=["cpu", "gpu"], default="gpu")
    ap.add_argument("--N", type=int, default=64)
    ap.add_argument("--F", type=int, default=4)
    ap.add_argument("--n0", type=int, default=5000)
    ap.add_argument("--cap", type=int, default=20000)
    ap.add_argument("--steps", type=int, default=600)
    ap.add_argument("--every", type=int, default=100)
    ap.add_argument("--scale", type=int, default=4)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", default=None)
    ap.add_argument("--pct", type=float, default=99.9)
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

    scale = args.scale
    if 4 * args.N * scale > 1024:
        scale = max(1, 1024 // (4 * args.N))

    os.makedirs(out, exist_ok=True)
    net_frames = []                             # (s, alive, PIL.Image)
    map_frames = []

    for s in range(1, args.steps + 1):
        L = world.step()
        if s % args.every == 0:
            im_net = render(world, "net", args.pct)
            im_map = render(world, "map", args.pct)
            im_net = im_net.resize((im_net.width * scale, im_net.height * scale),
                                   Image.NEAREST)
            im_map = im_map.resize((im_map.width * scale, im_map.height * scale),
                                   Image.NEAREST)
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
