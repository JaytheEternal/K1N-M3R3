# Brain-size study (v0.6 start) - design + probe (Claude, 12/11 PM, Max effort)

**Owner direction (12/11):** find a healthy balance between speed and brain size, LEANING TOWARD SIZE (brains are the
key feature).

## What we know before running anything (probe 12/11 2:47 PM, proofwork/brain_size_probe.py)

Owner world (N=128 globe, F=4, sun 6000, room for 450,000, start 5, seed 1), brains ON, steps 1,000-1,200 timed:

| H (memory neurons) | numbers per brain | bytes per brain | steps/s | process VRAM | brain table at 450k |
|---|---|---|---|---|---|
| 16 | 1,432 | 1,504 | 243 | 1.15 GiB | 0.63 GiB |
| 32 | 3,368 | 3,488 | 174 | 1.99 GiB | 1.46 GiB |
| 48 | 5,816 | 5,984 | 125 | 3.04 GiB | 2.51 GiB |
| 64 (today) | 8,776 | 8,992 | 97 | 4.30 GiB | 3.77 GiB |

Two laws fit all four sizes:
- **VRAM = brain table + 0.53 GiB.**
- **Time per step = 2.86 ms (the world) + 0.83 ms per KB of brain** (fits H32/H48 within 0.2 ms). Brains are limited
  by memory bandwidth: every step streams every living brain's weights through the GPU once. The recorder adds ~13%
  (impact study: H64 = 84 steps/s with the recorder).

Predicted for sizes the code cannot run yet (same laws):

| H | bytes per brain | brain table at 450k | steps/s (no recorder) | one sim year with recorder |
|---|---|---|---|---|
| 80 | 12,512 | 5.24 GiB | ~75 | ~13 min |
| 96 | 16,544 | 6.93 GiB | ~60 | ~16 min |
| 128 | 26,144 | 10.96 GiB | ~41 | ~24 min |

## Two walls (found reading the code)

1. **H <= 64 is hard-coded:** brain.py layout() asserts it, and brain.wgsl gives each creature ONE workgroup of 64
   threads (thread j = memory neuron j) with 64-slot scratch arrays. Bigger brains = a real coding job (FLIP): the
   shader's workgroup size and scratch arrays follow H, the assert moves, GPU == CPU bit for bit must still hold.
2. **The brain table lives in at most 4 GPU buffers of 2 GiB (this card's limit) = 8 GiB.** At room for 450,000 that
   caps H at ~100. H128 needs 11 GiB: more buffer slots AND it would not fit next to the desktop (2 GiB in use) on
   a 16 GB card with the world and rewind. So **H96 is the biggest brain the Owner world can hold on this GPU.**

## The honest catch: today's brains are blind

Stage S0 (all brains so far): the only sense is a random number; everything else a brain knows is its own memory. The
impact-study differences (no crowds, fewer births, worlds that tell their own story) come mostly from brains
REPLACING the fixed food-smell pull, not from how big the brain is. So at S0 a size study mostly measures COST. Size
should start to matter when brains can sense the world (S1 = food slope, the next step of the senses ladder).

## Plan (each phase waits for the Owner's OK)

**Phase A - S0 size sweep, no code change (~55 min GPU, little Claude usage).** H16, H32, H48 x seeds 1-3, one sim
year each on the recorder (H64 x 3 already exist: runs/impact_b1_s*, bit-for-bit repeatable). Analysis =
impact_analyze.py measures + time per year + VRAM. Predictions written BEFORE the runs (so they can fail):
- P1 speed follows the law above within 10%. Exact numbers (written 12/11 ~3:0x PM, before the runs): a full year
  runs at ~0.87 x the probe speed (H64: probe 97 vs impact year 84.6 steps/s = recorder + the bigger settled
  population), so one sim year with the recorder = **H16 ~244 s, H32 ~341 s, H48 ~474 s** (H64 measured 582-610 s).
- P2 every size separates from the no-brain baseline (0 crowded squares, fewer births).
- P3 between sizes the world measures differ little (inside the spread of the seeds). If bigger blind brains DO give
  clearly different worlds, memory size matters even without senses: a real finding.

**Phase B - lift the cap to H96 (FLIP job, while the GPU is free for the local team).** Spec (Claude) -> Qwen4 review
-> Qwen4 code -> Qwen3.8 proof: GPU == CPU bit for bit at H72 and H96 (sizes that are NOT 64), H64 unchanged bit
for bit (old saves, frozen tests), a clear error when a size does not fit the 4 buffers. Then H96 x 3 seeds.

**Phase C - the test that matters: size WITH a sense.** S1 (food slope) is the next senses step anyway. Run S1 at the
two finalists (e.g. H64 vs H96): if the bigger brain uses the sense better (more food eaten per creature, steadier
population, speed outputs that react to food), size earns its cost.

**Decision rule for the default (proposal):** the biggest H that (a) keeps >= 50 steps/s with the recorder at the
Owner world (a sim year in under ~18 min; the old floor was 30), (b) fits the card with >= 2 GiB to spare, and (c)
shows no harm (no die-off, energy ledger error 0). On today's numbers that points at **H96**, pending Phase C.
Product note: brain size should become a New-world setting with a VRAM hint (spec D2), since an 8 GB card cannot
hold H96 at room for 450,000.

## Phase A results (S0 sweep, run 12/11 2:52-3:5x PM; analysis proofwork/size_analyze.py)

| after step 10,000, mean of seeds 1-3 | no brains | H16 | H32 | H48 | H64 |
|---|---|---|---|---|---|
| creatures alive | 389,845 | 386,600 | 380,896 | 341,669 | 318,354 |
| births per 100 steps | 28,855 | 26,634 | 24,231 | 23,488 | 21,295 |
| crowded squares (>= 100) | 50.5 | 0 | 0 | 0 | 0 |
| busiest square | 201 | 32.6 | 32.4 | 29.8 | 28.3 |
| brain mean push | - | 0.022 | 0.044 | 0.155 | 0.216 |
| brain mean speed | - | 0.293 | 0.299 | 0.344 | 0.373 |
| share choosing to split | - | 0.450 | 0.498 | 0.470 | 0.491 |
| energy-ledger error | 0 | 0 | 0 | 0 | 0 |
| one sim year (s, seeds 1/2/3) | ~125 | 292 / 291 / 289 | 376 / 378 / 373 | 494 / 506 / 479 | 582-610 |

**Predictions, honestly scored:**
- **P1 (speed within 10%) - FAILED for H16** (+18%; H32 +10%, H48 +1-6%). The recorder is NOT a 0.87 factor: it is a
  FIXED ~1.5 ms per step (H16 5.60 vs 4.11 ms probe, H32 7.25 vs 5.73, H48 9.50 vs 8.00, H64 11.82 vs 10.34: all
  +1.49 to +1.52 ms). Corrected law, fits all four sizes within ~1%: **one sim year = 51,600 x (4.4 ms + 0.83 ms per
  KB of brain)** -> H96 ~15.6 min, H128 ~22.4 min.
- **P2 (every size separates from no brains) - MOSTLY HELD:** crowds, busiest square and births separate at every
  size; creatures alive does NOT separate for H16 and H32 (they hold almost as many creatures as no brains).
- **P3 (sizes differ little) - FAILED, clearly.** Push, speed, alive and busiest all change with size, most of them
  separated between H32 and H48.

**Why (tested, proofwork/gain_probe.py, real CpuBrains, 2,000 random brains x 300 steps with S0 senses):** today's
brains add their memory signals with a fixed wiring scale (weights -127..127, sums divided by 2^9), so the memory
loop's gain is ~73.6 x sqrt(H) / 512. It crosses 1 at H ~49. Below it memories fade (H16 mean |memory| 10, H32 15,
0% saturated); above it the loop feeds itself (H48 50, 7% saturated; H64 70, 20% saturated) and the outputs get big:
push 5.6 / 12.4 / 46.6 / 66.5. The push ratios between sizes (2.2x / 3.8x / 1.4x) match the sim years (2.0x / 3.5x /
1.4x). So **at S0 a bigger brain is a LOUDER brain, not a smarter one**: it pushes harder, burns more energy moving,
and the world holds fewer creatures. H96 (gain 1.41) and H128 (1.63) would be louder still.

**What this changes:**
1. The impact study's "no crowds" holds at every size (it comes from brains replacing the food-smell pull). Its "leaner
   world" (13-26% fewer creatures, fewer births) is mostly H64's LOUDNESS: quiet H16 brains keep ~99% of the creatures.
2. A fair size comparison (Phase C) needs every size to start with the SAME loop gain; otherwise "bigger" just means
   "louder". Options for the Owner (a decision, not a fix): (a) keep today's wiring (size = loudness, evolution may tune
   it over many years); (b) SIZE-FAIR WIRING: new brains start with weights scaled so every size starts at the same
   gain (e.g. 0.9, just below the edge where the loop feeds itself; i8 weights cap H16 at 0.57). New worlds only;
   saved worlds keep their weights. It changes randomize() in brain.py, which both the GPU and the CPU answer key use.

## S1 slope scale (probe 12/11 8:36 PM, proofwork/slope_probe.py, year-end saves)
Creatures feel channel-0 slopes |d| (f[+u]-f[-u], f[+v]-f[-v], raw field units) of median ~22-26k in every world. 99th percentile: brain worlds 125-135k, no-brain worlds 549-570k (crowds dig steep food holes; my "no-brain worlds are gentler" prediction failed). Shift k = 10 puts the brain-world p99 right at 127 (127 << 10 = 130,048): about 1% clipped, 4% read as 0 (worst world: 7.4% clipped). Proposal for S1: sense = clamp(d >> 10, -127, 127), slots 1 (u) and 2 (v).
