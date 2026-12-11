"""Runner: python -B run.py --steps 2000 --every 50 --out frames --seed 1"""
import argparse
import os

import nk_cpu as nk


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--steps", type=int, default=2000)
    ap.add_argument("--every", type=int, default=50)
    ap.add_argument("--out", default="frames")
    ap.add_argument("--seed", type=int, default=1)
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    world = nk.World(nk.Params(), seed=args.seed)
    for s in range(1, args.steps + 1):
        L = world.step()
        if s % args.every == 0:
            nk.save_png(world, os.path.join(args.out, "step_{:06d}.png".format(s)))
        if s % 100 == 0:
            print("t={} total={:.6f} alive={} err={:.2e}".format(
                world.t, L["total_after"], world.n_alive(), L["error"]))
    print("done")


if __name__ == "__main__":
    main()
