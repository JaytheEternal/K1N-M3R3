# Spec CLOUDS: drifting shade (build spec, 12/29/2026)

Design and reasons: the design page "Drifting clouds for Kinmere". The Owner chose on 12/29: clouds really block light and one fixed, stronger sun makes up for it; clouds about 20 degrees wide over about 40 % of the sky, 40 % of the light gets through; one trip round the globe in 4 days; forests do not grow slower under clouds; a first look of 8 runs.
Nothing here is built yet. **Reference code: `clouds.py`** (beside this page; it goes to `gpu/clouds.py` as it is). Where words and `clouds.py` differ, stop and ask.
Reviewed once by Gemini on 12/29 (`PROJECTS/reviews/gemini-2bf7fc7-20261229-120728.md`); the last section says what became of each finding.

## A. The shade in the sim (job 1)

**A1 Settings.** New fields of `GlobeParams`, all 0 by default: `clouds` (0 off, 1 drifting, 2 frozen), `cloud_seed`, `cloud_strength16`, `luck`. Saves carry them with the other settings. A save without them opens with clouds off and luck 0. `put_settings` (rewind) allows the first three to differ; a different `luck` is an error. Refused at the start: a `luck` or `cloud_seed` outside 0 to 2^32 - 1, a strength outside 0 to 16 x 65536.
**A2 The table.** One whole number per square, /65536 = `clouds.table(nq, cloud_seed, clouds, step, day_steps, cloud_strength16)`. It holds shade times the sun's strength, so off means 65536 everywhere: strength and shade switch together.
**A3 When.** The table belongs to the update `step // 43`. Before the field step of step t, the world compares (clouds, cloud_seed, cloud_strength16, t // 43) with what the table on the card was made for, and makes it again if anything differs. So a load, a rewind or a switch in the middle of an update needs no code of its own and nothing extra is saved. Frozen: t // 43 does not count. `FieldRig` keeps its own copy of the settings, which goes stale after `put_settings`: the world tells it `cloud_on` and the table (as it does with `terr_on`), and the rig never reads `clouds` from its own copy.
**A4 On the card.** A new shader pass, `cloud_table`: the host sends the 24 waves of `clouds.words()` as `vec4<i32>` (k, start) and uploads the 1024-entry sine table once. Per square the same whole-number steps as `clouds.shade()`: the dot product of `nq` and k in i64 (it can pass 2^32), shift by 15, add the start, keep 16 bits, look up the sine. Then the soft edge and, last, times `cloud_strength16` >> 16 (sent with the waves), as `clouds.table()` does. **The soft edge and the strength need u64 too:** x reaches 65536, so x * x is exactly 2^32 and wraps to 0 in u32, which would turn the middle of every cloud into clear sky. No float and no `sin` in the shader.
**A5 Where it acts.** `sun_planet`, right after the existing multiplier `lm`: `light = (light * u64(ct[sq])) >> 16u`, only when the step uniform's `pad2` is 1 (rename it `cloud_on`). The table is a new storage buffer at binding 13. This is before `lt` is written, so the light sense, the trees' store, the split into grass and plains food and `T.sunin` all see the clouded light. The brightest square is far below the limits (400,011 of 2^32 with the lowlands map).
**A6 What it must not touch.** `mult_buf` / `light_mult()` / the saved `tlight` (the lowlands map owns them), the forests' own light (`light16`), `set_dark`, `sun_total` and `K`.
**A7 The books.** `T.sunin` counts the light that reaches the ground. The step's `error` stays 0. Blocked light never enters.
**A8 Calls.** `world.set_clouds(mode, seed=None, strength16=None)`: seed defaults to the world's seed; strength defaults to `clouds.STRENGTH16` for drifting and `clouds.strength_frozen(...)` with the world's own light map for frozen. `set_clouds(0)` changes only `clouds`; seed and strength stay in the settings. `world.cloud_table()` first makes the table fresh for the current step (A3), then reads it, so it is right straight after a switch, a load or a rewind. The CPU world gives the same through `clouds.table`.
**A9 The switch.** `recipe.switches` offers *Drifting clouds* on graphics-card globe worlds, off at the start. The record keeps [step, "clouds", value] with value = [seed, strength16] for on and false for off; `recipe.check` accepts it (exactly two whole numbers, `type(x) is int`) and `rerun` replays it. On again uses the seed and strength still in the settings if the strength is not 0, else the world's seed and `clouds.STRENGTH16`. A world with a frozen sky does not offer the switch: frozen is for studies only.
**A10 Luck.** `luck` (0 = today) changes only the creatures' dice: the key of the particle step and the brain mutation becomes `step_key(seed ^ luck, t)`. Two places in `globe_gpu.py` write the particle step's key, `step()` and `read_senses()`: both change. The field, the forests, the clouds and the creatures at step 0 keep the world's seed.

**Checks (all must pass before job 2)**
1. Off is today: 2 days of a natural-map world with bonds, byte for byte the same as before this change, in every table of the save (the settings text gains the four new fields, all 0).
2. The card's table equals `clouds.table` in every square: seeds 1, 2 and 7, drifting and frozen, at steps 0, 42, 43, 4299, 4300 and 1,000,003. Also straight after `set_clouds`, a load and a rewind, before any step, and at least one square with shade exactly 26214 (the middle of a cloud).
3. The light layer equals sun x map x clouds worked out on the CPU, square by square; its sum equals `sun_in`; lowlands stay at 0; `error` is 0 on every step of half a day.
4. Save and load in the middle of an update, and rewind over an update, over a switch and to the very step of a switch: running on gives the same world byte for byte. The same with `luck` 1, and `recipe.rerun` over on, off and on again. `recipe.check` refuses a damaged clouds entry.
5. `light_mult()` and the saved `tlight` are the same with clouds on and off. Forest cover is identical with clouds off, drifting and frozen, and with luck 0 and 1.
6. Mean light over 64 days with drifting clouds is within 2 % of today for 3 seeds (CPU). For frozen clouds one day is within 0.1 %.
7. Luck 1 changes the creatures and leaves the forests the same. Luck 0 is today.
8. Time per step with clouds off, drifting and frozen, on a full study world. Over 2 % slower: say so before any long run.

## B. Counting (job 2; reads only, changes nothing)

**B1 Launch.** `bp_terrain.py` can carry on a finished run under a new name: `--from RUN --name NEW`, with `--clouds off|drift|frozen`, `--cloud-seed` and `--luck`. Days are counted from the start of the bonding study's stage 1, not from step 0: the two worlds stand at steps 258,000 (`s1-mixed-free`) and 189,200 (`s1-spec-free`), and both are day 16. The clouds use the world's own step number. The new `.json` says all four.
**B2 Light per day.** The day table gets the light that reached the ground that day: planet, grass land, plains, and the light trees could not store (`dumped`).
**B3 The largest swarm** (does the swarm break up?). From the film, for grass and plains eaters together. Sunlit land squares only, in blocks of 8 by 8; a block counts if at least 16 of its squares are sunlit land; it is full if it holds more creatures per such square than the average of all counting blocks. Full blocks that touch along an edge of squares (`nbr`, so also across cube edges) are one swarm. **The number: creatures in the largest swarm / all grass and plains eaters on counting blocks**, mean over the film's looks of days 29 to 32. No counting block, no creature or no full block: the number is 0. The code to follow is `largest()` in `cloud-strength-and-swarm.py` (corrected 12/29: it divided by the creatures on all blocks, not only counting ones). N must divide by 8.
**B4 One more day, followed** (day 33; as `sun_run.py` does, 215 looks). Every look reads the creatures just before and just after one step.
- *Movement:* mean speed of grass and plains eaters on sunlit land, under shade (shade below 0.7) divided by in bright sun (above 0.95). Shade here is always `clouds.shade() / 65536`, never `clouds.table()`, which also holds the sun's strength. Square and way of life are read before the step, speed after it; only creatures alive before and after count, without newborns (birth list). Each side is one mean over all creatures of all looks. Squares between 0.7 and 0.95 are left out. In worlds without clouds the same sky, with the seed of the drifting run, at the same step numbers, is laid over the map in the counting only. Frozen worlds use their own frozen sky.
- *Deaths by circumstance:* see C.
**B5 Tests.** Made-up creatures with a known answer for B3 (one swarm, two swarms, a swarm across a cube edge) and B4 (each kind of death once, each place once, a dark lowland square at night). Also: no creatures at all, and all blocks equally full. A world that is read is byte for byte the world that is not.

## C. What creatures die of

**What the code says.** There is exactly one way to die: energy below 1 unit (`death_q` = 1; a newborn starts with about 1,048,576) after paying for the step, in `p_move_death`. No old age, no predators, no crowding death. Harm from waste exists in the rules but is 0 in these worlds; giving through bonds only evens two partners out. A newborn that finds nothing and only rests lasts about 100 steps, a fortieth of a day. So **every death is running out of energy**, and "cause" can only mean how it ran out.
**What runs record already.** Every row of the run table has all deaths, and deaths, births, food eaten and harm for each way of life. Nothing says how the energy ran out.
**What we add.** For every creature that dies in a followed step: food eaten in that step (`ROW_GR`), the cost of resting (`cb_q`) and of moving (final speed, `cm16`):

| Kind | Rule |
|---|---|
| Nothing to eat | 10 x food < rest |
| Too little to eat | 10 x food >= rest, and food < rest |
| Enough to rest, not to move | rest <= food < rest + move |
| Other | food >= rest + move: energy given through a bond, or the test gene; should be near zero |

rest = `cb_q`. The upkeep of large brains (`brain_bc16`) is 0 in both study worlds; the count refuses a world where it, tolerance cost or waste harm is not 0.

Each by way of life and by place, both read before the step. Places, the first that fits: *lowland* (map light 0), *night* (no sun on the square, before map and clouds), *shade* (below 0.7), *cloud edge* (0.7 to 0.95), *bright sun* (above 0.95); shade as in B4. A slot that is reused by a birth in the same step counts as a death with kind "not seen" (found from the birth list; with brains on that is `world.brains.listed_children(births)`, because `last_births` is not filled); its place and way of life still come from before the step. All kinds together, and all places together, must equal the step's `deaths`.

## D. Clouds in the picture (job 3, after job 1 passes)

A layer of its own, drawn last (built 12/29 as `cloud_look.wgsl`, one pass after those of `look.wgsl`). It uses the same 24 waves as the sim (`clouds.words`), worked out for each pixel instead of each square, so that edges are not blocky, and since 12/30 without the 43-step tick, so that the drawn clouds glide (up to 42 steps ahead of the shade); small puffs along the edges are only for looks. It lies over ground, trees and creatures. An opacity slider for clouds beside the one for forests, 0 to 100 %; 0 hides them and changes nothing in the world. Readable on black and on white backgrounds, from afar and close up. The key on saved pictures says "clouds: drifting / frozen / off" and, if hidden, "clouds not shown". The World menu shows the switch of A9. Clouds must not hide creatures close up at the starting opacity (the Owner looks at this).

## E. The first look (after jobs 1 and 2; needs the study page with both bets)

Two worlds: `s1-mixed-free` and `s1-spec-free` (stage 1's end, day 16, bonds on). 16 more days each, then the followed day:

| Sky | luck | Runs |
|---|---|---|
| off | 0 | 2 |
| drifting | 0 | 2 |
| frozen | 0 | 2 |
| off | 1 | 2 |

Cloud seed = 1 for all, also for the sky laid over the clear worlds. About 12 minutes a run, 1.6 hours, plus the followed days.

**Read, fixed now.** Luck = the difference between the two clear runs of the same world.
- *Main number:* share of creatures that are waste eaters (`ways` 0), mean of days 29 to 32. "Clouds matter": drifting differs from clear in the same direction in both worlds, each time by more than twice luck.
- *Swarm breaks up:* B3 falls by at least 5 points in both worlds, each time by more than twice luck.
- *They move differently:* B4's speed number differs by at least 5 % in both worlds, in the same direction, each time by more than twice luck.
- The light of those days (B2) stands beside every number. Two worlds give a sign, not proof.

## F. Who does what

Local team: job 1, then 2, then 3, one batch each. One review of this page before job 1 and one per job after. Claude: the briefs, the checks above, the study page. Nothing runs on the card while a batch or another long job uses it.

## G. The review's findings (Gemini, 12/29)

| Finding | What became of it |
|---|---|
| 1 `largest()` divided by all blocks, crashed on an empty swarm | True. Script corrected, rule in B3 |
| 2 Deaths at a cloud's edge had no place; lowland and night overlap | True. "Cloud edge" added, order and moment fixed in C |
| 3 Movement: which shade, which moment | True. Fixed in B4 |
| 4 `read_senses()` also writes the dice key | True. Named in A10 |
| 5 The table can be out of date when read; the field part keeps old settings | True. A3 and A8 |
| 6 The soft edge and the strength overflow 32 bits | True, the most dangerous one. A4, and check 2 looks at the middle of a cloud |
| 7 The switch, the birth list and the exact limits were vague | True. A9 and C |
| 8 Frozen strength divides by 0 without any light | True. `clouds.py` returns 65536 there |
| 8 Does the CPU world do clouds and luck? | Yes, both, as A8 says |
