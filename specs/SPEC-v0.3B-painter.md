# SPEC v0.3 Phase B: the GPU painter (Owner chose 12/9 6:53 PM)
Goal: draw the viewer picture ON THE GPU and copy back only the finished image, so the sphere spins smoothly and the
full-size globe (N=418, F=32, 1M squares) can be watched live. Today's numpy picture (globe_colors + snap_globe) is
the ANSWER KEY: every GPU stage is tested against it within a small tolerance (float32 vs float64 rounding).
Facts: gpu/painter_facts.txt (A/B/D verbatim-checked; C spot-checked vs globe_gpu.py lines 34-402).

## Jobs (one at a time, each with Claude's proof script gpu/check_painter.py <stage>)
P1  square colours on the GPU: gpu/painter.py class GpuPainter(world) + gpu/paint_globe.wgsl entry square_colour.
    Per square: day/night tint from nq . sun, food/detritus/chemical stretch (lo/hi from the CPU), ground dim.
    Proof: == globe_colors.square_rgb within 2 per channel, on both field buffers (A/B), F=4.
P2  pixel painter, ground only: entry paint_pixels, one thread per output pixel, net / map / sphere lookup (same
    maths as snap_globe dir_to_square, sphere_dirs). Proof: == sg.render(..., dots=False) within 2 (pixels whose
    square differs by float rounding at square edges allowed up to 0.5%).
P3  creature dots: entry paint_dots, one thread per creature (front side only on the sphere). Absolute hue first;
    relative hue via a GPU histogram of the diet angle (1024 bins) -> CPU prefix sum -> lookup table (approximates
    the rank). Proof: dot positions identical; colours within tolerance.
P4  wire into viewer.py (--painter gpu|cpu, default gpu when available) + percentile scales from a small strided
    field sample refreshed every ~30 frames. Measure frames/s at N=64 and N=418 F=32 (Owner-visible result).
P5  (Owner idea 12/9) detailed creatures when zoomed in: shape by dominant diet gene, size by energy, heading tick;
    drawn at SCREEN resolution. Separate spec when P4 is done.
