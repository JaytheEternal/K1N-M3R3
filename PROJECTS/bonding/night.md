# Do tied sun eaters last longer in the dark?

> **Where this ended (12/27, after three rounds with Claude-Null): no, not shown.** Of the sun eaters that crossed into the dark, tied ones were *not* less likely to die there: in the first quarter day slightly more of them did (2 to 5 % more, all eight cases), because fewer got back into the light. Among those still in the dark at a given moment, tied ones died less often (0.82 to 0.94), but that leaves out the ones that got away, and single ones get away more. The parts below are kept in the order they happened; the first count was flawed.

Written 12/27/2026, before the run. Jay's go: 12/27, 3:11 AM ET ("Yes thats fine as well my friend").

**The run.** One day more from the end of each of stage 1's four worlds, one after another, under ten minutes of card time in all. Nothing in the worlds changes. Every sun eater is looked at 215 times a day: in the light or dark, tied or single, body size, *stay* gene, energy, whether it dies, has a child, or gets back into the light.
`python -B proofwork/night_follow.py run <folder> 1 <four runs>`, then `read <folder>`.

**What is compared** (consult 30's advice: how long they last, not who is left at sunrise)
1. Deaths per look in the dark, tied against single, **matched** by food, time since sunset, energy and *stay*. Below 1 = tied ones last longer.
2. The same in the light. If it is the same there, it has nothing to do with the night.
3. Who falls out of the light, on the evening side: tied against single. That is the "left behind by the sun" idea.

**What counts.** "Tied ones last longer in the dark": the matched ratio is below 0.95 in all four worlds for that food. "Shorter": above 1.05 in all four. Anything else: not settled. The four worlds are two starts with sharing on and off, so not four independent ones. This is an observation, not a verdict.

**Changed before the run:** a test over 1/20 of a day in the first world showed half of the creatures dead after one or two looks at 100 looks a day, so the looks were doubled. That test also printed the comparisons for those few minutes (tied ones died less, matched x0.75 grass and x0.83 plains, in the dark). Claude's bet was written before it and stays.

## Bets, before the run

| Who | Bet | Note |
|---|---|---|
| Jay | Bonded groups can survive the night by outpacing starvation | 12/27, 3:02 AM ET, "perhaps bonded groups can survive the night by outpacing how much starvation they experience? I have no clue, we need numbers for that." |
| Claude | Tied ones do not last longer than single ones once matched (65 %); they are more often tied there because they fall out of the light more often (60 %) | written 3:34 AM ET |

## Result (12/27/2026, 3:52 AM ET)

All four worlds finished, 7.3 minutes in all. Cells: sharing on, world 1 / off, world 1 / on, world 2 / off, world 2. Ratios are tied against single, matched by food, time since sunset, energy and *stay*; below 1 = less often in tied ones.

| | Grass eaters | Plains eaters |
|---|---|---|
| **Dying in the dark** | 0.67 / 0.75 / 0.78 / 0.78 | 0.79 / 0.79 / 0.76 / 0.68 |
| Dying in the light | 0.85 / 0.87 / 0.87 / 0.88 | 0.92 / 0.93 / 0.90 / 0.92 |
| Falling out of the light (evening side) | 0.81 / 0.70 / 0.78 / 0.71 | 0.85 / 0.75 / 0.82 / 0.74 |
| Getting back into the light | 0.63 / 0.69 / 0.64 / 0.74 | 0.65 / 0.65 / 0.68 / 0.61 |
| Children, in the light | 0.72 / 0.99 / 0.74 / 0.96 | 0.77 / 0.99 / 0.71 / 0.99 |

Still alive in the dark, grouped by what they were **at sunset**, % (single / tied):

| | 1/20 day after sunset (10 looks) | 1/10 day (20 looks) | 1/4 day (50 looks) |
|---|---|---|---|
| Grass | 9/15, 9/14, 8/11, 8/10 | 2/7, 3/7, 3/6, 2/5 | 0/2, 0/1, 0/2, 0/1 |
| Plains | 10/14, 11/14, 9/12, 12/24 | 3/7, 4/7, 3/6, 5/16 | 0/2, 0/2, 0/1, 1/7 |

**First count, flawed:** all eight dark ratios are below 0.95, so the rule above was met. The later checks take this back; see the end. (Withdrawn: a comparison with the light. Those numbers carry the same counting fault.)

- **It is a small group that lasts, not everyone.** Half of both kinds are dead within 2 or 3 looks (40 to 60 steps) of sunset. The difference is in the few that go on: after a tenth of a day two to three times as many tied ones are left. Hardly anyone sees the sunrise.
- **Sharing is not the reason.** It is there with sharing off just as much.
- **Why the dark side has more tied ones:** they die less there and get back into the light less. They are *not* left behind by the sun more often; they fall out of the light less.
- **A cost of being tied that fits the gene result:** with sharing on, tied ones have about a quarter fewer children in the light than single ones with the same energy. With sharing off there is no such gap.

**Limits.** Matched, but not an experiment. The ratios use what a creature is at each look, and when the others in a group die, the last one counts as single just before it dies too, which makes single ones look worse; the table by sunset doesn't have that problem and shows a smaller, later difference. A tied creature also becomes tied by being born or giving birth. How they last longer (less movement, better spots, older creatures) was not measured. The four worlds are two starts.

**Bets:** Jay's idea (bonded groups outpace starvation at night) is not supported in the end. Claude's first bet (tied ones do not last longer once matched) holds after all; the second (they fall out of the light more often) points the other way, but by a count that carries the same fault.

## Claude-Null's counting worry (note 35, blind to the bets), checked on the saved data

Null's reading: tied ones are less likely to die in the dark in all four worlds, sharing isn't the reason; but a creature whose last partner dies counts as single from then on, often just before it dies too, and that may flatter being tied.

**Readings, written before checks 2 and 3 were run** (check 1 had already been run when the note arrived, so its reading is Null's: near 0.7 to 0.8 = the switch to single isn't driving the result, toward 1 = it was):
- Check 2, size: small and large bodies both clearly below 1 = being tied at all goes with fewer deaths. Only 9 or more below 1 = it is about large groups, not a tie. Only 2 to 8 below 1 = large bodies don't add anything.
- Check 3, counts: fewer than 1,000 deaths in a group = that cell is not read.

**Check 1: every creature kept in the group it had at sunset** (`proofwork/night_sunset.py`; matched by look, energy and *stay* at sunset). Deaths per look, tied against single, world 1 on / off / world 2 on / off:

| Looks after sunset (215 = a day) | Grass eaters | Plains eaters |
|---|---|---|
| 1 to 3 | 0.88 / 0.93 / 0.96 / 0.97 | 0.96 / 0.99 / 0.98 / 0.89 |
| 4 to 10 | 0.78 / 0.83 / 0.85 / 0.94 | 0.80 / 0.83 / 0.86 / 0.74 |
| 11 to 20 | 0.65 / 0.65 / 0.64 / 0.67 | 0.70 / 0.64 / 0.67 / 0.54 |
| **1 to 50** | **0.84 / 0.89 / 0.92 / 0.94** | **0.91 / 0.93 / 0.93 / 0.82** |

- **The worry was right in part.** Over the whole night the ratio moves from 0.67-0.79 to 0.82-0.94, so it moved more than halfway to 1 when groups were fixed at sunset. That is not the same as "more than half came from the counting": fixing the group also hides part of a real difference. What is left is below 1 in all eight cases. This is a follow-up check, not the rule set before the run being passed.
- **What is left is late.** Hardly any difference in the first three looks, when most die; about a third fewer deaths among the few left after ten looks.
- Two things pull the other way: a creature tied at sunset may be single an hour later, which hides part of a real difference; and after ten looks only the toughest of each group are left, so the late rows are not a fair race between the starting groups.
- This check was run before Null's exact note arrived. Resampling creatures moves the whole-night ratios by 0.02 or less, but creatures in one body are not independent; the spread between worlds is the honest one.

**Check 2: body size,** status at every look, as in the main table (so it carries the same counting problem):

| | Grass eaters | Plains eaters |
|---|---|---|
| 2 to 8 | 0.72 / 0.77 / 0.81 / 0.79 | 0.83 / 0.79 / 0.80 / 0.72 |
| 9 or more | 0.55 / 0.66 / 0.62 / 0.69 | 0.62 / 0.76 / 0.59 / 0.54 |

Both sizes are below 1, and larger bodies are lower in all eight cases. By the reading above: being tied at all goes with fewer deaths, and more so in large bodies. That fits both drag (tied ones move less) and company.

**Check 3: counts.** The smallest group is 2,360 deaths (bodies of 9 or more, grass, world 2, sharing off), so every cell is read. Sunsets followed: 15,521 to 35,608 single ones and 9,525 to 30,880 tied ones per food and world. All counts: `proofwork/night_sizes.py`.


**For later, not started** (Null's idea): cut a random half of all bonds at sunset and follow everyone. That would show the cause.

## Null's last check (note 36): do early returns to the light make the gap? Yes

Null's reading, written before: tied still lower in all eight = early returns don't make the gap; gap gone or reversed = weaken the sentence again.
Same sunset groups and matching; a creature that got back into the light counts as not having died in the dark (`proofwork/night_share.py`). World 1 on / off / world 2 on / off:

| Share that died in the dark, tied against single | Grass eaters | Plains eaters |
|---|---|---|
| within 10 looks | 0.99 / 1.01 / 1.01 / 1.03 | 1.00 / 1.01 / 1.01 / 0.97 |
| within 20 looks | 1.02 / 1.03 / 1.02 / 1.03 | 1.02 / 1.02 / 1.02 / 0.98 |
| within 50 looks | 1.05 / 1.05 / 1.04 / 1.05 | 1.04 / 1.04 / 1.04 / 1.02 |
| Got back into the light within 50 looks | 0.67 / 0.73 / 0.71 / 0.72 | 0.74 / 0.75 / 0.75 / 0.76 |

- Unmatched, within 50 looks: 80 to 84 % of single and 82 to 90 % of tied ones died in the dark; 16 to 20 % of single and 9 to 13 % of tied ones got back.
- **The gap is gone, and slightly reversed.** Being tied at sunset goes with a smaller chance of getting out, not with a better chance of living.
- Creatures still in the dark when the run stopped are not marked in the file. Leaving out the rows that can be such cases changes no conclusion (within 50 looks: 1.04 to 1.06).
- Null's caution: this count favours single ones, since they return more. What happens to a creature after it returns was not followed.

**What may be said in public:** "In four bonded worlds grown from two independent starts, sun eaters with a parent-child bond at sunset were about as likely to die in the following dark as unbonded ones with similar energy and *stay* gene, or slightly more likely, and were less often seen getting back into the light. There was no consistent difference with energy sharing on or off. This is an observation; it does not show that the bond is the cause." Body size, and movement in and out of the light by status at every look, stay out of public text until recounted by sunset group.

**The night run is closed.**
