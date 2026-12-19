# F5 BRAINS results (spec BP-1 F5 + spec BV2 v2 V6)
Claude, 12/19 2:20 PM ET. Code claude/project-thread-hlbrrk @ 9414f29 (sense table runs/bv2-v2/sense-brain, centre 19).
Script PROJECTS/run-f5.sh, logs PROJECTS/f5-s{1,7,8,9}-run.log, data runs/f5-s{1,7,8,9}. Seeds 1, 7, 8, 9, each from its
own brain-era seeded spin-up, hz 0 / hz 1/4 / scrambled at 1/4, 4 days, capacity 1M. invalid 0 in every arm.
Pre-brain comparison: runs/bp-d4-v15 (seed 1), runs/bp-f4-s{7,8,9} (F4).

## g3 count at 1/4, day 0..4
| seed | brain full                          | scrambled senses                    | pre-brain (F4)                    |
|------|-------------------------------------|-------------------------------------|-----------------------------------|
| 1    | 46560 16384 14151 12645 **9723**    | 46560 17276 13497 11054 **8064**    | 52502 16185 7423 169 **0**        |
| 7    | 47412 20111 19093 16107 **11912**   | 47412 18306 15907 11627 **7094**    | 53320 17934 11917 2921 **67**     |
| 8    | 50925 19666 17176 13848 **8937**    | 50925 19030 16327 13869 **10759**   | 56880 17401 13576 4816 **5419**   |
| 9    | 47488 17761 15505 12785 **9592**    | 47488 18338 15227 11270 **6757**    | 54152 17191 10723 663 **0**       |
hz 0 g3 day 4 (brain): 32167, 33539, 27478, 28982.

Intake at 1/4, scrambled / full (4 days): g3 0.932 / 0.860 / 0.933 / 0.910; g2 1.021 / 1.012 / 0.997 / 1.017;
g0 1.229 / 0.908 / 0.837 / 0.815; g1 0.629 / 1.844 / 2.252 / 2.674.
Ladder columns (P1-P3, mean_n, harm_ratio): every seed NO PICK; harm 28.4-29.3% of food at 1/4; mean_n at 1/4 =
0.59-0.60 x hz 0 (as pre-brain).

## F6 labels (N = 4), worded per consult 22 (12/19)
- ROBUST: in brain-era worlds g3 survived 4 days at harm 1/4 on 4/4 seeds (8.9-11.9k, 19-25% of day 0); pre-brain it was
  extinct or near on 3/4 (seed 8 held 5.4k). The same era difference appears with NO harm (consumers g1 and g3 hold in
  brain-era worlds and collapse pre-brain; consult 22 table), and the scrambled arm survives too. So the survival belongs to
  the brain-era world's motion and splitting rules, not to sensing and not to harm. This is NOT "brains rescue g3".
- ROBUST (the brain effect as registered, spec V6 full vs scrambled at 1/4): full senses add 7-14% g3 intake over
  scrambled on 4/4 seeds (scrambled/full 0.86-0.93).
- ROBUST: day-1 crash stays (g3 -57 to -65% on day 1, full and scrambled); harm share and mean_n unchanged.
- CONTINGENT: g3 count at day 4 full > scrambled on seeds 1, 7, 9; reversed on seed 8. g1 intake swings both ways.
- Attribution test (motion pull vs split gate): consult 22 Q2 step 1, see BP-F5-DIAG.

## Predictions
- Owner: g3 at 1/4 does BETTER with brains than pre-brain -> HELD on all 4 seeds (survival vs extinction).
- Claude: ABOUT THE SAME (55%) -> FAILED. 'g3 still falls > 50% on day 1' (75%) HELD. 'No ROBUST full vs
  scrambled intake difference' (65%) FAILED for g3 (full eats more on every seed). Harm 25-32% / mean_n 0.55-0.65 HELD.

## Notes
- STATED DEVIATION (capacity, corrected 12/19): 'CAPACITY REACHED spinup' on all 4 seeds was real, not a counter
  reading. cap_check (seed 1) found 1,496,908 refused births over 34 steps. Cause: each consumer's channel piles up for
  4 days with no eater (stock3 ~1.5e12 at add_guild g3, ~200x its level an hour later), and the newcomers boom on it.
  This is a protocol issue, not a code bug. The refusals fall in a known transient right after add_guild g3, 4 days
  before day 0, so the F5 arms themselves are valid. F4/D4 (2M capacity) went through the same pulse but never hit the
  cap, so they stay valid; every seeded day-0 world did pass through a boom-bust bottleneck. Fix queued (consult 22
  Q3b): add each consumer once its food has built up, plus an energy check on add_guild.
- The brain vs pre-brain comparison also differs in capacity (1M vs 2M) and in brain mutation during the spin-up.
- Day-0 g3 is ~11% lower in brain-era spin-ups than pre-brain (46.6-50.9k vs 52.5-56.9k).
- Slot-indexed hashes differ between 1M and 2M capacity [N3].
