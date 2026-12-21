# snap_world.py -- snapshot tool for the Kinmere world (pictures for the Owner).
# Python 3.13; numpy, Pillow (PIL). Edit ONLY this file.

import argparse
import os

import numpy as np
import world_cpu as wc
from PIL import Image, ImageDraw


def render(world, scale):
    """One frame picture: field channels as an image + white particle dots."""
    G = world.p.G
    f = world.get_field()                      # (F, G, G), uint32, [channel, x, y]
    F = f.shape[0]
    img = np.zeros((G, G, 3), np.uint8)
    for ch in range(min(3, F)):
        v = f[ch].astype(np.float64)
        hi = np.percentile(v, 99)
        if hi > 0:
            img[:, :, ch] = np.clip(v.T / hi * 255.0, 0, 255).astype(np.uint8)
    P = world.get_parts()
    live = P[wc.ROW_ALIVE] == 1
    cx = (P[wc.ROW_PX][live] >> 16).astype(np.int64) % G
    cy = (P[wc.ROW_PY][live] >> 16).astype(np.int64) % G
    img[cy, cx] = 255
    im = Image.fromarray(img).resize((G * scale, G * scale), Image.NEAREST)
    return im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", choices=["cpu", "gpu"], default="cpu")
    ap.add_argument("--G", type=int, default=128)
    ap.add_argument("--F", type=int, default=4)
    ap.add_argument("--n0", type=int, default=5000)
    ap.add_argument("--cap", type=int, default=20000)
    ap.add_argument("--steps", type=int, default=600)
    ap.add_argument("--every", type=int, default=100)
    ap.add_argument("--scale", type=int, default=4)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    world_name = args.world
    out = args.out if args.out is not None else os.path.join("snaps", f"{world_name}-G{args.G}")

    if world_name == "gpu":
        import world_gpu as wg
        world = wg.GpuWorld(wc.WorldParams(G=args.G, F=args.F, n0=args.n0,
                                           capacity=args.cap, seed=args.seed))
    else:
        world = wc.CpuWorld(wc.WorldParams(G=args.G, F=args.F, n0=args.n0,
                                           capacity=args.cap, seed=args.seed))

    scale = args.scale
    if args.G * scale > 1024:
        scale = max(1, 1024 // args.G)

    os.makedirs(out, exist_ok=True)
    frames = []                                # (s, alive, PIL.Image)

    for s in range(1, args.steps + 1):
        L = world.step()
        if s % args.every == 0:
            im = render(world, scale)
            im.save(os.path.join(out, f"step_{s:06d}.png"))
            frames.append((s, int(L["n_alive"]), im))
            print(f"step={s} alive={L['n_alive']} total={L['total_after']} "
                  f"err={L['error']} births={L['births']} deaths={L['deaths']}")

    # Contact sheet: 3 columns, 320x320 frames, 24 px black caption strip.
    cell_w, cell_h = 320, 24 + 320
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
        sheet.paste(im.resize((320, 320), Image.NEAREST), (x0, y0 + 24))
    sheet.save(os.path.join(out, "sheet.png"))
    print(f"done {out}")


if __name__ == "__main__":
    main()
