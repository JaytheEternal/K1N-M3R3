# TR1: lowlands, Kinmere's first terrain (spec, approved)

Claude, 12/25/2026. Written BEFORE any build or run. Jay picked "Lowlands first, food regions beside it" on 12/24 and said yes to starting on 12/25. Source: consult 26 (`PROJECTS/consults/26-generalist-takeover_answer_claude_science.md`). Jay approved this spec as written on 12/25, 1:24 AM ET, both additions included. Nothing is built yet.

**[OURS]** marks choices Claude added; Jay approved them with the spec.

## 1. The question
In today's world, creatures that eat everything replace the specialists by day 16. Does a place where waste gathers let waste eaters make a lasting living, without a bonus for anyone? And do food regions beside it add more ways of life?

We choose the map. Evolution chooses who lives on it.

## 2. What changes in the world

**The map.** Each cube face (128 x 128 squares) is cut into 4 x 4 blocks of 32 x 32 squares. Block (i, j) is a lowland when j = [1, 3, 0, 2][i]. That gives 24 separate lowlands, none touching another, on exactly a quarter of the squares. Everything else is land.

| Rule | Land | Lowland |
|---|---|---|
| Sunlight | x 1.3261 (multiplier 86906 / 65536) | none |
| Waste carried in | none | an equal share per square |
| Trees | as today | their light is 0: they catch nothing and cannot spread, but a seed can still sprout on rich soil |
| Everything else | as today | as today |

I checked this map on the real globe grid. Total sunlight per step stays within 0.3 % of today's at every hour, so this is not a richer or poorer world.

**Carried waste.** When a creature that ate a sun food excretes, half of that waste (ch1 and ch3) stays on its square, and half goes into a world pool. At the start of the next step, the pool is spread evenly over the receiving squares. Waste that lands on ch0 and ch2 (from waste eaters) always stays put. Think of rain and wind washing a landscape: it is carried far in one step, because the small model showed that a slow slide downhill gets eaten on the way.

**Food regions** (one arm only). A land block grows only sun food ch0 when i + j is even, and only ch2 when it is odd. That is 36 blocks each, with 51 % and 49 % of the daily light. Each region also keeps its trees, whose fruit is the region's own food.

**Unchanged:** harm 0, brain size locked at 16, slow recipe mutation (0.005), F5 brains and senses, capacity, upkeep. No rule reads a creature's label or diet to decide anything.

## 3. Built so later terrain can reuse it
Jay wants topography to grow (mountains, cliffs). So the build has two layers:

1. **A map of kinds.** One kind per square: 0 land, 1 lowland. Numbers 2 and up are kept free for later terrain. It lives in one CPU file, `gpu/terrain.py`.
2. **What a kind does.** The map file turns kinds into plain per-square numbers: light multiplier, sun-food split, receives-waste flag. The GPU code reads only those numbers and never asks "is this a lowland?".

A mountain would then be a new kind plus, at most, one new per-square number (such as a move cost). Heights, slopes and movement costs are NOT in TR1.

## 4. The runs

| Arm | Map | Half of sun eaters' waste goes to | Sun foods |
|---|---|---|---|
| LOW | lowlands | the lowlands | mixed 50/50 everywhere on land |
| SHAM | the same lowlands, just as dark | every square equally | same as LOW |
| LOW+FOOD | lowlands | the lowlands | one per region |

Each arm starts from two worlds on seeds 1 and 7, so **12 runs of 16 days**, about 5.5 GPU hours at the size study's pace of 27 minutes a run:
- **specialist start:** `runs/f5-s1` and `f5-s7` `branch.npz` (31 % of creatures live at least 75 % on waste, seed 1)
- **mixed start:** `runs/size-s1` and `size-s7` `fixed-world.npz` (0.00 %: at most 1 such creature in each world)

**Early die-off.** The Oracle trial (`PROJECTS/oracle-trial`) found that waste eaters placed in a dim world with no waste yet starved within a day, while g1 that arrived later held on. Our starts differ: both are running worlds that already have waste on the ground and creatures making more. The map still changes in one step, so a dip in days 1-3 is possible. We log it, and no rule reads it. If waste eaters fall below 0.5 % in a specialist-start run before day 4, the report must say so, because that run then tests a comeback and not survival.

SHAM is the key control. It has the same darkness, the same light and the same amount of carried waste. Only the gathering is missing.

Order: SHAM and LOW first (8 runs), then LOW+FOOD (4 runs). The base world is already covered from the specialist start by the size-locked runs.

**Longer runs [OURS].** In the small model, worlds that began with no waste eaters at all had almost none until day 4, then took off and levelled out by day 10. The real sim may be slower, and a run could stop just before its take-off. A mixed-start LOW or LOW+FOOD run is "still rising" if waste eaters are below 5 % on day 16, at least 0.1 % (about 100 creatures in 100,000), and at least 1.5 times their day-12 share. Then that run AND its SHAM twin go on to day 24, and days 21-24 replace days 13-16 in every rule below. At most 6 runs can be extended (4 plus 2 shams), about 1.4 hours more.

## 5. What we measure
Every creature is sorted by diet, with the first rule that fits:

| Way of life | Rule |
|---|---|
| waste eater | at least 75 % of the diet from ch1 + ch3 |
| one sun food (ch0, or ch2) | at least 75 % from that one food |
| sun food plus own waste | top two foods are ch0 + ch1 or ch2 + ch3, together at least 80 % |
| broad eater | everyone else |

New file per run, one row per day: creature count, energy and each way of life, split by lowland and land; waste on the ground, split the same way; and the rows below. The old g0-g3 columns stay, so runs compare with earlier ones.

- **Families by region (Jay's prediction).** Two family numbers per creature: the old family id, and a new one set at the start of the run, where every living creature founds its own family. The old ids alone are too coarse, because the mixed-start worlds hold only 6-9 of them. We log the ten biggest families in lowlands and on land, and the **family gap**: half the sum of the differences in family shares between the two places. 0 means the same mix, 1 means nothing in common.
- **Distance to the lowland edge [OURS].** For each way of life: share of creatures within 0-3, 4-7, 8-15 and 16 or more squares of the edge, on both sides, beside the share of squares at that distance. It shows whether waste eaters live inside the lowlands or only feed along the border.

## 6. Pass and fail rules, fixed before launch
"Last days" = days 13-16 (or 21-24 after an extension).

| # | Rule | Passes when |
|---|---|---|
| R1 | Lasting living | LOW: waste eaters are at least 5 % of all creatures on every one of the last days, in all 4 runs |
| R2 | The gathering matters | SHAM: mean waste-eater share over the last days is below half of its LOW twin's, in all 4 pairs |
| R3 | Right place | LOW: the share of waste eaters among lowland creatures is at least 1.5 times that on land, last-days mean, in all 4 runs |
| R4 | More ways of life | LOW+FOOD: R1 holds, and one-food sun eaters are at least 10 % of all creatures on the last days, in all 4 runs |
| R5 | Regional families (Jay) | LOW: the family gap on the last day (new ids) is at least 0.20 and at least 1.5 times its SHAM twin's, in all 4 runs |

**How each outcome reads:**
- **R1, R2 and R3 pass:** the lowlands give waste eaters a real living, on 2 seeds. Next step: seeds 8 and 9, and a run with 25 % carried. Only after those do we call it ROBUST (rule F6 needs at least 3 seeds).
- **Only the specialist start passes R1:** history, not a fix. Waste eaters can hold on there but cannot arise there.
- **R1 passes, R2 fails:** darkness or extra light did it, not gathering. We say so and rethink.
- **R1 fails in both starts:** the small model was wrong about the real sim. We report that and go back to the options.
- **R4 fails while R1 passes:** keep the lowlands, leave food regions out.
- **R5** never decides the fix. It answers Jay's question. A pass means regions end up with different families, not that terrain alone caused it: families that eat waste will sit where the waste is.

**Where the bars come from.** I ran the same square lowlands in the small cloud model: 16 days, one seed per case. It has no brains, senses or globe, so it guides the bars and proves nothing about the real sim. The map is 256 x 128 squares with the same 32 x 32 blocks.

| Small model, day 16 | Waste eaters | Lowland share / land share (days 13-16) | Family gap |
|---|---|---|---|
| LOW, mixed start (none at first) | 26 % | 2.2 | 0.29 |
| LOW, specialist start | 27 % | 2.4 | 0.27 |
| SHAM, mixed start | 0 % | none to compare | 0.15 |
| SHAM, specialist start | 4 %, still falling | 1.7-1.9 | 0.07 |
| LOW+FOOD, mixed start | 22 % | 2.7 | 0.31 |
| LOW+FOOD, specialist start | 23 % | 2.8 | 0.30 |

- **R3:** I first wrote "twice". The model gives 2.2 to 2.4, too close to that bar, because creatures wander across the edges of such small lowlands. 1.5 is safer. But darkness alone also gives 1.7 to 1.9, so R3 only says WHERE waste eaters live. R2 is the rule that shows why.
- **R5:** I first wrote 0.15 and "twice". The mixed-start sham reached 0.15 by itself, so both numbers changed. This is the least certain rule: it rests on one seed per case.
- **Real saves:** I also laid this map over eight saved worlds without terrain, in four positions each (old ids). The family gap was 0.005 to 0.075, and the biggest family differed between "lowland" and "land" in 2 of 32 cases. In the small model it also differed in one of the two shams. So a different top family alone proves little.

These bars were changed before any real run, and they are now fixed unless Jay changes them.

**Not a pass or fail, but always reported:** pure g1 and pure g3 (expected to merge into one eater of both wastes), number of creatures, and total waste on the ground.

## 7. Predictions, written before the build
- **Jay** (12/24, 6:25 PM ET): "I think lowlands, or rather topography in general, is a smart and realistic addition that will reap tangible benefits in kinmere. What those benefits are, could be many things. potentially we observe distinct bonding groups and families depending on their topographical region, perhaps regional dominant species/families emerge. Who's to say?"
  Judged as: regional dominant species = R3, regional dominant families = R5. Bonding groups wait for the bonding study.
- **The project's coordinator** (Claude, same evening): waste eaters last in the lowlands, but as one eater of both wastes, not pure g1 or g3; lowlands and sunlit land end with different dominant families; SHAM shows neither.
- **Claude Science** (this spec): LOW passes R1-R3 from both starts, mostly with eaters of both wastes. The mixed start takes longer than in the small model, and at least one of those runs needs the extension. SHAM's specialist start still holds a few percent of waste eaters on day 16, and falling. R5 is the rule most likely to fail.

## 8. The build: four small jobs for the local team
Qwen4, Muse and Flint 1.1 can each take any of them, one model request at a time. Each job is one change with its own test. The PC thread assigns them.

**Job 1, the map (CPU only).** New `gpu/terrain.py`.
- `build(geom, regions, sham)` returns `kind` (uint8 per square), `light` (uint32, 0 or 86906), `split` (uint32, 0, 32768 or 65536: the share of sunlight that becomes ch2), `sink` (0 or 1), `edge` (squares to the nearest lowland edge, by steps between neighbours, across face borders), `n_sink`. The sham sets `sink` to 1 everywhere.
- The light multiplier is computed from the map and the sun over one day, not typed in.
- `pack(split, sink, kind)` puts all three in one uint32: bits 0-16 split, bit 17 sink, bits 24-31 kind.
- Selftest: 24,576 lowland squares; 24 patches of 1,024; no two touch; multiplier 86906; light per step within 0.5 % of today's; packing undoes itself.

**Job 2, light and pool in the field pass.** `field_globe.wgsl` (`sun_planet`), `forest_energy.wgsl`, `globe_gpu.py`, `forest_world.py`, `forest_gpu.py`.
- Light uses the weather hook that already exists (`set_light_mult`), so no new light code.
- `sun_planet` gets one new read-only buffer (binding 12: the packed map). The split comes from the map when terrain is on, from `S.ss16` when it is off. Each `sink` square also gets `add1` on ch1 and `add3` on ch3, with the usual overflow check. The step uniform grows from 32 to 48 bytes for `terrain_on`, `add1`, `add3`.
- `forest_energy` reads the split from the same map, so trees in a region catch and drop only that region's food.
- The trees' own light (`fr.light16`) is set to 0 in lowlands. It is separate from the sun, so the light multiplier alone would not stop trees from spreading there. Sprouting depends on soil only and is left alone.

**Job 3, carrying and saving.** `particles_globe.wgsl` (`p_write`), `globe_gpu.py`, `savegame.py`.
- In `p_write`, for c = 1 and c = 3 only: `sent = (wr * carry16) >> 16`; the square gets `wr - sent`; the creature still pays all of `wr`. `carry16` uses the free word `PS.pad0`. Two new totals at the end of `PTot`: `sent1`, `sent3` (so 176 bytes, 22 words).
- The host keeps `pool1`, `pool3` as whole numbers. Before each step: `add = pool // n_sink`, `pool -= add * n_sink`. After it: `pool += sent`. The remainder waits, so nothing is lost.
- The pools count in `total_before`, `total_after` and `_recompute_total`. The energy error must stay exactly 0.
- `set_terrain(map, carry16)` switches a RUNNING world, like `set_bp_dials`. It needs a `bp_on` world with the sun split.
- Saves of terrain worlds also hold the packed map, the light multiplier, `carry16` and both pools. A save without them loads as today. A terrain save that lacks any of them is refused.

**Job 4, the runner.** New `gpu/bp_terrain.py` and `PROJECTS/run-terrain.sh`, modelled on `bp_size.py` and `run-size.sh`: one process per run, finished runs skipped, a stop file, the tests as a gate before the first run. It writes the section 5 file, sets the new family ids (each living creature gets its own slot number, `set_family`) and stores the table from new id to old id, so both can be read later without a second GPU column. Family ids steer nothing while `follow` is 0, so this cannot change a run. It also saves the end world. Separate script `PROJECTS/terrain_report.py` applies R1-R5 and prints PASS or FAIL per run.

**Tests that must pass before any run (`gpu/test_terrain.py`):**
1. Terrain off: 60 steps equal today's code byte for byte, and all existing test fingerprints are unchanged.
2. Terrain on with a flat map (light 65536, split = the world's own `sun_split16`, carry 0, trees untouched): also byte for byte equal to today.
3. Energy error 0 on every one of 500 steps, in all three arms.
4. One step against a plain numpy version of the light, the split, the pool and the carried share: every square equal.
5. No sunlight in lowlands; no ch2 light in ch0 regions, and the reverse, trees included.
6. SHAM and LOW send the same total on the first step from the same start.
7. Save at step 100, load, run 100 more: equal to 200 steps without a stop, including a non-empty pool.
8. Each test is broken once on purpose, to prove it can fail.

One review for the whole change (Gemini reviewer), then the runs.

## 9. Limits
- The small model is much simpler than Kinmere. Code and daily numbers: `lowlands/small-model/`.
- Two seeds. A pass here is a first walk, not a robust claim.
- One map, one lowland size, one carried share.
- Land gets a third more light to keep the total equal, so LOW differs from today's world in two ways. SHAM shares both.
- The way-of-life limits (75 %, 80 %) and the 5 % and 10 % bars come from consult 26 and the small model. They are my picks.
- With terrain, creatures' senses still see light and food but not terrain itself.
