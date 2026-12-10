# SPEC v0.3D: start small, grow naturally (population)  -- APPROVED by Owner 12/9 ~10:57 PM (drafted 12/9 10:56 PM); V3E-POP built 12/9 11:00 PM
Owner vision (12/9): the world STARTS with the lowest possible number of creatures and fills up on its own; the
SUN (food), not the memory cap, decides how many live. Standing rule: raise cap + sun as far as the hardware allows.

## Owner decisions (12/9 10:4x PM)
- World N=128 (98,304 squares). Sun sun_total 4000 -> 6000. Cap ~450,000.

## Measured facts (Claude, scratch scripts calling the real GpuGlobe; F=4; ledger error 0 in every run)
- sun_total is a PLANET TOTAL: same sun = same population at any N (N=64 260k, 128 261k, 256 257k, 418 249k).
- N=128, 2 days (8600 steps), cap out of the way: sun 4000 -> 261k, 6000 -> 391k (peak 406k), 7000 -> 455k,
  8000 -> 521k, 10000 -> 643k (~65 creatures per sun unit). So sun 6000 + cap 450k = food-limited (cap never hit).
- Smallest start that survives (N=128, sun 6000, cap 450k): n0=1 2/5 seeds, n0=2 4/5, n0=3 18/20, n0=4 19/20,
  n0=5 5/5 + 20/20 (25/25). Growth is FAST: even 1 creature reaches 195k in ~110 steps (5 creatures: 79-110).
  -> n0 = 5 (lowest that never died out). At the new slow speeds, 100 steps at 5/s = 20 s to watch it fill.

## Job V3E-POP (viewer.py only; Qwen4, quoted edits)
- New arg --sun (float, default 6000.0) passed into GlobeParams as sun_total=args.sun.
- Defaults: --N 64 -> 128, --n0 5000 -> 5, --cap 200000 -> 450000.
- NOT touched: globe_cpu.GlobeParams defaults (sun_total 4000 etc.) -- the frozen tests depend on them.
- Proof: viewer --headless (gpu + cpu painters) on the new defaults; Claude check: population from n0=5 passes
  100k within 300 steps on seeds 1-3 (measured 79-125 steps to 195k, so 300 is a wide margin).

## Later (not in this job)
- P5d bench at N=128 + 450k (picture ms). Hardware headroom: parts table ~60 B/creature at F=4 (450k = ~27 MB).
- FOUND: building ~60 GpuGlobe worlds in one process ran out of GPU memory (each world makes its own wgpu device,
  never released). Low today; matters for a future 'new world / reset' button.

## Result
V3E-POP built + proven 12/9 11:00 PM. Headless regression must name its world: --N 32 --n0 5000 (default world: x4 zoom = 8 px < 12).
