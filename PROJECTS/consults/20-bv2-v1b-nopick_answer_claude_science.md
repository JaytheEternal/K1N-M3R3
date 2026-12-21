# Consult 20 answer: brain v2 V1b NO PICK, cover the failing bar again (Claude Science, 12/18)

Read: PROJECTS/consults/20-bv2-v1b-nopick.md, PROJECTS/BV2-V1ab-results.md, BV2-V1a-cover.md (+ v1a_cover_diag.py),
BV2-V1b-evo-birth.md, BV2-V1b-evo-weight.md, runs/bv2-v2/sense-v9/calib.txt, proofwork/spec-BV2.txt (W7, CS 21, CS 23,
V1-V9), proofwork/bv2/bv2_evo.py (quiz, measure, passes, pick). Computed on Jay's PC (Claude Science device kernel,
runs run_adyc38vw0pq2vd04jgdh1v2mzd = table parse, run_beh4w4g144re75sr79p5h64scg = new measures; bv2_evo.measure
unchanged, n 2000, m 200, kids 20, per birth). Founder seed 3 NOT touched (kept fresh). Nothing in the spec, bars or
code changed. Advice only; the pick is the Owner's.

Reproducibility check: the new run gives back V1a exactly (seed 1, cover M/V: today as-is 0.0097, H32 L0 R0 J1 as-is
0.0153, centred 0.0261).

## Short answer
1. **Q1: Your reading of the rule is right, but the cause is not saturation and not "cover is slow". It is the twin
   test.** quiz() flips the SIGN of the row (Xp = +|x|, Xm = -|x|). Cover is {0, 118}; a 0 has no sign, so every
   twin trial on an open square has ZERO contrast. In the traces cover is 0 on 69 % of steps (bare 91 %, edge 65 %,
   forest 52 %). So most cover trials measure nothing, V picks up trial-count noise, and M/V and split-half fall.
   Evidence: (a) cover M/V is about 0.4-0.5x food M/V in EVERY one of the 48 designs, per birth and per weight, a
   constant factor that no design choice moves; (b) a control encoding with full contrast on every trial (symmetric,
   cover - 59 -> {-59, +59}) lifts cover M/V by the same 1.7-2x as mean-centring, and split-half to 0.99-1.00
   (table A). Saturation is 0 in every arm, so CS 23's written trigger ("when saturation falls") never fires; strictly
   by the letter, cover stays NO PICK. The premise of that rule was wrong, not the data.
   Mean-centred was a fair stand-in for "centred": CS 21 CS1 centres on the median so "0 = typical"; with 84 % of
   the bank at 0 the median IS 0 and CS1 silently does nothing. The mean is the natural centre for a two-valued
   row, it recovers about 90 % of the full-contrast control, and it keeps the meaning (open slightly below typical,
   forest well above).
2. **Q2: recommend (a), registered as an amendment argued from the row's distribution and the test's mechanics, not
   from the pass/fail outcome:** cover row 4 = (raw level - bank mean), mean recomputed at every recalibration
   (CS 5, GPU job (e): one per-row constant in the centred-level kind). Then rerun the UNCHANGED W7 rule + CS3 on
   fresh founders (seed 3), per birth, and write the prediction down first. Do NOT pick "symmetric" even though it
   scores a bit higher: choosing between encodings by their M/V is the post-hoc step; mean-centred was the
   registered arm. (b) is weaker: it drops the one habitat sense the forest world exists for, and its only argument
   is the outcome. (c) is not needed; the search already holds designs with headroom.
3. **Q3: if a pick on food + nbr is allowed, CS3 must still come first, and it cuts the four to two.** At I 64 (seed 2,
   as registered) H16 L0 R0 J1 and H16 L0 R1 J1 still pass food and nbr; H16 L0 R2 J1 (food 0.0256) and H16 L2 R1 J1
   (food 0.0298) fail. pick()'s simplicity order then gives **H16 L0 R0 J1** (no reflex, no leak, jumps on). It is also
   the design with the most headroom (food 0.040 / nbr 0.047 at I 32; 0.034 / 0.040 at I 64). The H32 Owner default
   changes nothing: no H32 design passes food + nbr (closest H32 L0 R0 J1, food 0.0292 per birth). An H16 pick also
   costs less GPU memory than the V5 plan assumed (H32).
4. **Q4: the per-birth vs per-weight food gap is a dose effect, real but worth knowing.** V4 fixes 28 small + 28 jump
   draws per birth, pinned to I32 H32. For H32 the two rules give the same dose, and the same M/V (H32 L0 R0 J1 food
   0.0292 per birth vs 0.0293 per weight). H16 has about half the weights, so the per-weight rule gives it about half
   the draws, while per birth gives it the full 56: a bigger step per weight, so M/V rises about 1.4x (H16 L0 R0 J1
   food 0.0398 vs 0.0279). Not an artefact of seed 2 (seed 1 vs seed 2 agree to within 0.003 on every shared cell).
   The consequence: under V4 a smaller brain is a more mutable brain, and part of H16's pass is that. W7 measures
   evolvability, not harmful-mutation load, so F5 should watch whether the H16 lineages lose more fitness per birth.

## Table A: cover contrast test (seed 1, cover only)
| design | as-is M/V | centred M/V | symmetric M/V | split-half as-is / centred / symmetric |
|---|---|---|---|---|
| today (I64 H64) | 0.0097 | 0.0219 | 0.0210 | 0.73 / 0.82 / 0.91 |
| H32 L0 R0 J1 | 0.0153 | 0.0261 | 0.0280 | 0.83 / 0.90 / 0.99 |
| H16 L0 R0 J1 | 0.0210 | 0.0358 | 0.0410 | 0.86 / 0.92 / 1.00 |

## Table B: CS3, the four food + nbr passers re-run at I 64 (seed 2, as-is cover, as registered)
Live draws per birth fall from 46.8 (I 32) to 32.6 (I 64): reserved input rows take a share of the 56 draws (V4 note).
| design | food V/L, M/V | nbr V/L, M/V | food + nbr at I 64 |
|---|---|---|---|
| H16 L0 R0 J1 | 0.164, 0.0338 | 0.109, 0.0399 | pass |
| H16 L0 R1 J1 | 0.174, 0.0314 | 0.119, 0.0358 | pass |
| H16 L0 R2 J1 | 0.185, 0.0256 | 0.127, 0.0289 | FAIL (food, nbr) |
| H16 L2 R1 J1 | 0.161, 0.0298 | 0.109, 0.0377 | FAIL (food) |
Bars: V/L >= 2x today (food 0.123, nbr 0.086) all pass; split-half 0.88-0.90 all pass.

## Table C: diagnostic only, mean-centred cover on seed 2 (already-seen founders, I 32; NOT a pick)
| design | food M/V | nbr M/V | cover V/L, M/V, split | all three bars |
|---|---|---|---|---|
| today | 0.0233 | 0.0289 | 0.0645, 0.0215, 0.83 | - |
| H16 L0 R0 J1 | 0.0403 | 0.0466 | 0.156, 0.0384, 0.90 | pass |
| H16 L0 R1 J1 | 0.0396 | 0.0431 | 0.178, 0.0333, 0.89 | pass |
| H16 L2 R1 J1 | 0.0353 | 0.0420 | 0.166, 0.0306, 0.89 | pass (cover marginal) |
| H16 L0 R2 J1 | 0.0330 | 0.0349 | 0.192, 0.0268, 0.89 | fail (cover) |
| H32 L0 R0 J1 | 0.0299 | 0.0331 | 0.122, 0.0264, 0.90 | fail (food, cover V/L, cover M/V) |
Food and nbr move by at most 0.001 when cover is re-encoded, so the cover change does not buy the other bars.

## Prediction to register before the seed-3 run (if the Owner picks (a))
Claude Science predicts: per birth, H16 L0 R0 J1 passes food, nbr and centred cover at I 32 and food + nbr at I 64
(CS3), and is picked; no H32 design passes. Main risk: centred cover at I 64 for H16 L0 R0 J1 is untested here
(CS3 re-runs the whole read rule at I 64, cover included); at seed 2 its I 64 as-is cover was 0.0185, so a
centred I 64 value near 0.031 (1.7x) would be marginal. If seed 3 ends NO PICK on cover at I 64 only, that is the
moment to talk about (b), not before.

## What this does not settle
- Whether the 0.03 bar (CS 07, set under the per-weight rule) should be re-based for per-birth counts. Not proposed:
  re-basing after outcomes is post-hoc. Flagged only.
- Mutation load (fitness cost per birth) is unmeasured by W7; see Q4.
