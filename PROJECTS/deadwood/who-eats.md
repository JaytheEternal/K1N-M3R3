# Who eats the waste of dead trees?

Asked 12/30 after Jay's remark that waste eaters and creatures that eat everything seem to have a built-in advantage. Reading and replaying only, no rule changes.
**Everything in this section was fixed before any result was looked at.** One world of each kind: a sign, not proof.

## How it is counted
Two days from the end saves of `mixed-clear` and `spec-clear` (day 32 of the cloud study), clear sky, every step, every creature (`tally.py`, `who_eats.py`, tables by `who_eats_read.py`).
The first half day only teaches the count who has been in a lowland. The day after it is the day counted. The last half day lets the last events run out.
The counts must match the sim's own books at every step: energy eaten, energy written, waste carried to the lowlands, deaths, energy dropped by dead trees. The forest is worked out ahead with `forest_ref.py` and must equal the world's at the end.

- **Ways of life:** the five of the viewer. "Own waste" is also split: creatures whose sun food alone is 65 % or more of the diet are *nearly grass* or *nearly plains* eaters.
- **Places,** the first that fits: lowland, tree square, square whose tree died within the last day, other land. **Night:** the sun is below the horizon there in the middle of the 43 steps between two forest updates.
- **Food:** channel 0 grass, 1 waste of the first kind (dead trees, dead creatures, droppings), 2 plains, 3 waste of the second kind.

1. **Who eats what:** energy eaten by channel, way of life, day or night, place. Beside it what creatures write per channel, what is carried to the lowlands, and what dead trees drop.
2. **Lowlands:** the trees' drop by distance from the nearest lowland (0-3, 4-7, 8-15, 16+ squares). On each square where a tree died: who eats channel 1 there in the next half day. Waste eaters are split into those that stood in a lowland within the last half day (or whose parent did) and the others.
3. **Falling trees:** all squares within 2 steps of the dead tree, from 43 steps before to 430 after the fall. Compared with one standing tree per fall that does not die in that time, picked by dice among those with the same soil (within 0.02), the same side of the planet (day or night) and about the same number of trees within 2 steps (0-4, 5-8, 9 or more). Falls without a match are left out and counted.
   Per creature there: energy eaten, births, deaths; and arrivals = change in number - births + deaths. **A way of life gains** if its energy eaten per creature and its births per creature are both higher than at the standing trees over the 430 steps, by more than twice the standard error over falls. The 43 steps before the fall show whether the two groups were alike to begin with.
4. **Labels:** how many "own waste" creatures are nearly grass or plains eaters; the mean diet of those present, born and dying near falls and near standing trees.

## Results (12/30/2026, written after the runs)

One day of each study world, replayed step by step; every count equalled the sim's own books at every step. Full tables: `mixed-tables.txt`, `spec-tables.txt`.
One world each: a sign, not proof. The day 75 world from the Owner's screenshot was not saved, so it is not in here.

**1. How much waste there is (% of a day's sunlight).**

| | mixed, seed 1 | spec, seed 7 | estimate before |
|---|---|---|---|
| dropped by dead trees (all into waste 1) | 7.6 | 6.1 | 6.5 |
| written by creatures, all four foods | 63.2 | 66.4 | |
| the same as a share of all they ate | 38.8 | 39.9 | 40 |
| waste 1 written by creatures | 21.9 | 22.9 | |

The 40 % holds as a share of what creatures eat, not of the sunlight: food is eaten more than once, so all meals of a day add up to 163 and 167 % of its sunlight.

**2. Lowland waste eaters and the waste of dead trees.** By rule, half of the waste that creatures write is carried to the lowlands; the waste of dead trees is not carried, it only spreads to neighbouring squares.
Of the waste 1 eaten on the square of a dead tree in the next half day, waste eaters ate 2.3 % (mixed) and 2.1 % (spec); within 3 squares of a lowland 6.8 and 5.0 %; 16 or more squares away 0.7 and 0.6 %.
Everything eaters ate 43 and 38 %, own-waste creatures 32 and 41 %, grass eaters 20 and 15 %.
16 to 19 % of the drop lies within 3 squares of a lowland, about a third 16 or more squares away. Only about 0.43 of the drop is eaten on its own square in that time; where the rest goes was not traced.
The split "lately in a lowland or not" does not separate anything: at the eight checks from the counted day on (spec), at most one waste eater of about 15,000 had no visit in the last half day, counting the visits of its parent line. Waste eaters are lowland families, also the few found far away.

**3. Who gains when a tree falls.** Within 2 squares, 430 steps after, against matched standing trees; in brackets the standard error. All five gain by the rule fixed beforehand (food and births per head both above by more than two standard errors).

| | food per head, mixed | spec | births per head, mixed | spec | share of the creatures there | share of the extra waste 1 eaten |
|---|---|---|---|---|---|---|
| waste eaters | 1.84 (0.05) | 1.63 (0.06) | 2.85 | 2.54 | 2 / 2 % | 3 / 2 % |
| everything | 1.53 (0.01) | 1.52 (0.02) | 2.46 | 2.45 | 36 / 33 % | 46 / 41 % |
| own waste | 1.41 (0.02) | 1.40 (0.01) | 2.33 | 2.40 | 29 / 36 % | 33 / 41 % |
| grass eaters | 1.37 (0.02) | 1.32 (0.02) | 2.49 | 2.55 | 22 / 16 % | 17 / 14 % |
| plains eaters | 1.04 (0.02) | 1.09 (0.02) | 1.56 | 1.72 | 11 / 14 % | 2 / 3 % |

In the 43 steps before the fall no way of life differed from the standing trees by more than about two standard errors.
Falls also open the ground to the sun, so not all of the gain is waste. A gain near a fall does not say that a way of life grows in the world because of falls; that needs runs with and without them.

**4. Labels.** Of the own-waste creatures 37 % (mixed) and 56 % (spec) are nearly grass eaters, 37 and 31 % nearly plains eaters; only about a quarter and an eighth are the even mix the name suggests.
The nearly-grass ones gain like grass eaters (1.44 and 1.42), the nearly-plains ones more than plains eaters (1.33 and 1.32).
In mean diets the change is small: those born near falls eat 1.6 and 1.2 points more waste 1 than those born near standing trees.
