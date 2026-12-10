# SPEC v0.5 -- brains (first layer) + a recorded no-brain baseline

STATUS: OWNER ANSWERED 12/10: D1, D2, D4, D6-D10 APPROVED; D3 CHANGED (senses one at a time, measured);
D5 CHANGED (observe first, see below; still open for discussion). Plus: a steps -> days clock in the viewer.
(Was: DRAFT 12/10.) Docket order: v0.2b-v0.4 DONE -> "layers: brains -> bonds -> eating ->
stealing, one toggleable layer at a time". Brains are the next line, not a leapfrog.

## Why
Today every creature steers the same way: a FIXED pull up the food slope (channel 0) plus noise, the same
strength for all (`tg16` in globe_cpu.py step 6). Genes only choose what a creature absorbs (a) and gives off (w).
So nobody can evolve a better way to move, flee a crowd, follow kin or rest at night. A brain per creature makes
behaviour heritable and lets evolution find it.

## What we already know (measured)
- Brain cost probe 12/8 (gpu/brain-runs): i8 whole-number brains are the fastest AND bit-exact (CPU == GPU).
  At 255,000 creatures: ~1k numbers 1.1 ms/step, ~4.4k 2.7 ms, ~10k 5.3 ms (memory-speed bound).
- This PC: graphics memory 16 GB, ONE graphics buffer at most 2 GB (so big brain tables are split in parts,
  as the probe already did), system memory 15 GB.
- Owner world: N=128, sun 6000, room for 450,000; ~391-406k alive (food-limited).

| Brain size (numbers) | Brain table at 450k slots | Extra time per step at ~400k alive (estimate) |
|---|---|---|
| ~1,000 | 0.45 GB | ~1.7 ms |
| ~4,400 | 2.0 GB | ~4.2 ms |
| ~10,000 (Owner's ideal, 12/8) | 4.5 GB (3 parts) | ~8.3 ms (brains alone ~120 steps/s) |

## Decisions for the Owner

**D1 Baseline first (v0.5A). APPROVED.** Note: 1 day = 4,300 steps, 1 year = 12 days = 51,600 steps, so the
baseline run = ONE SIM YEAR (51,600 steps). Docket 12/9: "baseline worth recording BEFORE brains (a control)". Recommend:
one real run of TODAY's sim at the Owner world (start from 5, ~50,000 steps = ~12 days), saved as a .kin
every 10,000 steps, plus a log every 100 steps: population, births/deaths, average + spread of the diet genes,
crowd count. Later brain runs are compared against it (same seed, same world). This is also our first long
"real run".

**D2 Brain size. APPROVED.** RESULT 12/10 (runs/brain_bench): H=64 = 8,776 numbers ~110 steps/s at the Owner world
-> first brain run uses ~8.8k (64 sense slots, 64 hidden = memory, 8 outputs). ~1.4k ~290/s, ~4.5k ~180/s. Recommend: size is a WORLD SETTING (in the New world panel), chosen once per world.
First brain run at ~10,000 numbers (Owner's ideal) if it keeps >= ~30 steps/s at the Owner world; else ~4,400.
We measure before deciding (job V5B bench).

**D3 Senses (inputs, ~24).** Recommend, all whole numbers scaled to the same range:
- food slope on each of the 4 channels, 2 directions each (8) -- the globe's seams are already handled
- level of each channel on my square (4)
- my energy (1), my speed in 2 directions (2)
- sunlight on my square now (1) -- day/night
- how crowded my square is (1)
- a random number (1) -- lets brains choose to explore
- MEMORY: the brain's own previous outputs fed back in (~5) -- a small short-term memory, almost free.
OWNER DECIDED 12/10: add the senses ONE AT A TIME and measure each one's effect against the baseline before the
next (slower, but real data). Order proposed (Owner may reorder): S0 no senses (only the random number + memory) ->
S1 food slope -> S2 my energy -> S3 levels on my square -> S4 the other channels' slopes -> S5 sunlight -> S6 crowd
-> S7 my speed. Each step = one run of the same length, same seed, compared on the baseline's log columns.

**D4 Actions (outputs). APPROVED** (Owner asked for a plain-English walk-through: given in chat 12/10). Recommend for v0.5: steer push in 2 directions (replaces the fixed food pull) and
"ready to split" (a creature may wait for more energy before having a child). What it gives off (w genes) stays a
gene for now. Reserved for later layers: messages (bonds B3), bite (B8).

**D5 How the first brains start.** Owner world starts from only 5 creatures; random brains would likely wander off
and die. Recommend: the first brains are WIRED TO ACT EXACTLY LIKE TODAY'S CREATURES (food-slope -> steer,
everything else 0), then mutation changes them. So a brain world starts as the baseline and can only drift from
there -- a clean comparison. Alternative: random brains + a bigger start (e.g. 50,000).
OWNER DECIDED 12/10 (open for more discussion): OBSERVE FIRST. Start brain worlds with random brains and today's
start (5 creatures); if they all die, raise the start step by step (e.g. 5 -> 50 -> 500 -> 5,000) until they
survive -- if that is ever needed. Other option to test: keep 5 but start them CLOSE TOGETHER. The 'wired like
today' brain stays as a TEST tool (proof 2) and an optional start mode.

**D6 Inheritance. APPROVED.** Recommend: a child copies its parent's brain with small random changes (each number has a
small chance to move by a little; the rate is a world setting). No learning during life in v0.5 (brains are
fixed from birth; evolution does the work). Learning = a later idea.

**D7 Brain upkeep. APPROVED.** Docket idea: complexity must earn its keep. With one fixed size per world, size cannot
evolve yet, so recommend: a small fixed energy cost per step for having a brain (setting, default 0 at first so
the first comparison is fair), and size-that-evolves as a later step.

**D8 Exact + toggle (rules we keep). APPROVED.** i8 numbers, whole-number sums: GPU == CPU bit for bit (proven the same
way as the globe). Brains are a toggle: "brains off" must give EXACTLY today's sim, bit for bit (no regression).

**D9 Save + rewind with brains. APPROVED.** A 10k brain table is ~4 GB, so 20 full rewind copies (~80 GB) cannot fit in
15 GB. But a brain never changes during a life; it only changes when a child is born into a slot. Recommend:
rewind snapshots keep only the brains of slots that got a NEW child since the last snapshot (~200 births/step x
100 steps x 10 KB = ~0.2 GB each), so 20 snapshots still fit. Save files store the brains of the living only
(~1-4 GB at 10k; compressed).

**D10 Seeing the brains. APPROVED.** Recommend: hue already shows diet; add a View option "colour by brain family"
(similar brains = similar colour) so we can watch brain lineages spread. Simple version first.

**D11 (Owner idea 12/10) Sim clock.** The status line shows sim time in human terms next to the step number, for
example `step 21,500 = day 5 of year 1` (1 day = 4,300 steps). Recommend building it with V5A (the baseline log
uses the same days). Spec detail to confirm: whole days, or also the time of day (the sun position).

## Jobs (after approval; local team builds, Claude proves)
- V5A baseline recorder + the long run (no brain code; log + .kin every 10,000 steps; one sim year) + D11 clock.
- V5B brain table + forward pass on CPU and GPU (i8), toggle off == today bit for bit; speed bench at the Owner
  world for ~1k / ~4.4k / ~10k -> Owner picks D2.
- V5C senses + actions wired into step 6 (MOVE) and step 8 (SPLIT); seed brains = today's behaviour (D5).
- V5D births copy + mutate brains; save/load + rewind (D9).
- V5E viewer: brain size in the New world panel, colour by brain family; then the first brain run vs the baseline.

## Proofs (must be able to fail)
1. Brains OFF == v0.4 sim bit for bit (300 steps, cpu and gpu).
2. Brains ON, mutation 0, seed brains: == brains OFF bit for bit (the wired brain IS today's creature).
3. Brains ON: GPU == CPU bit for bit (300 steps, with mutation).
4. Exact continue: save at 150, load, run 150 more == run 300 straight (with brains). Same for rewind.
5. Energy ledger error stays 0.
6. Speed at the Owner world reported for each size (before D2 is settled).
