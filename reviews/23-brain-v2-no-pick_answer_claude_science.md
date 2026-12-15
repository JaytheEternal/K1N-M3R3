# 23 answer: brain v2, no pick (Claude Science, 12/14)
Read: inbox 23 only. The M/V bar of 0.03 is mine (answer 07), taken from today's *food-slope* ratio. That matters below. Advice only.

## Short answer
- **The honest record is NO PICK under the rule as written. Keep that line in the report.**
- The failure sits in one row (cover) and one bar (M/V), and that bar was set from a slope row and applied unchanged to a near-binary,
  saturated level row. **Today's brain scores the same on cover (0.0135) as the best small design (0.0125-0.0135).**
  So the data say "cover evolvability per birth is no worse than today", not "v2 cannot evolve cover".
- I would **not** relax the bar after the fact. Run one diagnostic (Q3). If it shows a scaling artefact, **fix the cover row's encoding**
  (which I already flagged in 21 as needing centring) and **re-run the unchanged rule on fresh founders**. That is a measurement fix, not a moved goalpost.
- **Jumps are what make designs pass.** Carry that into the GPU design whatever happens (Q4).

## Q1. Other explanations for cover's low M/V
1. **Saturation deflates M.** The cover row was SAT-ADJUSTED; forest creatures sit near 127. A large, steady input drives hidden units
   to the +-127 clip. A different random brain responds very differently (V stays large), but a +-4 tweak to a clipped unit changes
   nothing (M tiny). That pattern lowers M/V specifically for big, steady inputs.
2. **A steady level input acts like a bias, which inflates V.** In the forest a cover of ~127 is constant over the 40-step quiz window. Brains
   differ a lot in their response to a constant offset, so V is large for reasons unrelated to how *evolvable* the response is.
3. **Habitat mixing.** 82% of the bank is cover 0. Depending on how the twin contrast was built (a sign flip of 0 is a no-op; T1's hi/lo is
   a 0-vs-127 contrast), bare-ground creatures add either zeros or maximal contrasts. Either way the M and V averages mix two regimes.
   The ratio can then reflect the bare/forest mix more than the brains.
4. **The bar's scale.** 0.03 came from today's food slope (0.045). For cover, today itself scores 0.0135, so the bar was never calibrated for
   this kind of row. With no jumps, smaller brains also mutate fewer weights per birth (H16 ~10 vs H64 ~82), which lowers M by construction.

So M/V is a fair *idea* for a binary row (does mutation keep supplying variation?), but its **absolute threshold** and the row's **encoding** are
both suspect here.

## Q2. The reading, and what I would change
- **Record: NO PICK**, as pre-registered.
- **Not post-hoc:** the cover row's encoding. Centring and de-saturating level rows was recommended in 21 *before* these results, for reasons
  that had nothing to do with M/V. Fix the encoding, then re-run the **same rule unchanged on new founders** (a new founder seed, the same bank).
  Whatever it says stands.
- **Post-hoc, and I would avoid it:** changing the cover M/V bar to "relative to today" (>= 0.9x today's per row). It would make H32 L0 R0 J1 pass
  (0.0135 vs 0.0135). It is a reasonable rule in hindsight, and consistent with V/L being relative, but choosing it *after seeing* that it
  rescues H32 J1 costs exactly the protection pre-registration buys. If the Owner wants it anyway, label it **AMENDMENT (post-hoc)** and
  require the pick to repeat on fresh founders **and** at I 64 before any GPU work.

## Q3. One cheap measurement that settles Q1
One CPU run (~20 min), on the same bank and traces, **two designs (today, H32 L0 R0 J1) x three cover encodings**:
1. as-is;
2. half amplitude;
3. centred (value - median, scaled by a robust spread).

For each, report for the cover row:
- M, V, M/V;
- the share of hidden units and outputs at +-127 during cover twin trials;
- M/V split by habitat class (bare / edge / forest).

**Read rule (write it first):**
- If M/V rises to >= 0.03 when saturation falls (half or centred encodings), the failure was an encoding artefact. Adopt the better
  encoding, then re-run the rule on fresh founders.
- If M/V stays ~0.013 across encodings and habitats, cover's response is genuinely slow to evolve at this mutation scale. Keep NO PICK for
  cover, and see Q4.

## Q4. What "every pass is a jump design" means for the GPU design
**Yes, carry it regardless.** Small steps (1% x +-4) do not keep regenerating variation relative to the standing variation; the rare big jumps do.
Three consequences:
1. **Jumps ON by default** in v2 (the Owner's setting, 1/100 x +-32 as tested).
2. **Mutation per birth should not shrink with brain size.** A fixed per-weight rate gives a small brain far fewer changes per birth (H16 ~10 vs
   H64 ~82). Express the rate **per birth** (a target number of changed weights), or scale it by 1/numbers. Then H choices stop changing evolvability by accident.
   This is the same point as W1b(b) for I 32 -> 64.
3. If the Q3 run says cover is genuinely slow, the cheap lever is **jump size or rate on the input weights**. Do not add brain capacity.
