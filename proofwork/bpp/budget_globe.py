# budget_globe.py -- speed test of the Kinmere globe: run many steps, report
# alive counts and steps/second. numpy + project modules only.
import argparse
import time

import numpy as np

import globe_cpu as gc


def parse_args():
    ap = argparse.ArgumentParser(description="Kinmere globe speed test")
    ap.add_argument("--world", choices=["cpu", "gpu"], default="gpu")
    ap.add_argument("--N", type=int, default=418)
    ap.add_argument("--F", type=int, default=32)
    ap.add_argument("--n0", type=int, default=300000)
    ap.add_argument("--cap", type=int, default=1048576)
    ap.add_argument("--steps", type=int, default=4000)
    ap.add_argument("--every", type=int, default=250)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--label", type=str, default="run")
    return ap.parse_args()


def main():
    args = parse_args()
    S = 6 * args.N * args.N

    params = gc.GlobeParams(N=args.N, F=args.F, n0=args.n0,
                            capacity=args.cap, seed=args.seed)

    t0 = time.perf_counter()
    if args.world == "gpu":
        import globe_gpu as gg
        world = gg.GpuGlobe(params)
    else:
        world = gc.CpuGlobe(params)
    t_build = time.perf_counter() - t0
    print(f"built world={args.world} N={args.N} S={S} F={args.F} cap={args.cap} "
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

    print(f"RESULT label={args.label} world={args.world} N={args.N} S={S} F={args.F} "
          f"cap={args.cap} steps={args.steps} alive_end={alive_end} alive_max={alive_max} "
          f"sps_last={sps_last:.1f} sps_mean_last3={sps_mean:.1f} "
          f"err_max={err_max} overflow={any_overflow} "
          f"births={total_births} deaths={total_deaths}")


if __name__ == "__main__":
    main()