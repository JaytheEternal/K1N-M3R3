# Do tied sun eaters last longer in the dark?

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

**By the rule above: tied sun eaters last longer in the dark, in both foods** (all eight ratios below 0.95). They also die less in the light, but the difference there is about half as large or less.

- **It is a small group that lasts, not everyone.** Half of both kinds are dead within 2 or 3 looks (40 to 60 steps) of sunset. The difference is in the few that go on: after a tenth of a day two to three times as many tied ones are left. Hardly anyone sees the sunrise.
- **Sharing is not the reason.** It is there with sharing off just as much.
- **Why the dark side has more tied ones:** they die less there and get back into the light less. They are *not* left behind by the sun more often; they fall out of the light less.
- **A cost of being tied that fits the gene result:** with sharing on, tied ones have about a quarter fewer children in the light than single ones with the same energy. With sharing off there is no such gap.

**Limits.** Matched, but not an experiment. The ratios use what a creature is at each look, and when the others in a group die, the last one counts as single just before it dies too, which makes single ones look worse; the table by sunset doesn't have that problem and shows a smaller, later difference. A tied creature also becomes tied by being born or giving birth. How they last longer (less movement, better spots, older creatures) was not measured. The four worlds are two starts.

**Bets:** Jay's idea holds in part: tied ones do outlast single ones, but almost none survive the night, and sharing isn't the reason. Claude's two both failed.
