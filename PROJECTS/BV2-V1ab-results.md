# BV2 v2 - V9 recalibration, V1a cover diagnostic, V1b EVO rerun (12/18)

Code: proofwork/bp/bv2_sense.py calib_slope -> V9 CH RULE v2 (floor = max(1, median of here)) + DEGENERATE guard
(loop ends at CS 1 or > 25 % of samples at 0); calib.txt prints 'zero' per row. Selftest 6/6 PASS. One review
(local Qwen, reviews/task-BV2-V9-review.txt): PASS, hand values confirmed.

## V1 recalibration (runs/bv2-v2/sense-v9, log PROJECTS/bv2-v2-sense-v9-run.log; same save, settle 0, 480k samples)
| rows | scale | floor | median abs | sat 127 | zero | flag |
|---|---|---|---|---|---|---|
| 1-2 ch0 food slope | 77 | 20451 | 31 | 0.13 | 0.06 | - |
| 9-10 crowd slope | 216 | 11 | 28 | 0.008 | 0.11 | - |
| 11-12 ch2 slope (reported) | 79 | 18532 | 31 | 0.15 | 0.05 | - |
| 13-16 ch1 / ch3 slopes | 120 / 117 | 59236 / 66568 | 31 | 0.05 | 0.02 | - |
No row DEGENERATE. Matches the V9 80k check (ch0 CF 19929 CS 77 sat 0.137). Cover row 4 = {0, 118} (84 % 0), sat 0.

## V1a cover diagnostic (PROJECTS/BV2-V1a-cover.md, script PROJECTS/v1a_cover_diag.py, founder seed 1)
Encodings: as-is (V2 centred level; MED 0 so = raw), half, centred = minus bank mean (-> {-19, 99}).
| encoding | today M/V | H32 L0 R0 J1 M/V | H32 split-half |
|---|---|---|---|
| as-is | 0.0097 | 0.0153 | 0.83 |
| half | 0.0154 | 0.0173 | 0.83 |
| centred | 0.0219 | 0.0261 | 0.90 |
By habitat (H32 J1): as-is 0.010 / 0.016 / 0.018; centred 0.031 / 0.025 / 0.025. Saturation is 0 in every arm.
Read rule (CS 23): no arm reaches 0.03 overall and saturation is not the cause -> keep NO PICK for cover.
Note: mean-centring lifts cover M/V ~1.7x (0.015 -> 0.026) without saturation in play.

## V1b EVO rerun, UNCHANGED W7 rule, founder seed 2 (PROJECTS/BV2-V1b-evo-birth.md, -weight.md)
Per birth (primary): NO PICK. Passing designs out of 48: food 4, nbr 7, cover 0 (cover M/V >= 0.03 in 1 design,
best 0.033 H16 L2 R0 J1). Designs passing food + nbr: H16 L0 R0 J1, H16 L0 R1 J1, H16 L0 R2 J1, H16 L2 R1 J1
(12/14 bank: food 2/50, nbr 6/50, cover 0/50). Per weight (secondary): NO PICK; food 0, nbr 5, cover 0.
Per spec V1(b): NO PICK -> report, back to CS, Owner decides. Failing bar: cover M/V >= 0.03 (again).
