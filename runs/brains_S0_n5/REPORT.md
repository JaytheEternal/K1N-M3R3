# First brain year: stage S0 (random brains + memory), start 5 (spec v0.5, D3/D5)

Run 12/10 5:08 AM. Same world as the baseline (runs/baseline_y1): N=128 globe, F=4, sun 6000, room for 450,000,
start 5 creatures, seed 1. Brains ON, H=64 (8,776 numbers each), mutation rate 1% of numbers (655/65536), size 4.
S0 senses: slot 0 = a fresh random number each step; every other sense slot reads 0. So a brain can only steer
from noise and its own memory (the hidden values). Outputs: push u, push v (replace the food-smell pull), split
only when output 2 > 0. Children get a copy of the parent brain with small mutations. No learning (D6).
Time: 51,600 steps in 582 s (about 89 steps/s). Ledger error 0 at every logged row. Pictures: snapshots/10.

## Result: no die-off (D5 ladder not needed)

| measure (steps 10,000-51,600) | no brains (baseline) | random brains S0 | plain English |
|---|---|---|---|
| alive, mean (min-max) | 389,820 (385k-396k) | 327,128 (319k-334k) | brains world holds 16% fewer creatures, just as steady |
| births = deaths per 100 steps | 28,854 | 22,265 | fewer splits and fewer deaths: slower turnover |
| average life (alive / deaths) | ~1,350 steps | ~1,470 steps | creatures live about 9% longer |
| busiest square (creatures) | 181-212 | 27-33 | NO piles: brains do not follow food smell, so nobody gathers |
| crowded squares | 35-56 | 0 | crowds came from the food-smell pull, which brains replaced |
| food absorb gene a0 (start 0.55) | 0.81 | 0.82 | genes evolve the same way with or without brains |
| give-off-as-food gene w0 (start 0.26) | 0.63 | 0.66 | same |
| ledger error | 0 | 0 | energy books balance exactly |

Early growth (first ~300 steps): brains slow the boom at first (31,212 vs 198,030 alive at step 100: the split gate
holds back some splits), then overshoot to the cap (449,874 at step 300 vs 395,067), then settle
lower (~311k by step 1,000) and stay at ~327k all year.

## What the pictures show (snapshots/10, compare_year_end_baseline_vs_S0.png)

- At full size the two worlds look alike: an even carpet of creatures.
- Zoomed (x8): the baseline has many white trail flecks; the brains world has almost none. Brain pushes are
  small (push scale 0.25) and random, so creatures barely move; the food-smell pull moved them more.
- Map edges: in the brains world more green (uneaten food) shows along the face edges; creatures that do not
  smell food do not go to fetch it there. That fits the lower population (food left unused).

## What this does NOT tell us yet (gaps)

- Whether the BRAINS evolved: the log has no brain measures, and saves do not hold brains yet (V5D). Next
  runs should log e.g. how often output 2 says "split", the average push size, and how fast brains change.
- Movement is judged from the pictures (trail flecks), not measured. A "distance moved per 100 steps" column
  would make it a number.

## Next (docket order)

V5D save/load + rewind with brains (and the brain measures above in the recorder), V5E viewer brain options +
colour by brain family, then S1 (food slope sense), measured against this run and the baseline.
