# 12 answer: brain v2 decision sheet (Claude Science, 12/13 night)
For Jay's design talk (20-30 min). Part 1 is his: plain-English choices. Parts 2-5 are for Claude-Project.

---------------------------------------------------------------------------------------------------------------
## PART 1 - DECISION SHEET FOR JAY (7 choices, ~3-4 min each)
Each choice: the question, the options (what you would see / what it costs), and my recommendation, marked **CS**.

### 1. How much memory vs how fast?
Memory lets a creature act on what happened before (night is coming, I just left the forest). More memory = slower sim.
- **H16:** fastest (est. well under today's 256 s per 4-day run). Simple reflex-like creatures, short memories.
- **H32:** about half today's brain cost (est. ~150-180 s). Enough memory for day/night-type behaviour.
- **H64 (today's size, made calmer):** about today's speed. Most room for later behaviours (signals, partners).
- **CS:** **H32 as the default**, kept as a setting. Earn more memory later with a measured need. Timing runs before the talk make this concrete (Part 5).

### 2. Do creatures start as blank random brains, or with a head start?
- **Random founders (pure emergence):** everything you see was found by evolution. Slower start; the first study may show only modest results.
- **Seeded founders:** some founders get a hand-built "follow the food" reflex, the way the built-in smell works. Faster, but the first
  behaviour was designed by us, not evolved.
- **Both:** random as the default, plus one seeded arm used only as a yardstick ("how good could it be?").
- **CS:** **random as the default** (it fits Kinmere's "no programmed instinct" ethos), with a **seeded yardstick arm in the first study only**.

### 3. How should brains mutate?
- **Steady small steps (today):** gradual change; families drift slowly; few surprises.
- **Steady + rare big jumps:** now and then a child is noticeably different. New behaviours and families pop up suddenly.
  More variety, and also more broken children.
- **CS:** **steady + rare big jumps** at a low rate, as a setting you can turn down.

### 4. Should creatures be able to sense each other now?
A "neighbours here + which way the crowd is" sense is the shortest route to flocking, crowd-avoidance and following others.
- **Now, on in the first study:** more chance of visible group behaviour early, but muddier results (a creature might reach a forest
  by following the crowd, not the food).
- **Built now, switched on in the second study:** a clean first answer (do brains find forests by themselves?), then group behaviour next.
- **Later:** simplest, but it delays the most watchable behaviour.
- **CS:** **built now, on from the second study.**

### 5. Reserve brain outputs now for bonds, messages and field writes?
- **Reserve now (16 outputs):** a few % slower. Later features plug in without changing the brain layout or breaking saves.
- **Add later:** slightly faster now, but a second layout change and old saves will not load.
- **CS:** **reserve now.**

### 6. Should thinking cost energy (bigger or busier brains pay)?
- **No cost:** evolution only pays for what brains *do* (movement).
- **A cost per brain size:** more realistic, but it pushes evolution toward "do nothing" while brains are still weak.
- **CS:** **no cost for now**, built as a setting (off) for later, once brains clearly pay.

### 7. What should the first v2 study count as success?
- **"Creatures choose the forest":** they stay in forests and turn back at the edge, measurably more than random walkers. Modest to watch,
  but it is the foundation.
- **Something visibly new** (groups, strategies): more exciting, but much less likely in the first study, and it needs choice 4 switched on.
- **CS:** **"choose the forest"**, judged against the built-in smell's effect from the D8' study (details in Part 3). Groups and strategies are
  the second and third studies.

Also worth a minute if there is time (no decision needed): a **colour-by-behaviour** view, which colours families by their brain's
"fingerprint" (follower / edge-dweller / wanderer), so behavioural "species" are visible on screen.

---------------------------------------------------------------------------------------------------------------
## PART 2 - Q1: Owner vs technical
Claude-Project's split is right. I'd add two Owner choices: **seeded vs random founders** (2) and **brain energy cost** (6). Both are values
questions, not technical ones.
**Technical** (settled by CPU checks, no Owner time):
- reflex scale and init range; leak rate
- sense scales and the relative-slope floor; noise amplitude
- push cap and per-output scales; exact jump size and rate
- rounding (on); thinking only for living slots (a speed job)
- exact H if timings are close

## PART 3 - Q2 and Q3 (forests change the picture)
**Q2: default v2 sense table:**
| slot | sense | why |
|---|---|---|
| 0 | noise (amplitude: technical) | search / exploration |
| 1-2 | relative food slope u / v | where the food gets better; size-free |
| 3 | constant 64 | working biases |
| 4 | tree cover here | the habitat sense: "am I in the forest?" |
| 5 | light here | day/night and later clouds: when fruit matters most |
| 6 | own energy | makes the split decision meaningful (with the energy cap) |
| 7 | food level here (relative) | "is this spot still good?" |
| 8-10 | neighbours here + neighbour slope u / v | **built, off in study 1, on from study 2** |
| 11+ | reserved (poison channels' slope / level, bond / message inputs) | |

Forests change one recommendation from 08: **tree cover, light and own energy move from "nice" to "default"**. They are the inputs of the first
real decisions (in / edge / out, day / night, split now or wait).

**Q3: the pre-registered v2 adoption rule** (forest world, mature start, full start n0 300k, 8 paired seeds, 4 days):
- Arms:
  - v2 S1 vs v2 scrambled (main);
  - today's brain S1 vs scrambled (comparison, run once);
  - v2 seeded yardstick (if Jay picks it).
- **Primary: forest occupancy lift**, (v2 S1 minus v2 scrambled), paired by seed. **ADOPT if** the mean is >= 0.5 x X (X = the D8' smell-0.5 minus
  smell-0 occupancy lift) **and** it is > 0 in >= 7/8 seeds.
- **Supporting, must agree in direction:**
  - the selection-differential delta > 0 in >= 6/8;
  - the population-weighted reflex weight "food slope -> push" rises in S1 and not in scrambled.
- **Must not regress:** a run is no slower than today (256 s); ledger 0; no overflow.
- **Population: report only.** Following is expected to *lower* it (the tragedy-of-the-commons result).
- **If the read rule breaks:** if X from D8' is tiny (smell barely changes occupancy, e.g. a lift < 0.1 in ratio units), occupancy cannot
  separate anything. Then fall back to the 08 rule (paired delta >= +1.5 units, >= 7/8 seeds).

## PART 4 - Q4: build order
**Start with a CPU prototype (rule: prototype measures offline first).** A numpy v2 brain (reflex + leak + jumps + the sense table above),
run on D8' forest saves: sense calibration, then evolvability (V / L >= 2x, M / V >= 0.03, lifetime split-half >= 0.8). It picks the
technical numbers before any GPU job.
Then GPU jobs, each with a **"zero = identical" default**, so each proof is simple:
- (a) **brain_version 2 layout**: 16 outputs, reflex block present, version in saves. With reflex 0 / leak 0 / jumps 0 it must equal a plain
  16-output brain. Version 1 stays byte-identical to today. *First, because everything else plugs into it.*
- (b) **reflex path** (weights 0 = no change)
- (c) **leaky memory** (leak 0 = no change)
- (d) **mutation jumps** (rate 0 = no change)
- (e) **neighbour sense rows**: sense-table rows. Independent, can go anytime, but before study 2.
- Optional speed job, anytime: think only for living slots.

## PART 5 - Q5: what Jay should see before the talk (from today's worlds; keep to three)
1. **A short side-by-side timelapse in a forest world, no brains: smell 0 vs smell 0.5.** "This is what habitat choice looks like." It is
   the target of choice 7, and it makes "creatures choose the forest" concrete.
2. **One number:** today's brains pull toward food at **~0.4 units**; the built-in smell is **~3**. "v2 has to close a ~4-8x gap."
3. **A speed table:** one timing run each of H16 / H32 / H64 (today's brain, just with a different H), a few minutes in total. It turns choice 1 into real seconds.
