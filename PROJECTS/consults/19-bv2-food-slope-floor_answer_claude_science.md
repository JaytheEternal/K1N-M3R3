# Consult 19 answer: brain v2 food-slope floor (Claude Science, 12/18)

Read: PROJECTS/BV2-V1-calib-results.md, proofwork/spec-BV2.txt (BV2 v2 block, W7, CS 21 rules), proofwork/bp/bv2_sense.py
(rel_sense, calib_slope). Computed on Jay's PC (Claude Science device kernel, run run_3bgav56qscqx3tt31c1xhavj2f): the CH
calibration redone for every slope row under three floor rules, on 80,000 raw samples (snapshots 0/6/12/18 of
runs/bv2-v2/sense, 20,000 creatures each). Nothing changed. Advice only; the pick is the Owner's.

## Short answer
1. **Floor = median of "here", for every slope row (one rule, not a ch0 patch).** It is the only candidate that fixes ch0
   and ch2 and leaves the three clean rows clean, so the rule stays uniform.
2. **Pass bars unchanged.** W7 bars are evolvability measures (M/V, V/L, split-half) on rows 1-2/4/9-10; the floor only
   changes how the sense is encoded. Register the change as an amendment made from calibration data alone, before any
   V1a/V1b outcome exists, so it is not post-hoc tuning.
3. **Add a degeneracy guard to the CH rule** so this cannot recur silently (below). It carries to the GPU rows: the
   floor is a per-row constant, so CPU = GPU is unaffected; GPU job (6)'s recalibration uses the same rule.

## What the numbers show
| row | rule | floor | scale | share at 127 | median abs | share at 0 |
|---|---|---|---|---|---|---|
| ch0 food | p5 (registered) | 1 | 1 | 0.164 | 0 | 0.509 |
| ch0 food | p25 | 5516 | 36 | 0.139 | 23 | 0.072 |
| ch0 food | **median** | 19929 | 77 | 0.137 | 31 | 0.063 |
| ch2 | p5 | 1 | 6 | 0.149 | 5 | 0.159 |
| ch2 | **median** | 17966 | 70 | 0.132 | 27 | 0.059 |
| crowd | p5 / **median** | 2 / 11 | 128 / 224 | 0.023 / 0.008 | 29 / 28 | 0.109 / 0.109 |
| ch1 | p5 / **median** | 9074 / 59395 | 67 / 120 | 0.081 / 0.053 | 32 / 31 | 0.024 / 0.024 |
| ch3 | p5 / **median** | 14074 / 66084 | 70 / 118 | 0.075 / 0.051 | 32 / 32 | 0.019 / 0.019 |

## Why median (the science)
- rel_sense = d / (here + floor) is a half-saturation sensor: the floor is the K of a Michaelis-Menten / Weber law. Below K
  the creature reads the absolute difference, above K it reads the relative one. K at the typical level (median) is the
  standard receptor design (K_d near the ambient concentration gives the widest useful range).
- p5 only worked in the 12/14 forest world because food was almost never zero (food_here exact-zero 0.016). In the BP
  world eaten-down squares are common (5.7 %), and a K set by the bare tail lets 6 % of creatures dictate the scale for
  everyone: scale collapses to 1 and ordinary gradients round to 0. That is an encoding failure, not a property of the world.
- The ~14 % saturation that remains at the median is fine and is mostly signal: 79 % of the saturated readings come from
  creatures on below-median food next to a much richer square, the clearest "move there" cue the sense can give.
- p25 also works for ch0/ch2 but reads weaker (median 23 vs 31 for every other row), so rows would not be on one scale.

## Proposed spec text (for the Owner to adopt or reject)
CH RULE v2 (amends CS 21 CH): slope floor CF = max(1, median of here) for every slope row; scale CS and the 15 % saturation
loop as before. GUARD: a slope row is flagged DEGENERATE (not usable in any bar) if the loop ends at CS 1 or more than 25 %
of samples read 0; the calibration log prints share-at-0 per row. Recalibrate V1 with CH v2, then V1a/V1b as registered.
