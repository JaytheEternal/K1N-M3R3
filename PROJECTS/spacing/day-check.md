# The one-day check (spec SPACING, part E1)

**Question:** does anything break when bodies start taking up room in a world that is used to walking through each other, above all the ties?

**Runs.** The two finished bonding runs `s1-mixed-free` and `s1-spec-free` go on for two days, twice each from the very same state: with today's rules, and with bodies taking room (8 small moves, real touch). Day 1 the bodies grow from nothing to full size and is never a result; day 2 is. Script: `day_check.py`. One step in 20 is read just before and just after. Both books (energy, ties) are checked at every step or at the end, and the table of ties at every look.

**Stop and ask (from the spec):** the energy error is not 0; ties snap more than twice as often as today; the share tied differs from today's by more than a quarter.

## Bets, written before anything ran (Claude, 12/31/2026)

1. Energy exact in all four runs.
2. The share tied on day 2 is within a tenth of today's, a little lower.
3. Ties snap somewhat more often, but less than twice as often.
4. The middle distance of a tied pair changes by less than 15 %.
5. Squares with ten or more creatures become at least half as rare.
6. 5 to 20 % more creatures alive at the end of day 2, because crowds cost speed and slower lives are cheaper. That says nothing about room being good for them (spec, end of part E).
7. No trap at dusk: on squares with 6 or more others, the chance to die in the two hours after sunset is at most a quarter higher than with today's rules.

After the bets, and before the real runs, the script was tried for 200 steps with bodies growing twenty times too fast (mixed start). The bets were not changed.

**Jay's bet (12/31/2026, 10:19 PM ET, before seeing any number):** "the swarm keeps up with the sun, by nature of those who are fast enough, potentially less creatures tied, if not less the same amount".

What had been opened by 10:19 PM: no result of day 2 and no comparison. Claude had seen the 200-step trial above, in which the share tied fell from 60.7 to 57.9 %, and the first progress line of the run with today's rules. Jay had been told neither. Claude's bets were written before both.

Claude's list has no bet on the sun, so there is none to set beside Jay's. It is measured as the share of grass and plains eaters that stand in daylight, and how far they really get per step against the speed of the day's edge.

Two days from two starts can show a break. They can't show what bodies do to life in the long run.

## Results (12/31/2026, 10:45 PM)

Day 2 of each run; numbers by `day_table.py`. Both books exact in all four runs.

| | mixed, today | mixed, room | specialists, today | specialists, room |
|---|---|---|---|---|
| tied, mean of day 2 | 62.2 % | 41.8 % | 58.8 % | 39.4 % |
| tied, by half day over both days | 61, 61, 62, 62 | 61, 52, 44, 40 | 58, 59, 59, 59 | 57, 49, 42, 37 |
| *stay*, by half day | 0.44, 0.44, 0.45, 0.45 | 0.44, 0.38, 0.31, 0.28 | 0.41, 0.41, 0.42, 0.42 | 0.40, 0.35, 0.30, 0.25 |
| children born tied | 40 % | 25 % | 36 % | 22 % |
| ties snapped per 1,000 tied a day | 1.04 | 2.92 | 0.74 | 2.37 |
| snapped, of all ties lost | 0.02 % | 0.06 % | 0.02 % | 0.05 % |
| middle distance of a tied pair (squares) | 1.07 | 1.02 | 1.07 | 1.02 |
| alive at the end | 378,213 | 455,996 | 368,311 | 436,539 |
| real speed, all (squares a step) | 0.279 | 0.174 | 0.282 | 0.184 |
| squares with ten or more | 11.1 % | 15.4 % | 10.6 % | 14.6 % |
| deaths per creature a day | 7.7 | 8.3 | 7.4 | 8.4 |
| the same at dusk, 6 or more others | 7.6 | 7.1 | 8.1 | 5.6 |

**Two stop rules are met:** the share tied is a third lower (limit: a quarter), and ties snap about three times as often (limit: twice). Nothing longer runs until Jay says so.

**What it is.** Ties are not torn apart: snapping stays below 0.1 % of all losses. Fewer children are born tied, because *stay* falls fast, and it was still falling when the runs ended. So lines that stay together leave fewer descendants once bodies take room.

**What it is not yet.** Why. Tied creatures still die less often than single ones of the same way of life (mixed, grass eaters: 6.9 against 11.9 a day), so they probably have fewer children; that was not counted. On squares with 11 or more others deaths by day doubled (5.5 to 11.3, and 5.7 to 13.1), for everyone. Brains here grew up without bodies, and two days are short.

**Bets, Claude:** 1 right. 2 wrong (a third lower, not within a tenth). 3 wrong (2.8 and 3.2 times). 4 right (5 % closer). 5 wrong, and the other way round: packed squares became more common. 6 right in direction, 20.6 and 18.5 %, so one just above the range. 7 right: 7 and 30 % lower. On the few squares with 11 or more others the chance at dusk did rise two to three times, from about 100 deaths a run.

**Bet, Jay:** ties: right (fewer). The sun: right, in both worlds.

## The sun (11:05 PM)

Share of grass and plains eaters in daylight on day 2, and how far they really get per step. The edge of the day moves 0.119 squares a step at the equator.

| | mixed, today | mixed, room | specialists, today | specialists, room |
|---|---|---|---|---|
| in daylight | 96.5 % | 96.7 % | 97.2 % | 96.8 % |
| squares a step | 0.292 | 0.172 | 0.294 | 0.182 |

They are about 40 % slower and still faster than the edge, so the swarm keeps up. The mixed pair had to run again for this, because the line was added after it had started; apart from that line its files are the same number for number, so the runs repeat exactly.

## Next, waiting for Jay (asked 12/31, 10:50 PM)

1. Proposed first: the same two days again, counting the children of tied and single creatures (and how many of them live to split), to see why *stay* loses. About 40 minutes on the card.
2. Then part E2: 16 days, real against borrowed touch, both starts, about 5 hours.
