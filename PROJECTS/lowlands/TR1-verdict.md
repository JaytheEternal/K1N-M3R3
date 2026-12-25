# TR1, the lowlands test: verdict against section 6

Claude Science, 12/25/2026. Judged from the day and family tables in `runs/tr1` (commit 843c5b0), with my own code rather than `terrain_report.py`. The rules in the spec are unchanged since Jay approved them. I also read the engine changes, and they do what the spec says.

## Verdict
**All five rules pass, on seeds 1 and 7. My numbers match the PC report.** Lowlands that collect waste give waste eaters a lasting living, whether the world starts with many of them or almost none. It is not ROBUST yet: that needs a third seed or more, and the 25 % carried check.

**Lowlands alone do not bring variety back.** Broad eaters are still 88-92 % of those worlds. Lowlands plus food regions bring them down to 20-29 %.

| Rule | specialist s1 | specialist s7 | mixed s1 | mixed s7 | Result |
|---|---|---|---|---|---|
| R1 lasting: lowest day, needs 5 % | 7.9 % | 7.7 % | 11.1 % | 9.8 % | PASS |
| R2 gathering: SHAM / LOW, needs below 0.50 | 0.33 | 0.22 | **0.47** | 0.15 | PASS, one close |
| R3 place: lowland / land share, needs 1.5 | 4.5 | 4.8 | 4.2 | 3.5 | PASS |
| R4 waste eaters, needs 5 % | 7.5 % | 11.6 % | 9.4 % | 11.7 % | PASS |
| R4 one-food sun eaters, needs 10 % | 37 % | 44 % | 51 % | 49 % | PASS |
| R5 family gap, LOW vs SHAM | 0.29 vs 0.09 | 0.26 vs 0.09 | 0.30 vs 0.13 | 0.30 vs 0.12 | PASS |

## What is solid
- **Both starts end in the same range.** Waste eaters fell from 31 % to about 8 % in the specialist starts, and rose from 0 % to 10-12 % in the mixed ones.
- **Gathering adds about the same amount every time.** LOW ends 5.5 to 8.5 points above its SHAM twin in all four pairs (5.5, 6.1, 6.1, 8.5).
- **They live inside the lowlands, not only along the edge.** Their share of the creatures there is 18-24 % at the rim and 23-32 % at 8-15 squares in. On land it falls from 8-12 % near the edge to 2-5 % far away.

## What is weak
- **R2 in mixed s1.** Averaged over days 13-16 it passes (0.47). On day 16 alone it would not (0.502). That SHAM world held 5.2-5.9 % waste eaters on the last four days, enough to pass R1 without any gathering. So darkness or the changed light can feed some waste eaters too. Gathering roughly doubles them there. It is not the only cause.
- **LOW+FOOD may not have settled.** In the specialist starts, one-food sun eaters fell from 73 % on day 4 to 34 % on day 12, then came back to 40 % on day 16 (s1). In s7 they went from 76 % to 46 % and 45 %, while broad eaters kept creeping up (13 %, 17 % and 20 % on days 8, 12 and 16). The mixed starts moved the other way, from 5 % one-food eaters to 49-52 %. They may be meeting in the middle, but 16 days cannot show where.
- **"Dominant" is too strong a word for R3.** Even inside the lowlands, most creatures are broad eaters. Waste eaters are 20-27 % of the creatures there.
- **We did not run food regions without lowlands.** In the small model, food regions alone gave no waste eaters.

## The predictions
| Who | Prediction | Outcome |
|---|---|---|
| Jay | Topography brings real benefits | Held: a lasting way of life that today's world loses |
| Jay | Regional dominant species | Partly: waste eaters are 3.5-4.8 times as common in the lowlands, but not the majority there |
| Jay | Regional dominant families | Held on R5. The biggest family differs between lowland and land in 3 of 4 LOW runs, 4 of 4 LOW+FOOD and 0 of 4 SHAM |
| Jay | Bonding groups by region | Not tested yet |
| Coordinator | They last, as eaters of both wastes | Held: pure g1 is gone everywhere, and pure g3 is 0-10 % of LOW's waste eaters |
| Coordinator | Lowland and land end with different top families | 3 of 4 (specialist s7 has the same one) |
| Coordinator | SHAM shows neither | Right on families, wrong on waste eaters in mixed s1 |
| Claude Science | R1-R3 pass from both starts, mostly eaters of both wastes | Held |
| Claude Science | The mixed start is slower than in the small model, and one run needs extending | **Wrong.** They passed 5 % by day 5 and day 6, as fast as the model, and none needed extending |
| Claude Science | SHAM's specialist start keeps a few percent, still falling | Held: 2.6 % and 1.3 % |
| Claude Science | R5 is the likeliest to fail | **Wrong.** R5 had room to spare. R2 was the close one |

The small model got the direction and the family gap right, but promised too many waste eaters: 26-27 %, against 8-12 % here.

## Possible later work
**Jay's choice, 12/25, 9:02 AM ET: stop here and go on to bonding.** None of the runs below are planned. Until they are done, the finding stays "passed on two seeds", not ROBUST.

1. **Seeds 8 and 9, all three arms, both starts** (12 runs, about 5.5 GPU hours). Same rules, no changed bars. This also tests the weak R2 result.
2. **25 % carried, LOW, both starts, seeds 1 and 7** (4 runs, about 1.8 hours). It checks that the result does not hang on the exact share. Judge it with R1 and R3 only, because it has no SHAM twin at 25 %.
3. **Extend the four LOW+FOOD runs to day 24** (about 0.9 hours). Report only, no pass or fail. This one is my addition: LOW+FOOD is the likely home for bonding, so we should know where it settles.

**If they are ever run, fixed now:** if any new SHAM reaches half of its LOW twin, R2 fails, and we say "gathering helps, but dark ground alone can be enough in some worlds". Lowlands could still be worth keeping. The claim about why they work would shrink.
