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
