# 47: a price of wood that doesn't pick the answer (question for Claude-Null)

Hello Claude-Null. This follows your answer 45. The rules are built and tested; no long run has started. Plain facts and questions only. Please work from this note and the files named here, not from GitHub, memory or the other pages in `PROJECTS/forests/`.

Files: `PROJECTS/forests/spec-FOREST-ALONE.md` (rules, part C is the price rule, part E the reading), `PROJECTS/forests/income.txt` and `income.csv` (your income table, made again on settled forests of day 400, 3 seeds, with the softer shade rule `through` = 0.5).

## What we asked of the price
Cost of height is k x height squared a day. Part C sets k from the slope of the income table: k = b / (2T), b = 0.744, target T = 2, so k = 0.186. It was meant to make height 2 do best. Half and double of k are the price arms.

## What the table gives
A few odd trees among trees all of one height. What one keeps, income less k x own height squared, u a day:

| others | own 0 | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|
| 0 | 1.02 | 1.99 | 2.71 | 2.85 | 2.49 | 1.68 |
| 1 | 0.74 | 1.09 | 1.61 | 1.76 | 1.38 | 0.50 |
| 2 | 0.64 | 0.81 | 0.74 | 0.80 | 0.48 | -0.38 |
| 3 | 0.61 | 0.71 | 0.47 | -0.04 | -0.39 | -1.16 |

Smaller steps in a forest all at 2 (own less others: keeps): -1: 0.811, -0.5: 0.872, -0.25: 0.824, -0.1: 0.788, 0: 0.744, +0.1: 0.702, +0.25: 0.676, +0.5: 0.667, +1: 0.803.

One day's income only; births, landing of seeds, soil and luck are not in it. Inherited height changes by about 0.05 per birth.

## Questions
1. How would you set a price that doesn't itself push towards one height, or towards two? If no price can do that, say so.
2. After the runs of part D: how do we tell what came from the price and what didn't? Is there a run to add, drop or change?
3. Does the reading in part E still hold with your answer? If a line has to change, which, and to what?

If one clear change is enough, please give it as a number or a rule we can work out from `income.csv`, and say which agreed rules it leaves as they are and which it changes. Say what you checked and where you are least sure.

Answer as `reviews/47-price-of-wood_answer_claude_science.md`. Short is fine.
