# BV2 v2 - V1 calibration from the BP save (12/18)

Code: proofwork/bp/bv2_sense.py (job BV2-SENSE2, selftest 6/6 PASS), proofwork/bv2/brain_v2_ref.py (BV2-REF2, 10/10
PASS), proofwork/bv2/bv2_evo.py (REF2 part finished by Claude, 9/9 PASS), test_bv2_ref.py BV2 PROOF OK.
Run: `python -B bv2_sense.py --from-save ../../runs/bp-d4-v14/branch.npz --out ../../runs/bv2-v2/sense`
(loaded exactly as saved: t 51600, capacity 2M, settle 0; 24 snapshots, 480,000 bank samples, 6,003 tracks, 3 windows).
Log: PROJECTS/bv2-v2-sense-run.log. Files: runs/bv2-v2/sense/{bank,traces,calib}.npz, calib.txt, source.txt.

## Result: 18 of 20 rows calibrate cleanly; the ch0 food slope (rows 1-2, a pass-bar row) does NOT

| rows | scale | floor | median abs value | share at 127 | flag |
|---|---|---|---|---|---|
| 1-2 ch0 food slope | 1 | 1 | 0 | 0.162 | SAT-ADJUSTED (loop hit scale 1, still > 0.15) |
| 11-12 ch2 slope (reported) | 6 | 1 | 5 | 0.147 | SAT-ADJUSTED |
| 9-10 crowd slope | 122 | 2 | 28 | 0.013 | - |
| 13-16 ch1 / ch3 slopes | 67 / 70 | 8891 / 14630 | 31-32 | 0.07-0.09 | - |
| level rows 5-8, 17-19 | - | - | 31-32 | 0.00-0.09 | - |
| 4 cover | DIV 69 | MED 0 | 0 | 0.000 | SAT-ADJUSTED (two-valued, as designed) |

Why: the CH slope rule sets floor = 5th percentile of "food here". In the BP world about 5 % of creatures sit on a
square with ch0 = 0 (eaten down), so the floor is 1. For those, any neighbour difference divided by (0 + 1) saturates.
At scale 1 about half the samples read 0 and 16 % read +-127: the row is close to two-valued. ch2 (the other sun
channel) shows the same pattern, slightly milder.

What a higher floor would give on the same samples (ch0, 80,000 samples from snapshots 0/6/12/18):

| floor rule | floor | scale | share at 127 | median abs value | share at 0 |
|---|---|---|---|---|---|
| 5th pct (registered) | 1 | 1 | 0.164 | 0 | 0.509 |
| 25th pct | 5516 | 36 | 0.139 | 23 | 0.072 |
| median | 19929 | 77 | 0.137 | 31 | 0.063 |

V1a/V1b (the cover diagnostic and the EVO rerun) read rows 1-2 in the W7 pass bars, so running them on this bank would
judge the food-slope sense on a broken encoding. The floor rule is a science choice (CS 21 CH rule): held for the Owner.
