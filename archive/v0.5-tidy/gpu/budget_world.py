# budget_world.py -- speed test of the Kinmere world: run many steps, report
# alive counts and steps/second. numpy + project modules only.
import argparse
import time

import numpy as np

import world_cpu as wc


def parse_args():
    ap = argparse.ArgumentParser(description="Kinmere world speed test")
    ap.add_argument("--world", choices=["cpu", "gpu"], default="gpu")
    ap.add_argument("--G", type=int, default=1024)
    ap.add_argument("--F", type=int, default=32)
    ap.add_argument("--n0", type=int, default=300000)
    ap.add_argument("--cap", type=int, default=1048576)
    ap.add_argument("--sun-S", type=float, default=200.0, dest="sun_S")
    ap.add_argument("--sun-sigma", type=float, default=10.0, dest="sun_sigma")
    ap.add_argument("--sun-radius", type=float, default=30.0, dest="sun_radius")
    ap.add_argument("--steps", type=int, default=4000)
    ap.add_argument("--every", type=int, default=250)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--label", type=str, default="run")
    return ap.parse_args()


def main():
    args = parse_args()

    params = wc.WorldParams(G=args.G, F=args.F, n0=args.n0, capacity=args.cap,
                            seed=args.seed, sun_S=args.sun_S,
                            sun_sigma=args.sun_sigma, sun_radius=args.sun_radius)

    t0 = time.perf_counter()
    if args.world == "gpu":
        import world_gpu as wg
        world = wg.GpuWorld(params)
    else:
        world = wc.CpuWorld(params)
    t_build = time.perf_counter() - t0
    print(f"built world={args.world} G={args.G} F={args.F} cap={args.cap} "
          f"in {t_build:.1f} s")

    # first window starts right after the world was built
    window_start = time.perf_counter()
    sps_list = []

    err_max = 0
    any_overflow = False
    alive_max = 0
    total_births = 0
    total_deaths = 0
    alive_end = 0

    for s in range(1, args.steps + 1):
        L = world.step()
        err = int(L["error"])
        err_max = max(err_max, abs(err))
        any_overflow = any_overflow or bool(L["overflow"])
        alive = int(L["n_alive"])
        alive_max = max(alive_max, alive)
        total_births += int(L["births"])
        total_deaths += int(L["deaths"])
        alive_end = alive

        if s % args.every == 0:
            now = time.perf_counter()
            sps = args.every / max(now - window_start, 1e-9)
            window_start = now
            sps_list.append(sps)
            print(f"step={s} alive={alive} sps={sps:.1f} err={err} "
                  f"births={L['births']} deaths={L['deaths']}")

    sps_last = sps_list[-1] if sps_list else 0.0
    last3 = sps_list[-3:] if sps_list else [0.0]
    sps_mean = float(np.mean(last3))

    print(f"RESULT label={args.label} world={args.world} G={args.G} F={args.F} "
          f"cap={args.cap} sun_S={args.sun_S} sun_sigma={args.sun_sigma} "
          f"steps={args.steps} alive_end={alive_end} alive_max={alive_max} "
          f"sps_last={sps_last:.1f} sps_mean_last3={sps_mean:.1f} "
          f"err_max={err_max} overflow={any_overflow} "
          f"births={total_births} deaths={total_deaths}")


if __name__ == "__main__":
    main()
