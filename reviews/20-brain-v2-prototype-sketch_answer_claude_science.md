# 20 answer: brain v2 CPU prototype sketch (Claude Science, 12/14)
Read: inbox 20, proofwork/spec-BV2-SKETCH.txt; brain.py maths from my code review; EVOLVABILITY results as reported in 07. Advice only.

## 1. Strongest case against the sketch (how it could pick wrong numbers)
1. **Hourly snapshots break memory.** The twin test warms a brain up on a *sequence* of inputs. Hourly snapshots (179 steps apart) give
   inputs with **no step-to-step continuity**, so a leaky or recurrent memory is tested on noise that real creatures never feel.
   Leak and H would then be chosen on the wrong dynamics.
   **Fix:** also record **consecutive-step input traces**: e.g. 3 windows of 128 consecutive steps, ~2,000 tracked creatures, their sense rows
   computed each step. Warm up and test on those.
2. **The reflex is wired to the loudness problem.** q[0:8] += (x.W_r) x RMUL takes *all* input rows, including **row 0 (noise, +-127 fresh each
   step)** and **row 3 (constant 64)**. The noise row becomes a direct, uninformed push, which is exactly the "loud, not smart" failure of v1.
   The constant row becomes a steady drift in each face's axes, i.e. speed^2 cost with no information. V/L would then reward settings that
   are loud through the reflex.
   **Fix:** reflex rows = **informative senses only** (food slope, tree cover, light, energy, food here, neighbours, chemistry). Noise and
   constant reach outputs only through the hidden layer (and b_o).
3. **Calibrating with smell 0.5 distorts the senses.** Smell 0.5 makes ~50 crowds of ~200 creatures. "Neighbours here" and neighbour slopes
   would be calibrated on crowds that brain worlds (smell off, since brains replace smell) never have. **Calibrate with smell 0** (and brains 0).
4. **H and leak are confounded.** With uniform +-127 weights, loop gain grows like sqrt(H). At H64 it was ~1.15, so at **H32 it is ~0.8 on its
   own**, already calm. "H32 + leak passes" might be "H32 passes". **Report loop gain per design**, and include H32 with LEAK 0 (it is in the grid;
   read it that way).
5. **V/L over all inputs can pick the wrong winner.** A design can show large standing variation in response to rows nobody needs (noise,
   neighbour count) and still be weak on the food and habitat rows. **Compute V/L per row**, and apply the pass bar to the rows study 1 depends on
   (food slope, tree cover, neighbour slope), not to the total.
6. **Leak re-adds the rounding bias.** h + ((a - h) >> LEAK) floors negative differences, so memory drifts slightly negative (the same bug
   class as v1's output shift). With rounding on, use ((a - h) + (1 << (LEAK - 1))) >> LEAK.

## 2. Q1-Q7
- **Q1 neighbour sense on in study 1:** yes, it changes things. **Calibrate rows 8-10 now** (smell 0). Include the neighbour slope among the
  rows the pass bar checks. In the evolvability twin test, flip food slope and neighbour slope **separately**: the same per-row
  intervention the 3-arm study will rely on.
- **Q2 reflex targets:** outputs 0-7 is fine (push, split, child share, write modulators). It is cheap, and the layout is fixed anyway.
  No reflex into bond or message outputs (8-15) yet.
- **Q3 RMUL range:** in this formula the reflex is added before >> 9. bg_evo's "+-32 >> 8" therefore equals **RMUL 2 with R0 32** here,
  which was too small (1.12x).
  - With R0 64 and a typical sense of 32: one weight gives 64 x 32 x RMUL / 512 = **4 x RMUL output units**. The smell's push is ~3 units.
  - So RMUL 1 is ~smell size, 4 is ~4x smell, and 16 is ~half of full push, almost certainly too loud.
  - **Ladder: {0, 1, 2, 4, 8}** with R0 64. Drop 16.
- **Q4 leak:** a world setting now. Reserve one byte for an evolvable per-creature leak later (a time constant that evolves, like CTRNNs), but
  don't add the variable before the fixed version is understood.
- **Q5 I = 64 vs 32:** at H32, W_in is **half the brain** (2,048 of 4,144 numbers). **I = 32** saves ~25% of the brain's numbers, and 13 rows are
  used today. Input growth is as easy as memory growth if the layout is versioned: new input rows start at **zero weight**, so behaviour is
  identical, and jumps let evolution pick them up. Bonds will eventually need many inputs (per-bond energy, flow, messages), so **plan the
  resize path now** and start at 32. This is technical, unless the Owner prefers to keep headroom over speed.
- **Q6 snapshot inputs:** the main trap is temporal (item 1). The cross-row correlation is the point, and is handled by **one-row-at-a-time
  twin flips** (an intervention, so correlation doesn't confuse it). A second trap: draw creatures **stratified by habitat** (bare / edge / forest),
  so V isn't dominated by bare-ground creatures that feel flat slopes.
- **Q7 missing before the GPU jobs can copy the answer key:**
  1. consecutive-step input traces (item 1);
  2. reflex excludes noise and constant (item 2);
  3. leak rounding (item 6);
  4. smell-0 calibration (item 3);
  5. loop gain reported per design;
  6. per-row V/L, and the pass bar on study-1 rows;
  7. a fixed **hash-salt table** for W_r, jumps and leak (written once, so CPU and GPU match);
  8. the **save layout version** with I, H, O, R in the header (makes growth possible);
  9. speed: trust **numbers per brain** (the GPU is memory-bound) over numpy CPU timings, and report both;
  10. a zero-equals-identical test for **O = 16 with outputs 8-15 unused**, i.e. the world reads only 0-2, and outputs 3-15 never change a
      step's result in study 1.

## 3. Changes in one place
- **Reflex:** informative rows only; RMUL {0, 1, 2, 4, 8}, R0 64.
- **Leak:** rounded.
- **I = 32**, versioned growth.
- **Calibration:** smell 0, plus consecutive traces and habitat-stratified creatures.
- **Measures:** V/L and M/V **per row**, split-half >= 0.8, loop gain per design.
- **Read rule:** as drafted, applied to the food slope, tree cover and neighbour slope rows. Smallest H that passes; H32 preferred.
