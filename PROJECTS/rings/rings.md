# Who lives over the forest at night? (big cloud world, N 200, seed 2)

## Jay's prediction
Said by Jay on 12/30/2026 at 8:10 AM ET, written down here before any result of the replay was read. The counts of the
16 saves (section 1) were already known and told to Jay; the replay (sections 2 and 3) was still running.

1. The creatures around the forest at night are different ones, but of the same or similar types.
2. The ones that don't survive the night are the ones that stray too far from the forest.
3. Not seen by Jay, so open: what happens after sunrise.

Updated guess for the steering test (section 4), said by Jay at 9:05 AM ET the same day: "Perhaps not choosing, more likely its just
who remains when the night arrives"; evolution steers them towards what helps them survive or procreate. The steering result
had been in for about a quarter of an hour by then, but Jay had not been told.

One world, so this says what happened here, not a rule. Nights are 0 to 12 hours after sunset of a 24-hour world day.

## 1. Do creatures gather on the ring-shaped forest at night? Yes
`extract_rings.py`, `gather.py`: 16 saves, day 37 to day 291, night side, lowlands left out. Creatures per square,
1.0 = the average land on the night side:

| | mean | lowest | highest |
|---|---|---|---|
| on trees | 2.14 | 1.61 | 3.02 |
| 1 to 8 squares from a tree | 0.76 | 0.63 | 1.09 |
| farther | 0.22 | 0.15 | 0.32 |
| on trees, day side | 0.87 | 0.76 | 0.94 |

It is strongest on the oldest trees (2.9) and where trees have just died (2.0; a dead tree drops its store as waste).
13 of the 16 saves fall on whole days, so they show the same half of the world.

## 2. Jay's predictions (`replay.py`, `jay.py`, `follow.py`, `patch_types.py`)
Replay of the save at step 157147 for four days, looked at every 43 steps. Check: the forest is identical to the later save
at step 172000, and 98.5 % of the filled places hold the same way of life there, 18 steps apart.

**Strayers die: yes.** Dead within 43 steps, creatures that had been on trees earlier in their life, 1 to 11 hours after sunset:
on trees 17 %, 1 square away 30 %, 2 squares 40 %, 3 to 4 squares 48 %, 5 to 8 squares 52 %, 9 to 14 squares 41 %,
15 or more 29 %. The fall at the end is not explained here. Per 100 creatures and 43 steps at night there are
(births counted as new creatures alive at the next look) 26 births and 18 deaths on trees, 18 and 31 within 8 squares, 0.2 and 33 farther away.

**Different creatures: yes.** Of the creatures on trees at night, 0.6 % are still alive one day later (lowland: 29 to 32 %).

**Same types: only partly.** The leading way of life of a patch (10 by 10 squares) is the same one night later in 62 %, against
56 % for other patches on the same kind of ground, so most of it is the ground. On trees at night: 47 % eat their own waste, 32 % eat everything.

**The same families stay on a ring: mostly no.** Of the creatures on trees one night later, 38 to 46 % descend from creatures
that were on trees, 21 to 38 % from lowland creatures, and only 13 to 14 % from an ancestor within 10 squares. Four starts, overlapping in time.

**After sunrise** (half a day after the group was fixed), offspring alive per creature of the group, over the four starts:
trees 10.6 to 16.5, near 4.7 to 8.5, far 1.7 to 3.2, lowland 2.9 to 4.2 (the creatures of the group themselves are not counted). But only about 5 % of the tree creatures have any offspring left by then.
A day after the start it is down to 1.3 to 2.2 per tree creature.

## 3. Why rings?
`gpu/forest_ref.py`: a square with trees loses a quarter of its soil a day; at soil 0.3 the trees die (4 to 5 days). Bare ground
refills and allows trees again from 0.8 (about 6 days). New trees come almost only next to trees. So a forest spreads outward and leaves
resting ground behind it: a ring. When the middle has recovered, a new ring can start inside the old one. Measured: 81 % of the tree squares
still have trees after one day, 24 % after four. A ring also feeds at night: trees store half of the sunlight and drip it
back day and night, which bare ground cannot do.

Pictures: `rings-night.png` (step 157663, 8 steps after Jay's), `rings-stray.png`; made by `pictures.py`.

## 4. Do they steer towards the trees, or only survive there? They lean towards them
`steer.py`: 240 steps from the save, looked at every 4 steps, so that few die between two looks (1.5 % on the trees, 2.4 % beside them).
Creatures at the edge of the forest that cross it within 4 steps:

| | from just outside, in | from just inside, out |
|---|---|---|
| night | 35.2 % | 29.8 % |
| day | 30.7 % | 34.7 % |

Counting every death on the trees as a leaver gives 31.3 %, still less than 35.2 %. They leave their square equally often day and night (80 to 82 %).
By day the lean turns around. So both work together: a lean towards the forest at night, and strayers dying. The lean may follow the food
that the trees drip and not the trees: the creatures can sense both, and this test does not tell them apart. One stretch of 240 steps.
Creatures that died count as not crossing in both columns. `steer.py` told creatures apart by two diet genes in this run; it uses all eight now.

## 5. Rings in worlds without clouds
Jay's sighting, said at 9:15 AM ET on 12/30/2026, written down before this check: the rings were there in worlds before clouds too,
"a feature in every world ive observed so far".

`noclouds.py`, only reading saves that already existed: **yes.** 26 saves of 21 worlds without clouds (5 seeds, so 5 different forests; day 6 to 49;
with and without lowlands). Night side, on trees, 1.0 = the average land there: middle 2.05, lowest 1.50, highest 3.14. More than the average land in
26 of 26, more than land far from trees in 26 of 26. On the day side 0.81 to 0.99. The forest rule, and so the ring shape, is the same in all of them.

Reviewed by Gemini (gemini-4-hydrogen) on 12/30/2026: the offspring count, a smear of lowland creatures over the coast in the first picture
and two missing bars in the second were fixed after it.
