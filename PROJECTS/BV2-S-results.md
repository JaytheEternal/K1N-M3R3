# BV2-S results: evolvable brain size (28 runs, all valid, 12/22 2:26 AM - 3:19 PM ET)
Rules and predictions: BV2-S-design.md, committed before the runs. Tables: size-report.txt, size-diet.txt, size-why.txt
(size_report.py, size_diet.py, size_why.py). Data: runs/size-s{1,7,8,9} (no harm), runs/size-h4096-s* (harm 1/16).
h = active brain units (4-32, all start at 16). Shifts are read on the last day both cells hold 1,000 of the guild.

## Registered results
**1. An expensive brain shrinks (20 % minus free): DIRECTION down in all four guilds.**
| guild | s1 | s7 | s8 | s9 |
|---|---|---|---|---|
| g0 | -11.4 | -13.0 | -6.5 | -10.7 |
| g1 | -8.9 | -1.5 | -5.2 | -4.1 |
| g2 | -10.9 | -16.7 | -4.8 | -4.2 |
| g3 | -1.1 | -8.9 | -2.2 | -1.4 |

At 5 % only g2 shows a direction (-9.3 / -6.0 / -3.0 / -3.1). The shifts are 4-17 units in g0 and g2, against 0.3-0.4
expected in consult 24. Why so much larger is open.

**2. Free brains.** g0 and g2 end above 16 on 4 of 4 seeds (+0.6 to +4.6 and +0.4 to +5.9). In g0 more creatures sit above 16
than neutral supply gives on every seed (0.95 / 0.36 / 0.25 / 0.15 against 0.09-0.12); in g2 on 3 of 4 (seed 9 equals it).
So in g0 bigger lines do better, CAUSE OPEN (they are also hit less by mutation). g1 and g3 go both ways.

**3. Movement.** With the same blind drift for everyone, 20 % minus free is still down in all four guilds on both seeds (g0
-14.2 / -11.6, g2 -16.2 / -12.9). The cost does not need the push to work. Speed^2 of free and fixed differs by 2 % or less.

**4. Survival (report only).** g1 and g3 are nearly gone by day 16 in every no-harm run, size-locked ones included: at most 882
g1 and 662 g3. Evolving size is not what removes them.

**H1. Under harm 1/16 the cost still shrinks brains:** g0 (-4.5 to -8.6), g1 (-1.9 to -15.9) and g2 (-5.0 to -9.2) on 4 of 4
seeds. g3 is down on 4 of 4 too, but seed 1 (-0.196) misses the 0.2 bar, so no direction is claimed.

**H2. Harm changes the cost's effect in g0 only:** the shrink is weaker under harm on 4 of 4 seeds (+2.8 / +4.5 / +1.9 / +6.2,
mean +3.8). Per birth it is also weaker on all four, but barely on seed 1 (-0.33 against -0.31). g1, g2, g3: no change seen.

## Predictions
| who | prediction | result |
|---|---|---|
| Owner | brain growth is not chosen, except rarely | HELD: 0 of 8 paid cases grew |
| Owner | serious impact towards the end | NOT SHOWN: g0 late advantage on 3 of 4 seeds, smaller than the early one on all 4; g2 no; g1 and g3 too few to test |
| Claude Science (21) | at 5 % consumers evolve larger brains than sun guilds | NOT SHOWN: g3 above g2 on 4 of 4 but above g0 on 2 of 4; g1 no |
| Claude Science (24) | H1 holds for g1; nothing clear in g3 for H2 | both HELD |
| Claude | 20 % below free, all guilds, all seeds | HELD |
| Claude | 5 % unclear in g3 | HELD |
| Claude | g1 moves most | FAILED: g0 moved more than g1 on 4 of 4 |
| Claude | free slightly above 16 in most guilds | FAILED: 2 of 4 guilds, and not slight |

## Exploratory (Owner's questions, 12/22; not registered, no claim)
**Mixed eaters take over.** Label gen = no food is half the diet. From 0 % on day 0 to 36-90 % by day 16 with no harm, 38-58 % with
brain size locked.
**Waste eating does not disappear.** The average diet holds 18 % ch1 and 14 % ch3 on day 0; every saved end world (24; the drift cells
have none) has 18-22 % and 12-15 %. Mixed eaters carry 46-95 % of that appetite.
**Mixed eaters do not eat more, they turn over faster.** Size locked, days 4-8, per head per row (179 steps):
| label | food (M) | births | deaths |
|---|---|---|---|
| g1 | 4.7-4.9 | 0.20-0.29 | 0.21-0.31 |
| g3 | 5.3-5.4 | 0.09-0.10 | 0.10-0.11 |
| gen | 4.9-5.0 | 0.38-0.42 | 0.37-0.40 |

Two readings, not separated: (a) mixed eaters win by breeding faster; (b) recipe mutation at each birth carries
specialists across the 50 % line, and nothing pulls them back. Labels are redrawn from the recipe at each row, so the
tables cannot tell a dead g1 line from one whose diet drifted into gen.
**Harm 1/16 against no harm** (harm is 6.5-7 % of food): no rescue of the specialists. gen share by day 16, seeds 1 / 7 / 8 / 9:
| cell | no harm | harm 1/16 |
|---|---|---|
| free | 36 / 61 / 44 / 52 % | 64 / 64 / 70 / 46 % |
| 20 % | 75 / 49 / 82 / 39 % | 77 / 69 / 59 / 71 % |

Higher with harm in 6 of 8 pairs. g1 is at most 1,008 by day 16.
**A specialist can come back.** Harm 1/16, 20 % cost, seed 8: g3 fell to 1,795 on day 9.5 and regrew to 11,325 by day 16. It is the
only clear case in 28 runs. The runs do not say whether these came from surviving g3 or from mixed eaters.

Limits: 4 seeds; one start size; consumers are read on days 7-15, sun guilds on day 16; single families can sweep a guild, so
the size of a shift varies a lot between seeds; labels cut a continuous diet at 50 %.
