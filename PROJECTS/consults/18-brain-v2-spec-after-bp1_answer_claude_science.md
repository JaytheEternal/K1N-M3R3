# Consult 18 answer: brain v2 spec after BP-1 (Claude Science, 12/18)

Read: proofwork/spec-BV2.txt (all revisions), spec-BP1.txt v1.7, reviews/20, 21 and 23 answers, runs/bv2/evo_food_cover_nbr.md,
gpu/brain.py and gpu/globe_gpu.py (brain buffers), gpu/bp_detect.py world_params, runs/bp-d4-v15, bp-f4-s*, bp-f3-s* CSVs.
Computed on Jay's PC (Claude Science device kernel, run run_8hervafxf6haf079kjh8yrvfj9): brain memory per capacity and
mutations per birth. Peak alive in every BP ladder CSV read directly (max n_alive 381,865-408,875). Nothing changed. Advice only.

## Short answer
1. **Yes, spec-BV2 needs an update before any build.** It is a CPU prototype spec for the 12/14 forest world. It never got a
   verdict (NO PICK, CS 23 diagnostic never decided), its senses were calibrated in a world brains will not live in, and it
   stops before the GPU build. Nothing in it is wrong; it is out of date and incomplete.
2. **Four choices are the Owner's** (science): where brains are calibrated, which food senses they get, whether brains evolve
   during the seeded spin-up, and how F5 is replicated and controlled. My picks below.
3. **One feasibility gate:** brain buffers are allocated per capacity slot. At the BP capacity of 2M, I 64 H 32 needs 8.8 GB
   and I 64 H 64 needs 20.6 GB (over the card). Brain-era BP worlds should run at capacity 1M.
4. **Order:** spec v2 update (BV2 v2) -> prototype verdict on a BP-world sense bank -> GPU jobs (each zero = identical) ->
   a short "brains do something" check -> F5.

## What BP-1 changed that the brain spec does not know
| BP-1 change | Effect on brain v2 |
|---|---|
| B0 two food webs (ch0 and ch2 sun, ch1 and ch3 waste food) | Sense rows 1-2 are the ch0 food slope only. A g2 or g3 creature's food is not on ch0, so v2 as written is blind to its own food. |
| B1 waste kind from diet, write genes ignored | Outputs 4-7 (field-write modulators) have no write recipe to modulate in a linked BP world. Harmless: study 1 reads outputs 0-2 only. |
| B4 harm as exposure on ch1 and ch3 | Harm sits on channels that are also food for consumers. Whether a slope is food or harm depends on the creature's diet and immunity, so the brain has to learn it; no sense row should hard-code "harm". |
| B7 recipe mutation off in spin-up | Silent on brains. If brains are also frozen, the F5 day-0 save holds random brains and F5 tests untrained behaviour. |
| B8 energy_cap 4 | Sense row 6 (own energy vs the E1 cap) must be scaled to cap 4. |
| Capacity 2M (detect flash) | Brain memory scales with capacity, not with live creatures (table below). |
| F5, F6 | F5 on one seed would be CONTINGENT only under F6; F4 already used seeds 1, 7, 8, 9. |

## Memory (device kernel; int8 weights + int32 biases + int32 memory state, per slot)
| design | bytes/slot | cap 450k | cap 1M | cap 2M | at 389k alive |
|---|---|---|---|---|---|
| today v0.5 H64 | 9,032 | 4.06 GB | 9.03 GB | 18.06 GB | 3.51 GB |
| v2 I32 H32 (prototype) | 3,136 | 1.41 | 3.14 | 6.27 | 1.22 |
| v2 I64 H32 (Owner: real brains I >= 64) | 4,416 | 1.99 | 4.42 | 8.83 | 1.72 |
| v2 I64 H64 | 10,304 | 4.64 | 10.30 | 20.61 | 4.01 |
The BP ladder runs never exceed ~409k alive (CSV rows), so 1M leaves 2.4x headroom; the 2M cap was only for the
first-179-step invasion flash in detect-first, which F5 does not use (it branches from a seeded save).

## Mutation per birth (device kernel; rate 655/65536 and jump 1/100 are both per weight today)
| design | int8 weights | small steps / birth | jumps (+-32) / birth |
|---|---|---|---|
| I32 H32 (what the prototype tested as J1) | 2,816 | 28.1 | 28.2 |
| I64 H32 | 4,096 | 40.9 | 41.0 |
| I64 H64 | 9,728 | 97.2 | 97.3 |
Going from the tested I 32 to the Owner's I 64 silently gives ~1.5x the mutations and jumps per birth, which is exactly the
confound CS 23 Q4 and W1b(b) warned about. Fix: state both rates PER BIRTH, pinned to the tested I32 H32 values
(~28 small steps, ~28 jumps), spread over whatever weights exist. Technical; my pick, no Owner choice needed unless he objects.

## The Owner's choices (my pick first)
**C1. Where brains are calibrated and the prototype gets its verdict.**
- Pick: rebuild the sense bank (BV2-SENSE, existing code) in the BP version-B world from the seed-1 v1.4 day-0 save, hz 0,
  then run CS 23's cover-encoding diagnostic and the UNCHANGED read rule on fresh founders on that bank. Whatever it says stands.
- Why: the 12/14 bank came from a world with one food channel and no harm; CS 21 (CS5) already said to recalibrate. The
  read rule was registered before the data, so re-running it on a new bank is a measurement update, not a moved goalpost.
- Other: skip the verdict and build with H32 L0 R0 J1 (the closest design) under an AMENDMENT (post-hoc) label. Faster, but
  CS 23 advised against it.

**C2. Which food senses brains get.**
- Pick: relative slope rows for ALL four channels (ch0-ch3, u and v = 8 rows, replacing rows 1-2 and the provisional chem rows
  11-12), plus "food here" per channel only if a row budget allows; brains learn which channel is food or harm for their diet.
  Fits I 32 (about 19 rows used) and leaves I 64 room.
- Why: evolutionary freedom (O2). A creature's diet can drift; a hand-built "my diet's slope" row would quietly hand it the answer.
- Other: one diet-weighted slope row (fewer rows, faster to evolve, but it builds the diet-to-sense link in by hand).

**C3. Do brains evolve during the seeded spin-up?**
- Pick: yes. Brain mutation ON through the 12-day spin-up while recipe mutation stays OFF (B7 unchanged for diets). Day 0
  then holds the same seeded web as pre-brain plus behaviour that had ~50 generations to adapt to it: the cleanest like-for-like F5.
- Other: brains frozen too (random brains at day 0, F5 tests untrained behaviour); or brains on from day 0 only, like recipes.

**C4. How F5 is replicated and controlled.**
- Pick: seeds 1, 7, 8, 9 (the F4 set, each from its own brain-era spin-up), hz 0 and 1/4, P1-P3 unchanged, F6 labels
  (ROBUST / CONTINGENT; not TYPICAL, N < 8). Add ONE control arm per seed: SCRAMBLED SENSES (same brains, sense rows shuffled
  across creatures each step) at 1/4, so any change vs pre-brain can be credited to sensing, not to brains merely adding
  movement noise. Owner's prediction (direction for g3 at 1/4) written before the first brain-era run, as F5 requires.
- Other: seed 1 only (cheapest, CONTINGENT at best); or no scrambled arm (cannot separate behaviour from noise).

## Not choices now
- Outputs 4-7 stay computed and logged, not read (spec Part 1 already). The open docket question (brain-gated writing replaces
  or sits on top of the write tax) can wait for a non-linked world.
- Smell stays 0 in brain-era BP worlds (the BP world is the Gate 1 world, taxis 0; the brain push replaces smell anyway).
- Saves: GPU job (a) must give the v2 layout a version + I, H, O, R header, and forest saves (F-e) must store it.
- Recalibrate the sense rows once after the first GPU v2 run (CS 21 CS5), as already planned.

## Suggested order
1. BV2 v2 spec block (C1-C4 picks, per-birth mutation, cap 1M, energy row at cap 4, the new rows) -> one Qwen4 review.
2. BV2-SENSE rerun in the BP world (existing code, ~2 min GPU) -> cover diagnostic + rule rerun (~20-40 min CPU).
3. GPU jobs (a) layout + save version, (b) reflex, (c) leak, (d) jumps per birth, (e) new sense rows; each zero = identical.
4. Short check (seed 1, hz 0, 1 day): full vs scrambled senses; brains must move toward their diet's food.
5. F5 per C4.
