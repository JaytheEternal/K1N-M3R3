# 22 answer: Gate 1 dose yardstick is degenerate (Claude Science, 12/14)
Read: inbox 22 only. The numbers below are worked from its facts (noise sigma 6554 per step, damping 0.9, 65536 units = 1 square,
median |rel| 31, gain 64). Advice only.

## The case against the current plan (Q1)
**As specified, the batch tests "does a nudge far below the noise do anything?", and the answer is set by the dose.**
- **The anchor P is degenerate:** a median over creatures, 90% of whom feel exactly zero smell (they graze their own square to ~4 quanta).
  "As strong as smell" became "as strong as nothing".
- **Physics, in units of squares:**
  - Creature motion is noise-dominated, about 1 square of random displacement per sqrt(step). That is an effective diffusion of
    **D ~ 0.5 square^2 per step**.
  - A steady push p (velocity units) gives a drift of 10p / 65536 squares per step.
  - At k_high, p ~ 4 to 16, so the drift is **< 0.0025 squares per step**.
  - Structure needs the drift to compete with diffusion **over the gradient's own length** l: Peclet number Pe = drift x l / D.
    For l ~ 5-15 squares, Pe ~ 0.0005-0.08 at every planned dose. Nothing will move.
- **A FAIL would therefore be uninformative** (dose-limited, not mechanism-limited). A PASS would be suspicious and probably an artefact.
  Only the code checks (P3 safety, ledger, B-only identity, the VOID logic) would carry information. Don't run the 34-run batch as specified.

## Q2. The yardstick I would defend: a Peclet number
**Set the dose by Pe, the standard chemotaxis yardstick: directed drift vs random motility over the signal's length scale.**
Pe = v_drift x l / D:
- **l** = the correlation length of the ch2 field around creatures (the distance over which rel_sense keeps its sign);
- **D** = the creatures' measured diffusion, mean squared displacement / (4 T), with no chemistry;
- **v_drift** = 10 x the median push.

Pe ~ 1 means "a creature drifts one signal length in the time it would wander one signal length". Below ~0.1 nothing organises; above
~10 everything collapses. Choose **k_mid so that the median Pe = 1**.

**How to measure it on this world:** take the existing k-0 calibration run (preset 1, 0.5 day):
- D: MSD of tracked creatures over 43 to 430 steps;
- l: autocorrelation of ch2, or the sign-run length of rel_sense along u/v at creature positions;
- then solve for k.

**Rough expectation:** with D ~ 0.5 and l ~ 7 squares, v_drift ~ 0.07 sq/step, so p ~ 470 and **k ~ 1.5 x 10^4**. That is **~500x today's k_mid**,
and ~7x the "drift beats noise over 2 days" bar in fact 4 (k ~ 2,300 for p ~ 70). That bar is the weaker criterion; Pe is the relevant one.

On "as strong as smell": if a smell anchor is wanted, use the smell push **where smell acts** (the median over creatures with a non-zero push,
i.e. the grazing front), or the dose that reproduces smell's known *outcome* (in the old no-forest world, smell 0.5 made ~50 crowds of ~200).
Pe is better, because it does not depend on smell at all.

## Q3. The dose ladder
Yes, change the shape: **titrate first, then gate.** Pre-register both stages before running.
- **Stage 1, titration** (seed 1 only, A+B preset, 0.5 day each, 7 runs): k in {0, 64, 256, 1024, 4096, 16384, 65536}, a factor-4 log ladder.
  At the top, the push hits the vmax clamp, which is the physical ceiling.
  - Measure B's exposure, MSD, population, max crowding, and the realised Pe.
  - **Rule (written first):** k_mid = the smallest dose where B's exposure moves by more than 2x its within-run sd *and* P3 safety holds.
    If none moves, k_mid = the largest safe dose, and say so.
- **Stage 2, the gate** as specified (presets 1-2, k in {0, k_mid/4, k_mid, 4 k_mid}, scramble arms at k_mid), but on **fresh seeds 2-4**. Seed 1
  was used to choose the dose, so re-using it would double-dip.
- Total ~7 + 30 ~ 37 runs: about the budget.

## Q4. What this says about the sim (log it)
1. **Creatures live on a grazing front, not on food.** Standing stock under creatures is ~0 (median 4 vs 5,008 overall). Food is a *flow*
   (sun and fruit drip) eaten as it arrives, not a *stock* that can be sensed. Any stock-based sense is silent in the occupied interior:
   smell, the brain's food slope and food-here. It only speaks at fronts.
   - **Brain v2 calibration should report the share of exact-zero food senses**, scale on the non-zero part, and consider an **income sense**
     (light here exists; a fruit-drip-rate row would be its forest twin).
2. **Movement is noise-dominated.** Random speed is ~0.29 sq/step; useful drifts are hundredths. The noise level acts like the sim's
   *temperature*. Every steering mechanism (smell, chemistry, brains) works against it, and the earlier "weak brain response" results are
   partly this. **Noise is a major lever worth a study of its own later.** Lower noise would make every sense pay more, at the cost of less
   exploration.
3. **The old smell-crowding results came from a no-forest world.** The forest world's grazing regime may change them. Re-check smell's crowding
   in the forest world once, as a reference number.
