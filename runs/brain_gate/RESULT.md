# Brain gate RESULT (read with the rules in GATE.md, fixed before the run)

| seed | S1: S day 4 | SCR: S day 4 | delta | S1 mean response | S1 std S | chemo S1 / SCR | top share S1 / SCR | families S1 / SCR | drift S1 mean / abs | ledger err |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | -2.650 | -3.715 | +1.066 | -2.683 | -1.04 | -0.0176 / -0.0180 | 0.633 / 0.812 | 17 / 17 | -0.45 / 1.09 | 0 / 0 |
| 2 | +2.453 | +1.496 | +0.957 | +2.451 | +0.97 | -0.0160 / -0.0178 | 0.536 / 0.678 | 21 / 22 | -0.39 / 0.89 | 0 / 0 |
| 3 | -1.060 | -0.639 | -0.421 | -1.079 | -0.42 | -0.0289 / -0.0256 | 0.960 / 0.599 | 16 / 16 | -0.79 / 0.85 | 0 / 0 |
| 4 | -2.792 | -2.759 | -0.033 | -2.805 | -1.09 | -0.0272 / -0.0275 | 0.864 / 0.910 | 8 / 8 | +0.49 / 0.74 | 0 / 0 |
| 5 | +1.814 | +1.339 | +0.475 | +1.805 | +0.71 | -0.0288 / -0.0282 | 0.867 / 0.880 | 14 / 9 | -0.80 / 0.93 | 0 / 0 |
| 6 | +0.552 | +0.860 | -0.309 | +0.555 | +0.22 | -0.0255 / -0.0179 | 0.654 / 0.698 | 17 / 12 | +0.31 / 0.61 | 0 / 0 |
| 7 | +1.714 | +0.193 | +1.521 | +1.665 | +0.67 | -0.0283 / -0.0245 | 0.894 / 0.639 | 13 / 14 | -0.98 / 1.24 | 0 / 0 |
| 8 | -1.414 | -2.054 | +0.639 | -1.395 | -0.55 | -0.0235 / -0.0201 | 0.658 / 0.906 | 13 / 12 | -0.01 / 0.54 | 0 / 0 |

delta > 0 in 5 / 8 seeds; mean S1 response -0.186 units (GO needs >= +1.5); mean delta +0.487
READ-RULE FLAGS: seed 3: S1 drift -0.79 > 0.5 units; seed 4: one family > 50% at day 1 (S1); seed 5: one family > 50% at day 1 (S1); seed 5: S1 drift -0.80 > 0.5 units; seed 6: one family > 50% at day 1 (S1); seed 7: one family > 50% at day 1 (S1); seed 7: S1 drift -0.98 > 0.5 units
VERDICT: NO-GO

## Selection differential over time (mean over seeds)

| day | S1 S | SCR S | S1 chemo | SCR chemo | S1 alive | SCR alive |
|---|---|---|---|---|---|---|
| 0.00 | +0.000 | +0.000 | +0.0000 | +0.0000 | 10000 | 10000 |
| 0.25 | +0.048 | -0.195 | -0.0142 | -0.0148 | 314018 | 315761 |
| 0.50 | -0.151 | -0.489 | -0.0145 | -0.0156 | 325965 | 329598 |
| 0.75 | -0.034 | -0.496 | -0.0176 | -0.0175 | 329455 | 333632 |
| 1.00 | +0.067 | -0.336 | -0.0192 | -0.0185 | 336490 | 341590 |
| 1.25 | +0.078 | -0.360 | -0.0163 | -0.0156 | 340853 | 346699 |
| 1.50 | +0.149 | -0.224 | -0.0170 | -0.0178 | 338166 | 343644 |
| 1.75 | +0.078 | -0.261 | -0.0231 | -0.0215 | 338645 | 344257 |
| 2.00 | +0.062 | -0.337 | -0.0230 | -0.0211 | 343864 | 350894 |
| 2.25 | +0.046 | -0.452 | -0.0188 | -0.0175 | 349636 | 355845 |
| 2.50 | +0.138 | -0.418 | -0.0195 | -0.0168 | 343921 | 350868 |
| 2.75 | +0.040 | -0.498 | -0.0245 | -0.0219 | 343686 | 350564 |
| 3.00 | -0.069 | -0.574 | -0.0233 | -0.0216 | 349811 | 354960 |
| 3.25 | -0.112 | -0.636 | -0.0191 | -0.0170 | 354038 | 359718 |
| 3.50 | +0.028 | -0.570 | -0.0204 | -0.0185 | 346761 | 351790 |
| 3.75 | -0.061 | -0.622 | -0.0258 | -0.0237 | 346008 | 352145 |
| 4.00 | -0.173 | -0.660 | -0.0245 | -0.0225 | 351345 | 356227 |

## Read rules applied by hand (12/13 6:28 AM; GATE.md "Read rule breaks", written before the run)
The script flags rules but does not apply rule A. Both are applied here:
- **Rule A** (one family > 50 % at day 1; count the seed only if the top family is NOT the same founder in both arms):
  - Seeds 4 and 7 drop out: the same founder holds > 50 % in both arms.
  - Kept 6 seeds: delta > 0 in 4/6, mean +0.40.
- **Rule B** (S1 signed drift beyond +-0.5 in seeds 3, 5, 7; gate on the direct day-4 sample instead):
  - Direct sample S1 minus SCR: > 0 in 5/8, mean +0.30 units.
  - S1 direct means range -3.1 to +2.1.
- **Every reading lands in the NO-GO row** (<= 5/8 positive; S1 mean response ~0, far below +1.5). **VERDICT: NO-GO.**

## Not in the gate, but the clearest finding
- **The SAME founder leads at day 1 in both arms in 4 of 8 seeds** (seeds 1, 3, 4, 7), although one arm feels the real
  slope and the other a scrambled one.
- So who wins the land rush is decided by something the sense does not touch: placement, push loudness, split timing.
- The paired delta leans positive (mean +0.3 to +0.5), so a weak real effect may exist. If so, it is swamped by that
  luck.
- The chemotactic index is slightly NEGATIVE in BOTH arms (about -0.02 at day 4): creatures drift a little DOWN the food
  slope whatever their sense. This is unexplained.
- Felt slopes in-run (p50 12-24k) are close to the Phase C sample (22k), so the CPU founder test used realistic slopes.
