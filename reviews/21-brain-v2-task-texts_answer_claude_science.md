# 21 answer: brain v2 task texts, short check (Claude Science, 12/14)
Read: inbox 21, spec-BV2 W1b and F1-F6, the review prompt's C1-C14 + T1. I did not read the four task files line by line; Qwen4's
review covers that. Advice only.

## 1. Strongest case against
1. **Always-positive level rows act as hidden biases, and more of them at I >= 64 will move the numbers.** Cover, light, energy, food here
   and neighbours are all 0..127 and change slowly. Through W_in they add large, slowly varying offsets to every hidden sum, which pushes
   units toward saturation and steady pushes. At I 32 there are ~5 such rows. Real brains at I >= 64 will have more (chemistry levels,
   bond senses). So leak, H and RMUL picked at I 32 can stop holding at 64.
   **Fix (small, and it also settles T1): centre the level rows.** Value = clip((raw - median) x 32 // DIV, -127, 127), with DIV = a robust
   spread (MAD) of raw. 0 then means "typical here", sign flips become meaningful, and level rows stop acting as biases.
   Bias stays the job of the constant row.
2. **The "today" baseline is not today's maths (C3 + C4).** Every design uses rnd 1 (rounding), while today's brain floors (rnd 0). The 2x
   bars are then measured against a *rounded* today. Fine for comparability (bg_evo did the same), but label it "today, rounded", and run the
   real rnd-0 today once, so the improvement over the actual v1 is on record.
3. **The I 32 pick may not pass at I 64.** W1b already lists the risks (saturation, ~2x W_in mutations per birth). Make it a rule: **the chosen
   design must also pass the bars when re-run at I 64** (rows 13+ zero; it is CPU only). Report M per birth and per mutated weight.

## 2. Calibration world (C5) and chemistry rows (C8)
- **C5 is right for now:** baseline + forests, smell 0, brains 0, a 30-day spin-up. One known limit: brain-0 creatures move by noise only, and
  once v2 brains steer, the food and neighbour distributions will shift. **Plan one recalibration** after the first GPU v2 run.
- **C8 chemistry rows: compute them now, but mark rows 11-12 PROVISIONAL** and keep them **out of the pass bar**. Today's ch2 comes from random
  write recipes with no chemistry force. Gate 1 / Study A will change both the field and where creatures sit. Recalibrate them from Gate 1's
  k-0 calibration world, which is the same idea, and from Study A later.

## 3. Choices to change (one line each)
- **T1 / C11, disagree:** hi = max(v, 127 - v) vs lo = min(v, 127 - v) makes the contrast size depend on where v sits. It is ~127 at the
  edges and ~1 near 63, so r mixes "how sensitive" with "where the creature happens to be", and mid-range creatures give near-zero noise.
  **Use centred level rows + the normal sign flip** (item 1.1). If centring is rejected, use **v +- 16 (clipped) and divide d by the
  actual difference**, a slope estimate of equal size for every creature.
- **C6:** with centring, DIV = MAD of raw (not the median of non-zero); keep the saturation rule from C7 (<= 15% at +-127).
- **C10:** "a track ends at its first death" over-represents long-lived creatures. Acceptable, but report the share of tracks that end early,
  and draw quiz windows only from tracks >= 40 steps (C11 already needs 40).
- **C3/C4:** see 1.2: add one rnd-0 "today" row.
- **C1, C2, C5, C7, C9, C12-C14, T2, T3:** no change from me.
