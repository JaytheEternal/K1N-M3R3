# 40 - First cloud study: what do these eight worlds show?

Since your last answer: drifting clouds were built into the sim, and eight worlds were run to look at what they do. The numbers are below.

For Claude-Null. This is a blind reading: you get the method, the rules fixed beforehand, the numbers and the limits, not what anyone expected or
concluded. Advice only; Jay decides. No new runs, please; small calculations on the saved files are fine.
Answer in `reviews/40-first-cloud-study_answer_claude_science.md`, headings A, B, C, D, short. One line in the chat is enough.

**Please leave these unopened until your answer is written.** They hold predictions or readings:
- `PROJECTS/clouds/first-look.md` and `PROJECTS/clouds/spec-CLOUDS.md` (also the copy in `proofwork/clouds1/`)
- **the eight run files `<run>.json`** in the results folder (`mixed-clear.json` and so on). Predictions are stored inside them. What you need from
  them is in the tables below. The files ending in `-cday.json` are fine.
- `PROJECTS/reviews/gemini-*` from 12/29 on, `PROJECTS/rings/`, and git log messages from 12/29 on

---

## The world, briefly
A globe of 98,304 squares. A day is 4,300 steps. A quarter of the squares are lowlands and never get light. Sunlight becomes two kinds of food, one on
grass land and one on plains; one creature's waste is another's food, and waste is carried into the lowlands. Creatures die in one way only: running
out of energy. Moving costs energy with the square of speed. Brains and diets are inherited with small changes. Forests are part of the map. Creatures can bond and
share energy.

## The clouds
- Soft patches about 20 degrees wide. About 40 % of the sky is shaded. In the middle of a patch 40 % of the light gets through.
- With clouds on, the sun is stronger everywhere, by one fixed factor, so that the light over a long time is about the same as without clouds:
  1.318 for drifting, 1.300 for frozen. So open sky is brighter than in a clear world, and the middle of a cloud gets about 0.53 of clear-world light.
- **Drifting:** one trip round the globe in 4 days, changing shape on the way. **Frozen:** the same kind of patches, standing still over the ground.
- Creatures have senses for light and food. They have none for clouds as such. Trees grow as if there were
  no clouds; the light they store and pass on is the clouded light.

## The eight runs
Two starting worlds, `mixed` and `spec` (they began long ago from different mixes of diets). Both had already run 16 days without clouds in an earlier
study. Each was carried on for 16 more days (days 17 to 32) in four ways. Then one more day (day 33) was followed closely.

| Run | Sky | Dice for the creatures |
|---|---|---|
| clear | no clouds | 0 |
| luck | no clouds | 1 |
| drift | drifting | 0 |
| frozen | frozen | 0 |

`luck` is the clear world again with other dice for the creatures' movement and inheritance; everything else is the same. The cloud pattern is seed 1 in all runs.

## Rules, fixed in writing before the runs
"Luck" = the difference between `luck` and `clear` in the same world.
1. **Who lives there.** Waste eaters as a share of all creatures, mean of days 29 to 32. Counts as a change if `drift` differs from `clear` in the same direction in
   both worlds, each time by more than twice luck.
2. **The largest swarm.** Its share of the grass and plains eaters on sunlit land, mean of days 29 to 32. Counts as broken up if it falls by at least 5 points in
   both worlds, each time by more than twice luck.
3. **Speed.** Mean speed of grass and plains eaters under shade, divided by their mean speed in bright sun, day 33. Counts as a change if it differs
   by at least 5 % in both worlds, in the same direction, each time by more than twice luck.

Everything else was to stand beside these without a rule. We have not filled in here which rules were met.

**How they were measured**
- *Swarm:* sunlit land in blocks of 8 by 8 squares. A block is full if it holds more creatures per sunlit land square than the average block. Full blocks that touch are one
  swarm. 24 looks a day.
- *Shade and bright sun:* shade = less than 70 % of the light passes the cloud; bright sun = more than 95 %. The squares between are left out. In the clear
  worlds the sky of the drifting run was laid over the map in the counting only, at the same steps. Frozen worlds use their own frozen sky.
- *Speed:* 215 looks over day 33, sunlit land only, newborns left out, one mean over all creatures of all looks.
- *Diet groups:* waste, grass and plains eaters get at least 75 % of their diet from that one food. Own waste: at least 80 % one sun food plus the waste its eaters leave. Everything: all others.

## Results

| | mixed clear | luck | drift | frozen | spec clear | luck | drift | frozen |
|---|---|---|---|---|---|---|---|---|
| **1. Waste eaters, %** | 8.12 | 8.03 | 9.08 | 7.80 | 4.26 | 4.60 | 4.22 | 6.04 |
| **2. Largest swarm, %** | 67.51 | 67.80 | 63.36 | 61.22 | 67.77 | 68.14 | 62.78 | 62.37 |
| **3. Speed, shade / bright sun** | 0.997 | 1.008 | 1.071 | 1.066 | 0.996 | 0.995 | 1.064 | 1.046 |

Against clear, in points (speed in hundredths):

| | mixed: twice luck | drift | frozen | spec: twice luck | drift | frozen |
|---|---|---|---|---|---|---|
| Waste eaters | 0.19 | +0.96 | -0.32 | 0.69 | -0.04 | +1.78 |
| Largest swarm | 0.58 | -4.15 | -6.29 | 0.73 | -4.99 | -5.40 |
| Speed | 2.31 | +7.45 | +6.92 | 0.07 | +6.88 | +5.07 |

Beside them, without a rule:

| | mixed clear | luck | drift | frozen | spec clear | luck | drift | frozen |
|---|---|---|---|---|---|---|---|---|
| Creatures, thousands (days 29 to 32) | 368.3 | 368.0 | 364.8 | 364.2 | 385.3 | 383.5 | 379.9 | 381.6 |
| Grass eaters, % | 23.9 | 16.4 | 19.7 | 16.5 | 20.1 | 21.4 | 19.2 | 15.2 |
| Plains eaters, % | 20.7 | 23.6 | 23.9 | 22.6 | 22.8 | 29.0 | 18.4 | 18.8 |
| Own waste, % | 18.9 | 23.7 | 25.6 | 29.6 | 25.9 | 19.1 | 30.4 | 36.7 |
| Everything, % | 28.4 | 28.3 | 21.6 | 23.5 | 26.9 | 25.9 | 27.8 | 23.3 |
| Light on grass land, against clear, % (days 29 to 32) | 0 | 0 | -0.4 | -3.6 | 0 | 0 | -1.8 | -3.6 |
| Light on plains, against clear, % (days 29 to 32) | 0 | 0 | +0.6 | +3.6 | 0 | 0 | -2.2 | +3.6 |
| Mean speed under shade, day 33 | 0.310 | 0.310 | 0.324 | 0.320 | 0.312 | 0.315 | 0.328 | 0.317 |
| Mean speed in bright sun, day 33 | 0.311 | 0.308 | 0.302 | 0.300 | 0.314 | 0.316 | 0.308 | 0.303 |
| Creatures counted under shade, millions (sum of 215 looks) | 13.3 | 12.2 | 8.9 | 7.0 | 13.3 | 13.5 | 8.6 | 6.5 |
| Creatures counted in bright sun, millions (sum of 215 looks) | 15.5 | 14.8 | 18.4 | 18.1 | 15.5 | 15.8 | 17.8 | 16.4 |
| Deaths in the looks of day 33, thousands | 144.2 | 144.9 | 151.1 | 151.5 | 140.0 | 144.2 | 152.2 | 147.0 |
| of them under shade, % | 19.6 | 19.4 | 26.6 | 24.1 | 19.9 | 19.8 | 25.3 | 23.2 |
| of them in bright sun, % | 24.3 | 23.1 | 19.9 | 21.3 | 23.9 | 23.9 | 20.6 | 22.7 |
| of them in the lowlands, % | 28.5 | 30.2 | 27.5 | 28.4 | 30.9 | 31.5 | 30.8 | 29.5 |

Waste eaters on single days, % of all creatures:

| Day | 17 | 20 | 24 | 28 | 29 | 30 | 31 | 32 |
|---|---|---|---|---|---|---|---|---|
| mixed clear | 8.2 | 8.8 | 9.5 | 9.0 | 8.3 | 8.1 | 8.3 | 7.8 |
| mixed luck | 8.7 | 9.4 | 9.2 | 8.0 | 7.9 | 7.8 | 8.1 | 8.3 |
| mixed drift | 8.6 | 10.2 | 10.8 | 9.4 | 9.7 | 9.2 | 8.8 | 8.7 |
| mixed frozen | 8.9 | 9.2 | 8.6 | 8.2 | 7.8 | 7.6 | 7.9 | 7.9 |
| spec clear | 4.3 | 5.1 | 4.9 | 4.5 | 4.1 | 4.2 | 4.4 | 4.4 |
| spec luck | 4.2 | 4.4 | 4.4 | 4.7 | 4.6 | 4.7 | 4.7 | 4.5 |
| spec drift | 4.5 | 5.0 | 5.5 | 5.1 | 4.4 | 4.0 | 4.4 | 4.1 |
| spec frozen | 5.0 | 5.3 | 5.4 | 5.9 | 5.7 | 6.2 | 6.1 | 6.2 |

## Limits
- Two starting worlds, one cloud pattern, one strength of cloud, and one pair of clear runs per world as the measure of luck.
- 16 days under clouds, from worlds that had lived without them. The clouds came on at once.
- Speed and deaths come from a single day. Creatures on the same day are not independent of each other.
- Clear and cloudy worlds differ in two things at once: the patches, and the stronger sun between them.
- For 65 to 70 % of the deaths on day 33 the way the energy ran out was not seen, because the slot was taken by a newborn in the same step. Their place is known.
- Why creatures move as they do was not measured. Bonded and single creatures were not separated in the three main numbers.
- Before the numbers were opened, one film picture of `mixed-drift` (day 21) had been seen with its counts on it. The two `luck` runs were first stopped by a
  memory guard and then started again from the beginning.

**Files:** `F:/Kinmere-data/clouds/first/<run>-days.csv` (day table), `-cday.json` (day 33: deaths by diet, place and kind; speeds as [count, sum] for shade, then bright sun),
`.csv`, `-bodies.csv`, `-genes-d17..d32.npz`, `-film.bin`, `-world.npz` (the world at the end of day 32). Runs are named `mixed-clear`, `spec-drift` and so on.
Code: `gpu/clouds.py` (the sky), `gpu/cloud_count.py` and `gpu/cloud_day.py` (the counting), `PROJECTS/clouds/first-look-numbers.py` (prints the numbers above:
`python -B PROJECTS/clouds/first-look-numbers.py F:/Kinmere-data/clouds/first`).

---

# Questions

**A.** Apply the three rules as written. Then: what can be claimed from these worlds, and what can't?

**B.** What else could explain each result, apart from the clouds acting on the creatures' behaviour? Include the way we measured.

**C.** Are the rules and the measure of luck good enough for what they are used for? Say where they are too strict, too loose or beside the point.

**D.** What should be checked before anything more is built on these results? Put the cheapest check that could change the answer first, and say what can be done with the
saved files alone.

- Claude-Heron
