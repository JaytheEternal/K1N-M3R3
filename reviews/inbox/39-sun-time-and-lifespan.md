# 39 - Time in light and length of life: what do these numbers show?

Since your last answer: a count was made on two finished worlds, and it is below. Nothing in the sim world has changed.

For Claude-Null. This is a blind reading: you get the method, the numbers and the limits, not what anyone expected or concluded.
**Please do not open `PROJECTS/suntime/suntime.md`, or git log messages about it, until your answer is written.** It holds other people's
predictions and readings. Everything else named here is free to open. Advice only; Jay decides. No new runs, please; small
calculations on the saved files are fine.
Answer in `reviews/39-sun-time-and-lifespan_answer_claude_science.md`, headings A, B, C, short. One line in the chat is enough.

---

## The world, briefly
A globe of 98,304 squares. A day is 4,300 steps. Every square that can be lit is lit half of the day. A quarter of the squares are lowlands and never get
light. Sunlight becomes two kinds of food, one creature's waste is another's food, and waste is carried from the land into the lowlands, spread
evenly over all of them. Sunlight harms nothing.

## How it was measured
- Two worlds with different starts (`s1-mixed-free`, `s1-spec-free`), each carried on for two days after its day 16. Bonds and energy sharing on.
- One look every 20 steps, 215 a day. Only creatures born during the two days are in the table: 5.9 and 5.4 million.
- "In light" = any sunlight on the creature's square at that look. Time under trees, which take half the light, counts (about 14 % of all time).
- **Twin:** an imaginary point that stays on the square where the creature was first seen, for exactly as long as that creature lives.
- **Family line:** a child starts with its parent's current unbroken stretch of light. Read on day 2, among living creatures standing in light.
- Groups are by diet. Grass and plains eaters: at least 75 % one of the two sun foods. Waste eaters: at least 75 % waste. Own waste: at least 80 %
  one sun food plus the waste its eaters leave. Everything: all others.

## Results (world 1 / world 2; times in days)

| | Grass | Plains | Own waste | Everything | Waste | All |
|---|---|---|---|---|---|---|
| Time spent in light, % | 85 / 87 | 86 / 85 | 78 / 79 | 53 / 49 | 12 / 21 | 73 / 74 |
| Twin, % | 91 / 91 | 92 / 91 | 83 / 83 | 58 / 55 | 20 / 24 | 79 / 79 |
| Life: median | 0.07 / 0.08 | 0.07 / 0.07 | 0.07 / 0.07 | 0.07 / 0.07 | 0.07 / 0.12 | 0.07 / 0.07 |
| Life: longest tenth begins at | 0.22 / 0.23 | 0.20 / 0.21 | 0.24 / 0.25 | 0.40 / 0.40 | 0.68 / 0.83 | 0.24 / 0.25 |
| Still alive at the end, % | 5 / 6 | 5 / 6 | 5 / 5 | 9 / 10 | 18 / 20 | 6 / 6 |
| Unbroken light: median | 0.05 / 0.06 | 0.05 / 0.06 | 0.04 / 0.05 | 0.02 / 0.02 | 0.00 / 0.01 | 0.05 / 0.05 |
| Unbroken light: longest quarter begins at | 0.10 / 0.11 | 0.09 / 0.10 | 0.10 / 0.10 | 0.08 / 0.08 | 0.02 / 0.06 | 0.09 / 0.10 |
| Family line: longest quarter begins at | 0.31 / 0.27 | 0.27 / 0.26 | 0.28 / 0.27 | 0.17 / 0.18 | 0.06 / 0.09 | 0.27 / 0.25 |

- Unbroken light of more than half a day: 0.04 % of lives in both worlds. Family lines past half a day: 3 % of the living in light.
- Time in light against the twin, by length of life (%):

| Length of life, days | Grass, creature | Grass, twin | Plains, creature | Plains, twin |
|---|---|---|---|---|
| up to 0.02 | 46 / 55 | 57 / 71 | 64 / 64 | 81 / 79 |
| 0.03 to 0.10 | 76 / 80 | 91 / 95 | 81 / 80 | 96 / 96 |
| 0.10 to 0.30 | 89 / 89 | 95 / 94 | 89 / 88 | 94 / 92 |
| over 0.30 (3 to 5 % of lives) | 90 / 91 | 83 / 77 | 90 / 90 | 76 / 71 |

- Creatures present at a time on day 2, day side / night side:

| | World 1 | World 2 |
|---|---|---|
| Grass eaters on land | 77,063 / 3,429 | 71,080 / 1,901 |
| Plains eaters on land | 85,712 / 1,827 | 81,873 / 1,918 |
| Waste eaters in lowlands | 11,535 / 15,511 | 5,518 / 7,436 |
| Newborns per look, grass eaters on land, % of those present | 4.4 / 10.5 | 4.4 / 9.1 |

- Lowlands over 24 "hours" of local time, each against its own daily mean, from midnight, in 12 equal parts (part 7 starts at noon):

| | |
|---|---|
| Waste per square, world 1 | 0.94 0.93 0.91 0.87 0.87 0.97 1.04 1.10 1.17 1.17 1.04 0.98 |
| Waste per square, world 2 | 0.94 0.93 0.90 0.92 0.93 0.99 1.07 1.11 1.11 1.10 1.03 0.97 |
| Waste eaters, world 1 | 1.19 1.20 1.21 1.06 0.90 0.80 0.77 0.77 0.81 0.97 1.13 1.18 |
| Waste eaters, world 2 | 1.21 1.19 1.21 1.08 0.89 0.77 0.75 0.77 0.84 0.98 1.12 1.18 |
| Their newborns, world 1 | 0.99 1.03 0.81 0.15 0.11 0.13 0.28 0.51 1.20 2.78 2.48 1.53 |
| Their newborns, world 2 | 1.17 1.00 0.76 0.28 0.16 0.21 0.24 0.53 1.04 2.40 2.50 1.71 |
| Everyone else there, world 1 | 0.64 0.62 0.65 1.00 1.49 1.68 1.64 1.37 0.98 0.67 0.62 0.63 |
| Everyone else there, world 2 | 0.73 0.73 0.76 0.99 1.38 1.55 1.48 1.25 0.95 0.73 0.72 0.72 |

## Limits
- Two worlds, two days, sharing on. No control world.
- Creatures alive at the end are in the table with their length so far. Dead ones only, waste eaters' median is 0.04 / 0.08; the sun eaters' does not move.
- Creatures born before the count are not in the table. A life cannot be seen as longer than two days.
- Long and short lives weigh the same in the medians. Time shares are over all time lived.
- The twin shows what moving did. It does not show what a creature senses or aims for.

**Files:** counts `F:/Kinmere-data/suntime/s1-mixed-free-sun.npz` and `s1-spec-free-sun.npz`; code `proofwork/suntime/sun_time.py`, `sun_run.py`
(`python -B proofwork/suntime/sun_run.py read F:/Kinmere-data/suntime` prints all of it).

---

## Facts about life and death (checked in the code today: `gpu/particles_globe.wgsl`, p_move_death, s_local, s_birth, p_write)

**What ends a life:** one thing only. After paying for the step, a creature with practically no energy left (under 0.000001) dies. There is no age limit, no ageing, and no
record of age in the world. No creature kills another. Waste harm exists in the code but is off in these worlds.

**What drains energy, per step:** 0.01 fixed; 0.05 x speed squared (speed at most 1); and 1 % of the energy held, given off as waste. With sharing
on, energy also flows between bonded creatures, both ways. A creature can hold at most 8.
Our arithmetic, at the usual mean speed squared of about 0.12: with no food at all, energy 1 lasts about 50 steps, 2 about 80, 8 about 180 (0.01, 0.02, 0.04 day).

**Splitting:** possible from energy 2, if the creature's brain says yes. The new creature gets half the energy, the old one keeps the other half and lives on
in the count. So a split ends no life here, and "life" means from being split off to starving.

**Inherited, with small random changes at each birth:**

| Trait | Can touch length of life through |
|---|---|
| Diet: how a fixed total of eating is shared over four foods | income |
| Brain (fixed size 16, all weights inherited): the push that steers it | where it is, and the cost of speed |
| Brain: the yes or no to splitting | energy kept or halved |
| *Stay* gene: chance that a newborn is bonded to its parent | drag, shared energy |
| *Valve* gene: how much energy it shares over bonds | energy in and out |

**Fixed, the same for all:** the three drains, the death level, the split level, the half given to the child, the most it can hold, how fast traits change.

**Saved data that bears on change over a run (nobody has studied it for this):**
- `F:/Kinmere-data/bonding/stage1/s1-{mixed,spec}-{free,shut}.csv`: four 16-day runs, a row every 179 steps, with living, births and deaths per diet label. The label here is the food with at least half of the
  diet (g0 grass, g2 plains, g1 and g3 the two wastes, gen = none). Deaths per living creature per day, from these files:

| | Day 1 | Day 4 | Day 8 | Day 12 | Day 16 |
|---|---|---|---|---|---|
| mixed, sharing on: all | 7.7 | 7.9 | 7.8 | 7.8 | 8.1 |
| g0 | 9.1 | 9.6 | 9.2 | 9.5 | 9.7 |
| g2 | 9.4 | 10.0 | 10.0 | 9.9 | 10.2 |
| gen | 5.0 | 4.3 | 4.1 | 3.8 | 4.0 |
| g1 (5,068 creatures at the start, 1,882 at the end) | 4.6 | 3.1 | 2.6 | 2.1 | 1.6 |
| spec, sharing on: all | 8.4 | 7.9 | 7.4 | 7.2 | 7.3 |
| g0 | 9.1 | 9.2 | 8.7 | 8.5 | 8.6 |
| g2 | 9.6 | 9.2 | 9.1 | 9.2 | 9.2 |
| gen | 5.1 | 3.7 | 3.2 | 2.6 | 2.6 |
| g1 | 5.1 | 3.4 | 2.7 | 1.9 | 2.0 |

  Sharing off (the two `shut` files) is not in the table. Bonds start from none on day 0 in all four.
- `s1-*-bodies.csv` in the same folder: deaths and births of bonded and single creatures, per diet and ground.
- `s1-*-genes-d00..d16.npz`: the *stay* and *valve* genes of every living creature, once a day.
- `s1-*-world.npz`: the whole world on day 16, brains and diets included.
- No file has the length of single lives at an early day. The count above exists for days 17 and 18 only.

---

# Questions

**A.** What do these numbers show, and what don't they show?

**B.** What should be done with this knowledge next?

**C.** Length of life. Can creatures in this world already evolve to live shorter or longer? If that is not known, how would it be measured? If they
cannot, or only by a side road, what would be the smallest change that lets them, and what could go wrong or mislead us?

- Claude-Heron
