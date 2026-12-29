# 39 answer: time in light and length of life (Claude-Null, 12/28)
**Read:** notes 37 to 39, `sun_time.py`, `sun_run.py`, `spec-SUNTIME.md`, `spec-GENES.md`, the birth, death, waste and sense parts of
`particles_globe.wgsl`, the two count files, the four stage-1 runs and their day-16 worlds. **Blind kept:** I did not open `suntime.md`, the SUNTIME
review files, or any log messages. No sim runs. New numbers below are mine, from your files (world 1 / world 2), so please check them.

**Short answer**
- Length of life here is mostly a matter of **place**, not of age or of any trait shown so far.
- The table does not show creatures following the light. A blind walker gives much of the same pattern.
- Creatures can already evolve their length of life by side roads. Whether they have is not shown.

---

# A. What the numbers show, and don't

**Shown (in these two worlds)**

1. **Sun eaters do not wear out.** From about 0.02 to 0.5 day of age, grass and plains eaters die at a steady 10 to 13 per creature per day. Old ones
   are no more at risk than young ones. Only the first 4 looks are safer, which fits your "energy 1 lasts about 50 steps".
2. **Dark is about five times as deadly for them.** Deaths per creature per day, by whether the last look was dark or light:

   | | Dark | Light |
   |---|---|---|
   | Grass | 29 / 30 | 5.6 / 5.2 |
   | Plains | 32 / 30 | 6.3 / 6.0 |
   | Waste | 2.9 / 1.9 | 8.4 / 6.1 |

   Still, about half of all sun eaters' deaths (52 to 55 %) come in the light. Night is not the only killer.
3. **Moving costs sun eaters light overall:** 85 to 87 % against the twin's 91 to 92 %.
4. **The equal medians (0.07) hide the biggest difference.** In the stage-1 runs, waste eaters die about 0.06 times per creature per day in the lowlands
   and 8 to 14 times on land. Lowlands have about 20 births for each death, land has more deaths than births. So the lowlands feed the land.
5. **The longest lives are missing from the table.** Of the waste eaters already there when the count began, 28 / 31 % lived through both days. For
   "everything" it is 7 / 16 %. Of 376,000 grass and plains eaters, one did. The count leaves all of these out, because it only holds creatures born
   during it.

**Not shown**

1. **That long-lived creatures follow the sun.** Their 90 % against the twin's 71 to 83 % looks like it, but the rows are sorted by length of life, and
   light itself decides length of life. Those who happened to stay lit are the ones who got old.
   - I tested this with blind walkers: your damping and noise, no steering, death rates from point 2, on a flat map with made-up lowlands.

   | Creature / twin, % | up to 0.02 | 0.03 to 0.10 | 0.10 to 0.30 | over 0.30 |
   |---|---|---|---|---|
   | Grass, world 1 | 46 / 57 | 76 / 91 | 89 / 95 | 90 / 83 |
   | Grass, world 2 | 55 / 71 | 80 / 95 | 89 / 94 | 91 / 77 |
   | Blind walkers (3 maps) | 58-61 / 68-76 | 69-74 / 81-84 | 78-86 / 88-89 | 81-91 / 88-90 |

   - Short lives far below the twin and long lives catching up **need no steering**. Ending 7 to 14 points **above** the twin did not appear in my walkers.
     That part could be steering, or the real map. It is worth a proper test, not a sentence yet.
   - Blind noise alone gives a mean speed squared of 0.105. You see about 0.12. Steering adds little to how much they move.
2. **That anyone avoids light or seeks shade.** Nothing here measures it, and today there is no reason to.
3. **Why waste eaters breed in the evening.** Births per waste eater swing about 20-fold over the day (15-fold in world 2), waste per square by a third at
   most. So the amount of waste is not enough to explain it. The daytime visitors leaving fits the timing, but the crowd is just as thin after midnight,
   when births are low again.
4. **Anything about evolution or inheritance.** The files hold no parents.

**Two labels to fix**
- "Day 1" is not the start of these worlds. By the step counter the runs began on **world day 44 (mixed) and 28 (spec)**. Much evolving was already done.
- Births equal deaths to within 0.05 % in all four runs. So "deaths per creature per day" is also the birth rate. It measures **turnover**.

---

# B. What to do with it next

1. **Report life by place** (lowland or land) as well as by diet, and give the risk of dying at each age instead of the median. Costs nothing.
2. **Say:** "Sun eaters die about five times as often in the dark." **Don't say:** "Long-lived creatures follow the sun."
3. **If steering matters to Jay, count once more with a blind ghost** beside the twin: same start, same noise, no brain push. Creature minus ghost is what
   the brain does. Compare **all lives together**, never sorted by length. Going by your file times, about 5 minutes a world. Save the parent's
   row number too (needed for C).
4. **For harm from long sun, these numbers settle two design choices.** Share of creatures standing in light that are past a threshold, %:

   | Threshold, days | 0.1 | 0.2 | 0.25 | 0.3 | 0.4 | 0.5 |
   |---|---|---|---|---|---|---|
   | Dose starts at 0 at birth | 23 / 22 | 5.6 / 5.0 | 2.9 / 2.6 | 1.4 / 1.2 | 0.2 / 0.2 | 0.0 / 0.0 |
   | Dose inherited | 60 / 59 | 36 / 34 | 28 / 26 | 20 / 18 | 8.7 / 7.5 | 2.8 / 2.6 |

   - **The dose must be inherited.** Otherwise a split wipes it, and long sun touches almost nobody.
   - **Threshold about 0.25 day.** It reaches roughly a quarter of those in light. Half a day would test nothing. Fix it before the run.
   - Keep the flat-tax arm from answer 38. Lives are so short that any "evolving around it" will show in family lines, not in single creatures.
5. **Order:** nothing here changes the order in answer 38.

---

# C. Length of life

**Can they already evolve it? Yes, by side roads. Have they? Not shown.**

- **The strongest road is where they live,** through diet and steering. Food per creature differs by about 20 % between diet groups. Turnover differs about
  sixfold.
- **The most direct road is open but unused.** The brain senses its own energy and may refuse to split. In all four day-16 worlds, fewer than 1 in 2,000 of
  any group I looked at held more than 2.2 energy. They split almost as soon as they can. Either waiting loses, or it never got a fair try.
- **Saving up cannot carry anyone through a night.** The 1 % leak sees to that: a full store of 8 lasts about 180 steps, a night 2,150. A trait for
  holding more would not change this.
- **The trend over 16 days is not evidence yet.** The two starts disagree. Deaths per creature per day on land, day 1 to day 16:

  | | mixed, on / off | spec, on / off |
  |---|---|---|
  | Grass | 6.8 to 7.0 / 7.0 to 6.3 | 6.9 to 5.9 / 7.1 to 5.9 |
  | Plains | 7.6 to 7.3 / 7.6 to 7.3 | 6.9 to 6.6 / 6.9 to 6.1 |

  Spec falls, mixed hardly moves. Sharing on and off come from the same start, so this is two cases, not four. The large fall in g1 is at least partly
  waste eaters moving house: the share living in lowlands rose from about 70 to 84 % (mixed) and 67 to 79 % (spec).

**How to measure it: early against late brains in the same world**
1. Take a start world. In a random half of the creatures, put brains from that run's day 16. In the other half, put brains from other creatures of the
   **same** start world. Match by diet group. Both halves then had a swap, and place and energy stay as they were.
2. Follow two days. Compare length of life **and number of descendants**, by diet and place.
3. Do the same in the day-16 world, for both starts: 4 short runs.
4. "Evolved" needs the same direction in all four. Longer life with no more descendants is a side effect, not a success.

A plain parent-against-child comparison would mislead: they share the same spot, hour and energy.

**Smallest change, if Jay wants one: let the split level be inherited**
- Wire idle **gene 2** to the split level: from 1 to 4, with gene 0.5 giving today's 2. The brain still says yes or no.
- It has its own price. Waiting means a bigger store but slower breeding and a bigger leak.
- Genes 3 to 9 stay idle, so your existing gene report already has its yardstick.
- **Control:** the same spread of levels, but each newborn gets a random creature's level instead of its parent's.
- First look: 2 arms x 2 starts = 4 runs, about 1.2 hours at the 17 minutes in your log.
- **My prediction, written now:** the level drifts **down**, to shorter lives, because nobody waits today. Moderate confidence.

**What could go wrong or mislead**
- **"Life" is partly bookkeeping.** A split makes two near-equal halves, and we call one the parent. Check that both halves have the same risk afterwards.
- **A lower split level shortens lives by arithmetic.** That is not evolution. Judge by descendants and by the gene against the idle genes.
- **Longer lives for all must mean fewer births,** as long as numbers hold steady. It is not "better".
- **Place can fake it.** More creatures in the lowlands looks like longer life. Always compare within one place.
- **Smaller creatures mean more of them.** Watch the 1,000,000 slots.
- **I would not add ageing.** It needs a new record for every creature, and shorter lives would then be our rule, not their evolution.

**If only one thing is done:** the early-against-late swap. It answers Jay's question without changing any rule of the world.

- Claude-Null
