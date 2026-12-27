# Is it real herding? (rules written 12/27/2026, before any herding number was looked at)

**Why.** Jay saw groups shift around with the waste (stage-0.md) and asked for a day without bonds and "then a one day run measuring real herding" (12/27, 12:22 AM ET).

**What a creature can know.** The brain feels how crowded its own square is and in which direction the crowd gets denser (sense rows 8, 9, 10). It counts everybody, not its own kind, and it cannot feel which way others are heading. So the only herding possible here is *moving toward others*. Copying a neighbour's direction, like a flock, is impossible with these senses.

**Real herding, as used here:** creatures move toward others *because they sense them*, and this makes them bunch up more. Tied bodies are ruled out by using days without bonds. Following the same food or waste is ruled out by taking away only the crowd direction (rows 9 and 10) and leaving every food sense in place.

## Runs (one day each, start `nat-mixed-s1`, body genes seed 11, no bonds, close-up at the window of `t1`)
- `c1`: the clean day.
- `b1`: the same day, but nobody senses in which direction the others are (rows 9 and 10 read 0).

## Test 1: does the sense steer them?
At 8 moments of the clean day, the world takes one step from the same state twice, with and without the sense. The change in speed is what the sense did. Its part along the direction of the denser crowd, times 10 (how much a steady push adds up at a damping of 0.9), divided by the usual speed = **pull toward others**, for each way of life. The same is done for the four food and waste senses, as a comparison.
- *Seeks others:* +5 % or more on average, and above 0 at all 8 moments. *Avoids others:* the same with minus. Otherwise: *no clear pull*.
- Checks: with the same senses twice the change must be exactly 0. With the direction taken from a random other creature the pull must be near 0 (under 1 %).

## Test 2: does it bunch them up?
Clumping (spread of the counts per square divided by their mean) from the whole-world film, second half of the day, `c1` against `b1`.
- *Bunches up through the sense:* clumping is at least 5 % higher in `c1`, and the difference is more than twice the difference between `c1` and stage 0a's day 1, another day without bonds. That is the only measure of luck we have.

## Verdict for each way of life
**Herding** needs both: seeks others, and bunches up through the sense. One of the two is a sign. Neither: no herding, and what the film shows is food, land or bodies.

One world, one day: whatever comes out holds for this day only and is not a finding.

**Claude's guess:** no herding in any of the five. Others eat the same food, so evolution has more reason to steer away from a crowd than toward it. Waste eaters are the likeliest exception, because a crowd leaves waste.

## Results (12/27/2026): no real herding in any of the five
Both days valid. All checks passed: the same senses twice changed nothing (0.0), a random direction gave at most 0.09 %, and the probed day ended exactly as `c1`.

**Test 1, pull in % of the usual speed** (mean of 8 moments; plus = toward, minus = away):

| Way of life | Others | Sun food 1 | Sun food 2 | Waste 1 | Waste 3 | Others: verdict |
|---|---|---|---|---|---|---|
| waste | -5.3 | +11.3 | +6.9 | **+53.0** | +8.5 | avoids |
| grass | -7.3 | +11.4 | -1.9 | +6.7 | -3.2 | avoids |
| plains | -8.5 | -1.2 | +21.3 | -0.8 | +6.5 | avoids |
| own waste | -0.5 | +7.6 | +4.3 | +5.5 | +0.1 | no clear pull (-5.8 to +6.2) |
| everything | +3.6 | +10.3 | +14.9 | +9.6 | +14.1 | no clear pull (+2.7 to +4.8: always toward, but under the 5 % bar) |

**Test 2, clumping** in the second half of the day:

| Way of life | Clean day `c1` | Sense taken away `b1` | Stage 0a, luck | With bonds `t1` |
|---|---|---|---|---|
| waste | 1.42 | 1.43 | 1.42 | 1.71 |
| grass | 4.13 | 4.27 | 4.16 | 4.43 |
| plains | 3.76 | 3.86 | 3.77 | 4.09 |
| own waste | 1.48 | 1.85 | 1.62 | 2.38 |
| everything | 2.24 | 2.20 | 2.30 | 3.00 |

Taking the sense away never made them bunch up less by the rule. Everything eaters bunch up 1.9 % more with the sense, which is inside luck (2.6 %).

**What this says about Jay's observation.** With bonds, waste eaters are 21 % and everything eaters 34 % more bunched up than on the clean day (`t1` against `c1`), far beyond luck (0 and 3 %). So the moving groups in the film fit two causes: creatures following the same waste, and tied bodies. Not herding. In the close-up at the same spot, neighbours of the everything eaters head the same way more with bonds (0.29 against 0.07), but some of them are tied outside the picture.

**Claude's guess** (none in any of the five) held. The "likeliest exception" did not: waste eaters steer away from others, and everything eaters are the ones leaning slightly toward them.

**Seen on the way, not tested:** own-waste eaters averaged about 26,300 in the second half of the day with bonds and 12,600 without. More of them alone also raises their clumping number.

**Limits.** One world, one day. The film counts creatures by square, so herds smaller than a square would not show in test 2. Brains took over from a world without bonds, so this is the starting level before bonding and before predation, not what evolution may still do.

Scripts: `proofwork/clean_day.py`, `proofwork/herd_probe.py`, `proofwork/herd_compare.py`, `proofwork/move_together.py`.
