# v0.5 IMPACT STUDY: brains vs no brains (Claude's verdict)

**Question (Owner, 12/11):** does putting a brain in every creature make Kinmere a different, better sim, enough to ship
the viewer with brains ON by default?

**Setup:** the Owner world (N=128 globe, sun 6000, room for 450,000, start 5 creatures, F=4), one full sim year (51,600
steps) per run. Two arms with everything else identical: **baseline** (`--brains 0`, today's v0.4 sim) and **brains**
(`--brains 1`, H=64 memory neurons, random brains at birth that copy and mutate; no learning yet). **Three seeds** (1, 2,
3) per arm = 6 recorder years (runs/impact_b{0,1}_s{1,2,3}/log.csv, one row per 100 steps), plus a timelapse of seed 1
for both arms (a frame every 1,200 steps = 44 frames) and the side-by-side video (snapshots/11).
Numbers below = averages after step 10,000 (the world has settled by day 3). Analysis: proofwork/impact_analyze.py.

## The numbers

| After step 10,000 (mean) | Baseline s1 / s2 / s3 | Brains s1 / s2 / s3 | Separated? |
|---|---|---|---|
| Creatures alive | 389,820 / 389,835 / 389,879 | 327,128 / 338,649 / 289,286 | YES (gap 51,172) |
| Births per 100 steps | 28,854 / 28,859 / 28,853 | 22,265 / 21,067 / 20,552 | YES |
| Crowded squares (>= 100 creatures) | 50.6 / 51.1 / 49.8 | 0 / 0 / 0 | YES |
| Busiest square | 200 / 201 / 202 | 29 / 29 / 27 | YES |
| Gene a0 (food absorbed), year end | 0.808 / 0.811 / 0.804 | 0.823 / 0.829 / 0.829 | YES |
| Gene w0 (energy given back as food) | 0.632 / 0.637 / 0.617 | 0.659 / 0.678 / 0.666 | YES |
| Energy-ledger error | 0 / 0 / 0 | 0 / 0 / 0 | - |
| Brain: share choosing to split | - | 0.487 / 0.494 / 0.493 | - |
| Brain: mean push | - | 0.217 / 0.216 / 0.213 | - |
| Brain: mean speed | - | 0.361 / 0.348 / 0.411 | - |

"Separated" = every brains seed lands outside the range of every baseline seed (a strict test; by luck alone ~1 in 20).
**All six world measures separated.** Checks that make the numbers trustworthy: the timelapse re-ran seed 1 from scratch
and its creature count matched the recorder at all 43 shared steps in BOTH arms (0 differences), and seed 1 of each arm
matched yesterday's runs to the last creature (baseline 386,741 / brains 323,751 at year end) = bit-for-bit repeatable.

## Verdict

**Brains make Kinmere a clearly different sim, in every seed, with no harm to its health. Ship brains ON by default.**

1. **No more crowds.** Without brains, creatures pile up: ~50 squares hold 100+ creatures and the busiest holds ~200.
   With brains there are none, and the busiest square holds ~29. Creatures that can steer spread themselves out.
2. **A leaner, slower-living world.** 13-26% fewer creatures (mean 318k vs 390k) and 25% fewer births. Per creature,
   births drop from 7.4% to 6.7% per 100 steps = creatures live roughly 10% longer.
3. **Every world tells its own story.** This is the biggest change. Without brains the world forgets its seed: three
   different starts end within 59 creatures of each other (389,820-389,879), a fixed point. With brains the three
   worlds end 50,000 apart (289k-339k), and each follows its own path. Seed 3 started lean (263k on day 1) and **climbed
   all year to 306k while its average speed fell from 0.45 to 0.39**: the first sign of brains evolving (moving less
   paid off there). That is the "far more interesting sim" the brains were meant to deliver.
4. **Genes shift too.** Brain worlds evolve slightly greedier eaters (a0 +0.02) that return more energy as food (w0
   +0.03), the same direction as baseline, a little further.
5. **Healthy.** No die-off in any seed, energy ledger exact (error 0 in every step of all six years).

**Honest limits.** One year only. Brains are random at birth and only copy + mutate (learning comes later), so most
brain outputs have not moved yet: the split decision sits at a coin flip (~0.49) all year in every seed, and push is
flat; only speed moved, and only in seed 3. At whole-world zoom the two videos look alike (a dense sunlit band; the
brains side shows bright patches at its edges); the crowding difference lives at the square level, so the numbers carry
this verdict, not the pictures. A zoomed timelapse would show it.

**The cost: speed.** A brains year takes ~610 s vs ~125 s (about 84 vs 410 steps per second at ~320-390k creatures,
recorder included), ~5x slower. The Owner's direction (12/11): find a healthy balance between speed and brain size,
leaning toward brain size (brains are the key feature) -> next: a brain-size study (H16 / H32 / H64 / larger) on the
same world, measuring steps per second AND whether behaviour still separates.

Written by Claude, 12/11 (study run 4:48-5:3x AM, GPU booked as KINMERE, no model loaded).

**Update 12/11 PM (brain-size study, runs/BRAIN-SIZE-STUDY.md):** "no crowds" holds at every brain size (it comes from brains replacing the food-smell pull). The "leaner world" above is mostly H64 brains being LOUD: their memory loop feeds itself (gain ~1.15 > 1), so they push hard and burn energy moving. Quiet H16 brains keep ~99% of the creatures (386,600 vs 389,845).
