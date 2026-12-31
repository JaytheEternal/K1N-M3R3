# Spec TALL: trees that grow tall and cast shadows (build spec, 12/30/2026)

**PARKED on 12/30/2026 by the Owner. Do not build.** Spacing comes first; then evolving forests, where trees compete for light and pass on their own height and fruit. The shadow part (A3 to A5, `tall_trees.py`, `test_tall_trees.py`) is the starting point for that. The open choice between waste and fruit below was dropped, not answered. What trees turn into food today: `food-split.txt`.

Design and reasons: the design page "Taller trees for Kinmere". The Owner chose on 12/30: shadows on the open ground around a tree, and the tree keeps the light it blocks; every tree has its own full height, as in real forests; a shadow takes half the light; forests do not feel shade yet (a later study); a first look of 6 runs.
**Open, the Owner's choice:** most of the extra light ends as waste when a tree dies (about 70 %), not as fruit (30 %). This page keeps that. If the Owner wants fruit instead, the drip under `tall` is doubled (about all of the extra light then becomes fruit) and A5 and check 3 change.
Nothing here is built yet. **Reference code: `tall_trees.py`** (beside this page; it goes to `gpu/tall_trees.py` as it is), its checks: `test_tall_trees.py`. Where words and code differ, stop and ask.
Claude-Null's answer to note 41 is worked in (B2, B3, D): `reviews/41-taller-trees-design_answer_claude_science.md`. Its light and forest numbers were repeated with `study-forests.py` and agree; its numbers about creatures were not repeated. Reviewed once by Gemini on 12/30 (`PROJECTS/reviews/gemini-f09218a-20261230-220214.md`); the last section says what became of each finding.

## A. In the sim (job 1)

**A1 Setting.** One new field of `GlobeParams`: `tall`, 0 by default (0 off, 1 tall trees, 2 even shade). Not 0 needs `forests` = 1. Saves carry it; a save without it opens with 0. `put_settings` (rewind) allows it to differ. Nothing else is saved: height follows from the soil and the seed.
**A2 Height.** Each square has a full height, fixed for the world: `full_height(seed, S)`, 1 to 6 squares (half below about 2.3, one in ten above about 5). Height now = full height x how much of the soil between 0.8 and 0.4 is used up. All heights are squares x 65536.
**A3 The shadow table.** One number per square: the tree square that blocks its sun, or NONE. `blockers()` walks a straight line from the ground to the sun, half a square at a time, 48 steps at most, and stops at the first tree higher than the line. Only open squares on the day side look. Whole numbers only; the products need i64. `Tables` (cell edges, first guess) and the full heights are uploaded once. A ray leaves the loop once it is above the highest limit there is (`limit()` of 6 squares may be used in place of the highest tree now: same result).
**A4 When.** The forest ticks inside the step whose t divides by 43, after the sun has fallen. So the table is made again before the step where `(t - 1) // 43` changes, from the cover and soil on the card then, with the sun of `sun_step(t)`. The world compares (tall, (t - 1) // 43, a counter) with what the table was made for, as `_fresh_clouds()` does; the counter goes up in `reset`, `set_forest_state` and wherever cover or soil is uploaded. The key and `sun_step(t)` are worked out in Python, with floor division, never on the card. Step 0 is an interval of its own (key -1, sun of step -21), because the forest ticks inside step 0 too: steps 0 and 1 need different tables. A load, a rewind or a switch in the middle then needs no code of its own.
**A5 Moving the light.** Between `sun_planet` and the forest pass, equal to `move()`: a shaded square loses `light x share16 >> 16` (the same share a tree banks on its own square) from its light layer and from its food, split between the two foods as the sun was; the tree's store gains it. What a full store cannot take falls on the tree's own ground, split as that ground is. `sun_planet` itself does not change, and neither does the forest pass: a tree that dies in this very step drops the new light with the rest of its store.
This takes two passes, because several squares can share one tree and a full store needs the finished sum. *Give:* every shaded square takes the light from its own light layer and foods and adds it atomically to `catch` of its tree (cleared before every step). *Take:* every tree square reads its own `catch`, fills its store and lets the rest fall. Each square writes only its own light, foods and store.
**A6 Even shade** (`tall` = 2, studies only): the trees get exactly what they would get with shadows, but it is taken as an equal share from all sunlit open ground. Here the first pass only fills `catch` and sums the moved light and the light on open ground (u64); the second takes the share from each open square and gives the trees theirs. No light on open ground: the share is 0. The rounding (`gift`, under one unit a square) is added to `sun_in`.
**A7 Senses.** The light sense reads the light layer after A5, so a creature feels a shadow. Under a tree it still reads full sun, as today.
**A8 With clouds.** Clouds act inside `sun_planet`, so trees move clouded light. Nothing to do.
**A9 The books.** `error` stays 0 every step. `T.sunin` counts the light once, before it is moved; under even shade the step's `sun_in` is `T.sunin` + `gift`, so that the books close. The forest totals gain `moved` and `spilled`.
**A10 What it must not touch.** Forest growth, soil and dice; `light16`; `mult_buf` and the saved `tlight`; the cloud table.
**A11 Calls.** `world.set_tall(mode)`; `world.shadow_table()` (made fresh, then read) and `world.tree_heights()`. The CPU world has no forests, so it refuses `tall` with the other forest settings.
**A12 The switch.** `recipe.switches` offers *Tall trees* on worlds with forests, off at the start, a plain on/off value. A world with even shade does not offer it.

**Checks (all must pass before job 2)**
1. Off is today: 2 days of a natural-map world with bonds, byte for byte, every table of the save (the settings text gains `tall` = 0). This check also decides whether the cloud study's clear, luck and drifting runs may serve as "no tall trees".
2. The card's table equals `blockers()` in every square: 3 seeds, forests of 30 days, N 64 and 128, steps 0, 1, 43, 44, 1000, 2150, 3300 and 1,000,003, and straight after a switch, a load and a rewind.
3. After A5 the light layer, all foods and the stores equal `move()` for 100 steps over two forest ticks, for both modes, with a natural map and with `sun_split16`, clouds off and drifting. Also with `forest_store_max` = 30,000,000, so that many trees are full. At least one tree must die in a step in which its `catch` is not 0, on the card too. The last block of `test_tall_trees.py` shows the order of a whole step (sun, `move()`, forest tick, forest energy) and has such deaths.
4. `error` = 0 on every step of a day, both modes.
5. Save and load, and rewind, in the middle of an update, over a forest tick and over a switch: running on gives the same world byte for byte. `recipe.rerun` over on, off, on.
6. Cover and soil are the same with `tall` 0, 1 and 2.
7. Time per step with 0, 1 and 2 on a full study world. **Over 5 % slower with 1: stop and tell the Owner before any long run.**

## B. Counting (job 2; reads only)

**B1 Launch.** `bp_terrain.py --from` gains `--trees off|tall|even` beside `--clouds` and `--luck`. The new `.json` says it.
**B2 Creatures beside trees and on them.** From the films (24 looks a day, creatures per square), days 17 to 32 in four blocks of 4 days, each summed over its looks before dividing. *Open* = land squares without trees, lowlands left out. The cover at each look is not in the film: run `forest_ref.tick` on from the start save and check that it ends in the cover of the last save.
- *Distance number (main):* creatures per open square 1 and 2 squares from the nearest tree / per open square 9 or more squares away. Distance in steps from square to touching square (`nbr`).
- *Dice number:* creatures per square on old trees (soil below 0.4) in the third of the squares with the largest full height / the same in the third with the smallest. Age is then equal. The thirds are fixed once per world, from the full heights of all land squares without the lowlands, trees or not.
- *Fresh deadwood:* creatures per square on squares whose tree died within the last day / per other open square.
- *Two sides:* creatures per open square with exactly one tree beside it, tree on the side of the equator / tree on the side of the pole, for latitudes over 20 degrees north or south. Equator side = the tree's distance from the equator is smaller than the open square's, pole side = larger; a tree at the same latitude (within 0.006 of the globe's radius along the axis, as in `study-forests.py`) does not count. The sun stands over the equator, so the first kind lies in shade far more.
- A number with no squares or no creatures below the line is written as empty, never as 0, and the count says so.
- Also, without use as a result: creatures per forest square / per open square, day and night side apart.

**B3 One more day, followed** (day 33, 215 looks, as `cloud_day.py`). Places, the first that fits, read before the step: *lowland*, *night*, *under a tree*, *in a shadow* (`by` is not NONE), *bright sun*. Deaths **per creature standing there and day**, and mean speed, for grass and plains eaters and for all. Runs without shadows get the shadows `blockers()` would cast laid over them, in the counting only.
**B4 Light and waste a day:** light moved, light spilled, waste dropped by dying trees, light on open ground.
**B5 Tests.** Made-up creatures with a known answer for B2 and B3, among them none at all and a world without trees.

## C. In the picture (job 3, after job 1)

With the switch on, a tree is drawn as high as it is in the sim (the smallest at 0.3 squares, so that seedlings can be seen), and a shaded square's ground is drawn darker, with soft edges, by the same opacity slider as the forest. Off: exactly today's trees. The key on saved pictures says "tall trees: on / off". Readable on black and on white. Creatures in a shadow must stay visible (the Owner looks at this).

## D. The first look (after jobs 1 and 2; needs a study page with both bets, written before any run)

First, one day: the end saves of `mixed-clear` and `spec-clear` with tall trees switched on for day 33, against their own day 33 (as in `PROJECTS/clouds/switch-day.md`).
Then 16 days each from `s1-mixed-free` and `s1-spec-free`, plus the followed day (6 runs, 1.2 to 1.8 hours):

| Run | Trees | luck | Compared with |
|---|---|---|---|
| mixed-tall, spec-tall | tall | 0 | even shade |
| mixed-even, spec-even | even shade | 0 | the clear runs of the cloud study |
| mixed-tall-luck, spec-tall-luck | tall | 1 | tall: how much luck does in a world of tall trees |

All under a clear sky. Trees and clouds together come later, in a large world with everything on.

**Read, fixed now.** Main number: the distance number of days 29 to 32. Luck = the largest difference in any of the four blocks, of both pairs (clear and luck, tall and tall-luck) of the same world.
- *"It matters where the shade falls":* tall differs from even in the same direction in both worlds, each time by at least 0.05 and by more than twice luck. (Clear and luck of the cloud study differ by at most 0.010 in both worlds: `null-41-luck.txt`.) (Light lost beside a tree: about 19 to 20 % under tall trees, 5 % under even shade.)
- *"Richer trees draw creatures":* the dice number of tall differs from that of clear in the same direction in both worlds, each time by more than twice luck.
- Beside them, without a rule: fresh deadwood, share of waste eaters, the two sides, deaths and speed by place, B4, all creatures.
- **Not readable, whatever comes out:** "creatures like tall trees" (tall is also old, on used-up soil, with a full store; only the dice number is fair), and creatures per forest square between tall and even (the trees get the same light in both, so it should be equal anyway).
- A creature beside a tree has less food and also sees less light. These runs cannot tell the two apart. A later one-day check could.
- Two worlds give a sign, not proof.

## E. Who does what

Local team: job 1, then 2, then 3. One review of this page before job 1 and one per job after. Nothing runs on the card while a batch or another long job uses it.
Later, not here: trees with clouds; forests that feel shade (wanted by the Owner after this look); light under a tree in the senses (with sun harm).

## F. The review's findings (Gemini, 12/30)

| Finding | What became of it |
|---|---|
| 1 Step 0 underflows; use max(0, t - 1) | No bug: Python does this sum, not the card. The proposed fix would be one, since the forest ticks inside step 0. A4 says it now, and the test covers step 0 |
| 2 A6 and A9 disagree about `gift` | True. A9 names it |
| 3 Several squares write to one tree at once | True. Two passes, in A5 and A6 |
| 4 Thirds, latitudes and empty counts were loose | True. B2 |
| Test: no tree dies, no step 0, no dark world | True. All three added to `test_tall_trees.py` |
