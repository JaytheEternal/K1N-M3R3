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

Two days from two starts can show a break. They can't show what bodies do to life in the long run.
