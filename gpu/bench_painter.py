import time
import sys
import numpy as np
import globe_cpu as gc
import globe_gpu as gq
import snap_globe as sg
import painter


SIZES = {
    "small": [(64, 4, 5000, 200000)],
    "all": [
        (64, 4, 5000, 200000),
        (418, 32, 300000, 1048576),
    ],
}


def main():
    key = "all"
    if "--sizes" in sys.argv:
        key = sys.argv[sys.argv.index("--sizes") + 1]
    for N, F, n0, cap in SIZES[key]:
        w = gq.GpuGlobe(gc.GlobeParams(N=N, F=F, n0=n0, capacity=cap, seed=1))
        for _ in range(20):
            w.step()
        t0 = time.perf_counter()
        for _ in range(20):
            w.step()
        dt = time.perf_counter() - t0
        print("N=%d steps/s=%.1f" % (N, 20.0 / dt))
        px = max(1, 1200 // (4 * N))
        P = painter.GpuPainter(w)
        sun = np.array(gc.sun_vector(w.p, w.t), float)
        sun /= np.linalg.norm(sun)
        for view in ("net", "map", "sphere"):
            for _ in range(2):
                P.paint(view, px, sun, dim=0.5, dots=True, hue="relative")
            t0 = time.perf_counter()
            for _ in range(20):
                P.paint(view, px, sun, dim=0.5, dots=True, hue="relative")
            gpu_ms = (time.perf_counter() - t0) / 20.0 * 1000.0
            cpu_ms = "-"
            if N == 64:
                for _ in range(3):
                    sg.render(w, view, 99.9, px, "relative", dim=0.5)
                t0 = time.perf_counter()
                for _ in range(3):
                    sg.render(w, view, 99.9, px, "relative", dim=0.5)
                cpu_ms = "%.2f" % ((time.perf_counter() - t0) / 3.0 * 1000.0)
            print("N=%d view=%s px=%d gpu_ms=%.2f cpu_ms=%s" % (N, view, px, gpu_ms, cpu_ms))
        del P, w
        import gc as pygc
        pygc.collect()


if __name__ == "__main__":
    main()