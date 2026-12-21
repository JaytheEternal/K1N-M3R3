# BP-1 F3-lite results (spec v1.7), 12/17 night

Code (local team job BP-F3, one task review: TASKS OK; my code review clean): the GPU sums food, harm and deaths per
guild label (labels uploaded at each CSV row, a child takes its parent's label); bp_ladder writes 23 new report-only
columns (deaths, food_/harm_/births_/deaths_ x g0-g3, gen, stock1, stock3) and has --days. bp_smoke check_10: labels on
never change the world (fingerprints equal), per-label sums equal the step totals. Ladder selftest (1M) OK.

Runs: `bash PROJECTS/f3_run.sh` (log PROJECTS/bp-f3-run.log), check `python -B PROJECTS/f3_check.py`.
Seeds 8 (8 days) and 9 (4 days), hz 0 and 1/4, from runs/bp-f4-s8|s9/branch.npz. Output runs/bp-f3-s8, runs/bp-f3-s9.

## Checks
- Byte check: every F4 row's old 23 columns match the F3 rerun on all 4 arms (seed 8's 8-day arms have no row at F4's
  partial end row t = 68800; that one row is skipped by design). Per-guild food / harm / births / deaths sum to the row
  totals on every row. F3 CHECK OK.

## Seed 8 verdict (registered before the run)
- At hz 1/4, g3 on days 7-8: lowest row 0 (g3 last seen ~229 mean on day 8, 0 at the end). **SLOW EXTINCTION.**
- BUT the F2 guard fires on the 8-day run: at hz 0, g3 falls below 2% of alive at day 3.70 and is extinct by day 7
  (g1 too by day 8; generalists grow to 46%). By F2, readings that need g3 are "no test" for seed 8 past day 4.
  In F4 (4 days) F2 was not hit by the "before its last day" reading (row min 1.9% fell inside day 4).
- g3 lasts LONGER at hz 1/4 than at hz 0 on seed 8 (1,074 vs 6 at day 6; 229 vs 0 mean on day 8).

| seed 8 | hz 0 g3 | hz 1/4 g3 | hz 0 n | hz 1/4 n | hz 0 gen | hz 1/4 gen |
|---|---|---|---|---|---|---|
| day 0 | 56,880 | 56,880 | 398k | 398k | 0 | 0 |
| day 4 | 9,165 | 5,494 | 403k | 253k | 21k | 4k |
| day 6 | 6 | 1,074 | 400k | 257k | 90k | 38k |
| day 8 | 0 | 0 | 390k | 250k | 181k | 66k |

## Mechanism columns (report only, F3)
Per g3 creature per day (day means):
- Food received is HIGHER at 1/4 (6.3-7.0M) than at hz 0 (5.0-5.7M) on both seeds: fewer mouths, more ch3 stock
  (stock3 at 1/4 is 5.7-8.7e9 vs 4.5-6.9e9 at hz 0).
- Harm received at 1/4 is 31% of g3's food on day 1, falling to 18-22% on days 4-8 (immunity selection or fewer
  exposed creatures; not separated).
- g3 deaths exceed births on every day of every arm but one (seed 8 at 1/4, day 7), including hz 0 (seed 8 hz 0 day 1: 182k deaths vs 171k births).
  The hz 0 decline is not harm-driven; generalists rise as g3 and g1 fall.
- Seed 9 at 1/4 matches F4 (g3 ~109 on day 4, near-extinct); seed 9 hz 0 g3 20.5k on day 4.

## For the Owner (science choice)
The registered rule says SLOW EXTINCTION for seed 8. F2 says the 8-day read is "no test" because the harmless arm
loses g3 first. Recommended wording: "seed 8: slow extinction by the v1.7 rule; F2 no test past day 4 (hz 0 loses g3
by day 7); g3 outlasts hz 0 under harm (CONTINGENT, 1 seed)". Alternative: report only the rule's verdict.
SCOPE: 2 seeds, 8 / 4 days, version B, pre-brain. Seed 8 hz 0 losing both consumer guilds by day 8 means the
pre-brain B web may not hold consumers long-term even without harm.

## Owner decision (12/18)
Wording agreed: "seed 8: slow extinction by the v1.7 rule; F2 no test after day 4 (hz 0 loses g3 by day 7); g3 outlasts hz 0 under harm (CONTINGENT, 1 seed)". Branches F4, v1.7 and F3 merged into main.
