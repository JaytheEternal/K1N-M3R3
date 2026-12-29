# Spec CLOUDS: drifting shade (build spec, 12/29/2026)

Design and reasons: the design page "Drifting clouds for Kinmere". The Owner chose on 12/29: clouds really block light and one fixed, stronger sun makes up for it; clouds about 20 degrees wide over about 40 % of the sky, 40 % of the light gets through; one trip round the globe in 4 days; forests do not grow slower under clouds; a first look of 8 runs.
Nothing here is built yet. **Reference code: `clouds.py`** (beside this page; it goes to `gpu/clouds.py` as it is). Where words and `clouds.py` differ, stop and ask.

## A. The shade in the sim (job 1)

**A1 Settings.** New fields of `GlobeParams`, all 0 by default: `clouds` (0 off, 1 drifting, 2 frozen), `cloud_seed`, `cloud_strength16`, `luck`. Saves carry them with the other settings. A save without them opens with clouds off and luck 0. `put_settings` (rewind) allows the first three to differ.
**A2 The table.** One whole number per square, /65536 = `clouds.table(nq, cloud_seed, clouds, step, day_steps, cloud_strength16)`. It holds shade times the sun's strength, so off means 65536 everywhere: strength and shade switch together.
**A3 When.** The table belongs to the update `step // 43`. Before the field step of step t, the world compares (clouds, cloud_seed, cloud_strength16, t // 43) with what the table on the card was made for, and makes it again if anything differs. So a load, a rewind or a switch in the middle of an update needs no code of its own and nothing extra is saved. Frozen: t // 43 does not count.
**A4 On the card.** A new shader pass, `cloud_table`: the host sends the 24 waves of `clouds.words()` as `vec4<i32>` (k, start) and uploads the 1024-entry sine table once. Per square the same whole-number steps as `clouds.shade()`: the dot product of `nq` and k in i64 (it can pass 2^32), shift by 15, add the start, keep 16 bits, look up the sine. No float and no `sin` in the shader.
**A5 Where it acts.** `sun_planet`, right after the existing multiplier `lm`: `light = (light * u64(ct[sq])) >> 16u`, only when the step uniform's `pad2` is 1 (rename it `cloud_on`). The table is a new storage buffer at binding 13. This is before `lt` is written, so the light sense, the trees' store, the split into grass and plains food and `T.sunin` all see the clouded light. The brightest square is far below the limits (400,011 of 2^32 with the lowlands map).
**A6 What it must not touch.** `mult_buf` / `light_mult()` / the saved `tlight` (the lowlands map owns them), the forests' own light (`light16`), `set_dark`, `sun_total` and `K`.
**A7 The books.** `T.sunin` counts the light that reaches the ground. The step's `error` stays 0. Blocked light never enters.
**A8 Calls.** `world.set_clouds(mode, seed=None, strength16=None)`: seed defaults to the world's seed; strength defaults to `clouds.STRENGTH16` for drifting and `clouds.strength_frozen(...)` with the world's own light map for frozen. `world.cloud_table()` reads the table. The CPU world gives the same through `clouds.table`.
**A9 The switch.** `recipe.switches` offers *Drifting clouds* on graphics-card globe worlds, off at the start. The record keeps [step, "clouds", value] with value = [seed, strength16] for on and false for off; `recipe.check` accepts it and `rerun` replays it.
**A10 Luck.** `luck` (0 = today) changes only the creatures' dice: the key of the particle step and the brain mutation becomes `step_key(seed ^ luck, t)`. The field, the forests, the clouds and the creatures at step 0 keep the world's seed.

**Checks (all must pass before job 2)**
1. Off is today: 2 days of a natural-map world with bonds, byte for byte the same as before this change, in every table of the save.
2. The card's table equals `clouds.table` in every square: seeds 1, 2 and 7, drifting and frozen, at steps 0, 42, 43, 4299, 4300 and 1,000,003.
3. The light layer equals sun x map x clouds worked out on the CPU, square by square; its sum equals `sun_in`; lowlands stay at 0; `error` is 0 on every step of half a day.
4. Save and load in the middle of an update, and rewind over an update, over a switch and to the very step of a switch: running on gives the same world byte for byte.
5. `light_mult()` and the saved `tlight` are the same with clouds on and off. Forest cover is identical with clouds off, drifting and frozen, and with luck 0 and 1.
6. Mean light over 64 days with drifting clouds is within 2 % of today for 3 seeds (CPU). For frozen clouds one day is within 0.1 %.
7. Luck 1 changes the creatures and leaves the forests the same. Luck 0 is today.
8. Time per step with clouds off, drifting and frozen, on a full study world. Over 2 % slower: say so before any long run.

## B. Counting (job 2; reads only, changes nothing)

**B1 Launch.** `bp_terrain.py` can carry on a finished run under a new name: `--from RUN --name NEW`, with `--clouds off|drift|frozen`, `--cloud-seed` and `--luck`. The new `.json` says all four.
**B2 Light per day.** The day table gets the light that reached the ground that day: planet, grass land, plains, and the light trees could not store (`dumped`).
**B3 The largest swarm** (does the swarm break up?). From the film, for grass and plains eaters together. Sunlit land squares only, in blocks of 8 by 8; a block counts if at least 16 of its squares are sunlit land; it is full if it holds more creatures per such square than the average of all counting blocks. Full blocks that touch along an edge of squares (`nbr`, so also across cube edges) are one swarm. **The number: creatures in the largest swarm / all grass and plains eaters on counting blocks**, mean over the film's looks of days 29 to 32. The code to follow is `largest()` in `cloud-strength-and-swarm.py`.
**B4 One more day, followed** (day 33; as `sun_run.py` does, 215 looks). Every look reads the creatures just before and just after one step.
- *Movement:* mean speed of grass and plains eaters on sunlit land, under shade (shade below 0.7) divided by in bright sun (above 0.95). In worlds without clouds the same sky, with the seed of the drifting run, is laid over the map in the counting only.
- *Deaths by circumstance:* see C.
**B5 Tests.** Made-up creatures with a known answer for B3 (one swarm, two swarms, a swarm across a cube edge) and B4 (each kind of death once). A world that is read is byte for byte the world that is not.

## C. What creatures die of

**What the code says.** There is exactly one way to die: energy below 1 unit (`death_q` = 1; a newborn starts with about 1,048,576) after paying for the step, in `p_move_death`. No old age, no predators, no crowding death. Harm from waste exists in the rules but is 0 in these worlds; giving through bonds only evens two partners out. A newborn that finds nothing and only rests lasts about 100 steps, a fortieth of a day. So **every death is running out of energy**, and "cause" can only mean how it ran out.
**What runs record already.** Every row of the run table has all deaths, and deaths, births, food eaten and harm for each way of life. Nothing says how the energy ran out.
**What we add.** For every creature that dies in a followed step: food eaten in that step (`ROW_GR`), the cost of resting (`cb_q`) and of moving (final speed, `cm16`):

| Kind | Rule |
|---|---|
| Nothing to eat | food under a tenth of the resting cost |
| Too little to eat | food from there up to the resting cost |
| Enough to rest, not to move | food covers resting, but not resting and moving |
| Other | food covers both: energy given through a bond, or the test gene; should be near zero |

Each by way of life and by place: lowland, night, shade, bright sun. A slot that is reused by a birth in the same step counts as a death with kind "not seen" (found from the birth list). All kinds together must equal the step's `deaths`.

## D. Clouds in the picture (job 3, after job 1 passes)

A layer of its own in `look.wgsl`, drawn from the same table as the sim, over ground, trees and creatures. An opacity slider for clouds beside the one for forests, 0 to 100 %; 0 hides them and changes nothing in the world. Readable on black and on white backgrounds, from afar and close up. The key on saved pictures says "clouds: drifting / frozen / off" and, if hidden, "clouds not shown". The World menu shows the switch of A9. Clouds must not hide creatures close up at the starting opacity (the Owner looks at this).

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
