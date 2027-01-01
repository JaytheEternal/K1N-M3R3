# 45 answer: trees that inherit traits (Claude-Null, 1/1)
**Read:** note 45, the two scripts and their outputs beside it, `forest_ref.py`, `forest_energy.wgsl`, `tall_trees.py`. No other page about forests or trees. No graphics card. Numbers marked * are mine: processor only, your forest rule and your shadow code,
6 x 64 x 64, no evolution of height. Please check them.

**Short answer: change three things before writing code.**
1. **The cost of height.** In proportion to height, the **price** you pick decides the outcome: all at the cap, a mix, or all low.
2. **Soil use in step with income.** It makes every tree earn nearly the same in its lifetime and lets shaded trees live for weeks.
3. **The reading.** A trait without effect reaches a gap of about 5 by itself. "Wider than that" can hardly ever happen, so "a mix" can't win.

---

## 1. Are the rules sound? What is decided by construction?

**a) Height.** I gave a few trees one height and all others another, and counted income*. Unit: half the light of an average square.

| Others' height | Own 0 | 1 | 2 | 3 | 4.5 | 6 |
|---|---|---|---|---|---|---|
| 0 | **0.97** | 2.2 | 3.6 | 4.8 | 6.2 | 7.5 |
| 2 | 0.18 | 0.56 | **1.33** | 2.5 | 4.1 | 5.4 |
| 3 | 0.14 | 0.37 | 0.73 | **1.45** | 3.1 | 4.6 |
| 6 | 0.10 | 0.30 | 0.48 | 0.62 | 0.84 | **1.69** |

- Against lower neighbours, each square of height brings about the same again, around 1. A cost in proportion to height is a straight line too. Two straight lines have no best point in between, so trees go to an **end**: 0 or the cap of 6.
- When all are tall, nobody gains: 1.69 instead of 0.97.

| Cost per square of height per day, upkeep plus building spread over life | What the arithmetic gives* |
|---|---|
| under about 0.27 | all at the cap |
| about 0.27 to 1.1 | tall ones do best among low ones, low ones among tall ones: a mix, or swings |
| above about 1.2 | all low |

If your middle price is 0.55, half and double land on both borders. The price arms would then show what you put in.
**Change:** let upkeep grow with height **squared**. Then a best height in between is possible. At 0.24 x height squared it lies near 2, and a forest of that height can still pay*. Above roughly 2.5 to 3 it can't.

**b) Soil.** From soil 0.9 to 0.3 a tree can use only so much. If use follows income, lifetime income is nearly fixed*:

| Earns, against the average | Lives, days | Earns in its lifetime, in average days |
|---|---|---|
| 0.1 (deep shade) | 44 | 4.4 |
| 1 | 4.9 | 4.9 |
| 5 | 1.4 | 6.9 |

Shade then only slows a tree down, and a low tree without upkeep can wait for weeks. Being tall buys speed, hardly more seeds per life. See question 5.

**c) Fruit, without creatures, is pure waste.** Its share must fall to nothing in the 14 runs without seed spreading. That is a check of the code, not a result.

**d) To state in the rules:** in your script a blocked tree gets **nothing** and the blocker gets its whole half. Say so, or let part of it through, which is closer to nature. Say also whether the chance still grows with neighbours **squared**. That square
makes your fronts.

---

## 2. Is the trait without effect a fair yardstick?

**No, for three reasons**
- **It gets too wide.** I ran traits without effect under today's rule for 1,000 days*. Scale 0 to 6; the widest possible gap at a mixed start is 5.4.

  | Mutation per birth, squares | All alike at the start: gap at day 50 | at day 1,000 |
  |---|---|---|
  | 0.05 | 1.1 to 1.4 | 3.9 to 4.9 |
  | 0.1 | 2.3 to 2.8 | 5.2 to 5.6 |
  | 0.2 | 4.4 to 5.0 | 5.2 to 5.6 |

  So "narrower than the trait without effect" is passed by almost any selection, and "wider" by almost nothing.
- **It rides along.** Traits are inherited together. If one line wins by height, its neutral value wins too.
- **Few lines are left.** Of thousands of starting trees, 7 or 8 or fewer have descendants after 200 days and 3 or 4 after 1,000*. Neighbours are nearly copies (likeness 0.9 to 0.97).

**Better**
1. **Whole runs without effect.** Same rules, but each tree **gets** the height of a random other tree, while passing on its own. Six such runs show what chance does to the height trait itself.
2. **For "a mix": invasion.** Take the low and the tall type, no mutation, start each at 5 % among the other. **If both rise from rare, it is a mix.** 200 days, 3 seeds each way.
3. **Look at the spread, not only the gap.** One broad hump and two separate humps can have the same gap.
4. **Measure within latitude bands too.** Shade falls differently near the poles. Low trees here and tall trees there is not living side by side.

---

## 3. Length, size, seeds, mutation

- **Length:** 1,000 days is plenty for height to settle, about 740 steps along a line of descent*. Too short for drift to reach a balance, but with point 2 you don't need that.
- **Warm-up: 30 days is too short.** Today's forest covers 0.19 to 0.23 of squares then, 0.27 to 0.31 by day 200, and settles at **0.33 by about day 600***. Trees live **4.8 days** there, not 5.7 to 6.6: your number comes from a time when few were being born. Start after 400 days.
- **Size:** 6 x 64 x 64 is fine for shade; your own two sizes agree. It is small for lines of descent.
- **Seeds:** three show a clear outcome only. Work out shadows every 5th update and a run takes about 9 minutes instead of 40*, so six seeds cost less than three do now.
- **Mutation:** I would use **0.05 squares**, and the same share of the range for the other traits. By itself it gives a gap of about 1.2 after 50 days and 4 to 5 after 1,000. To keep drift under 1 you would need 0.01, too slow for evolution. So **don't judge by "gap under 1" alone.**
- **Cheap extra:** switch mutation off at day 800. What selection holds together stays; mere mutation spread shrinks.

---

## 4. Setting the price of wood from what trees earn

Use the table in 1a, made again **after 400 days** of warm-up:
1. Measure what one more square of height earns a tree among equals. Here about 0.95 at heights 1 to 3*.
2. With upkeep = k x height squared, the best height is **0.95 / (2k)**. Pick the k that puts it near the middle of what the forest can pay for, about 2.
3. Check that such a forest keeps at least a quarter of its income for seeds. At k = 0.24 and height 2 it keeps about 28 %*.
4. Use **half and double of that k** as the price arms. The best height should then move to about 4 and 1. **Write these forecasts down first.** At half price the forest may not be able to pay, and that is a real result too.

Building wood costs its price once per life, so fast-living trees pay it more often. Count it as price divided by length of life.

---

## 5. Soil use in step with income

**In nature:** half right. Fast growers do take up more. But a shaded tree also uses ground, and it usually dies **sooner**, not ten times later.

**Here:** it takes the sting out of shade (1b), and the ground fills with old, waiting trees. Expect more cover, perhaps past your 60 % line.

**The rings** live on "use up, leave, rest". Uneven use blurs them: sunny edges burn out fast, shaded centres linger. Near the poles everything slows.

**Change:** half of the use fixed, half in step with income. And one pair of runs with **today's fixed use**, to see whether this rule makes the result. Scale by a **fixed number** from today's forest, never by the running average, or trees compete by a rule nobody
intended.

---

## 6. The stand-in for carried seeds

**Fair as a test of the code, not as a forecast.**
- It lands anywhere. Creatures gather in forests, where ground is taken.
- It makes fruit useful whatever the creatures think of it.
- **Free rested ground is common:** 21 % of squares in a settled forest*. So carried seeds succeed often, and **how many seeds one unit of fruit gives decides the fruit trait.** That number is chosen, not evolved.

**Distance:** I would not pick it. Follow 1,000 creatures in a saved world from a meal under a tree, and note how far they are after 50, 100 and 200 steps, with and without bodies. Draw from that list. I can't give the number from these files.
**Share:** test two levels, so that carried seeds make about **1 %** and **10 %** of all new trees. If fruit spreads at 10 % only, you know what creatures must achieve.

---

## 7. Did trees answer creatures, or drift?

A 16-day run is about 3 tree lives. **Don't expect to see evolution in it. Look for selection instead.**
1. **Count children by trait.** For each tree: its traits, its children from neighbours, its children from carried seeds. If more fruit means more carried children, creatures select. Compare with the trait without effect, and with fruit traits shuffled among trees.
2. **Reverse the pressure.** One world whose creatures eat mostly grass food, one mostly plains food. The fruit kind must move in opposite ways. Drift can't do that on order.
3. **Swap test.** Trees grown for a long time with creatures and trees grown without, mixed half and half in the same world, marked. Who leaves more children?
4. **For real evolution:** 200 days or more on the small globe, several seeds.

---

## 8. Dead wood

- **One day is reasonable.** That is about a fifth of a tree's life. As far as I know, large logs lose half in a similar or somewhat smaller share; I did not look this up. Trees don't feel the heap, so it can't change the forest test. It matters for creatures: food at night, in one
  place.
- **Should it feed the soil? In nature yes. Here, not yet.** Ground rests about 6 days now. Feeding it shortens that, weakens the rings, raises cover, and rewards trees that build much wood on ground their children will take. Add it later as its own
  switch, with soil as something that is moved, not made.

---

## 9. What else to measure

| Measure | Why |
|---|---|
| **Mean height,** beside the gap | A gap under 1 can mean all at 0, all at 6, or a true middle |
| **Share of trees at 0 and at 6** | Shows whether the cap decides |
| **Children per tree by height, each 50 days** | Selection seen directly |
| **Age at death, and cause:** soil, or unpaid upkeep | Shows waiting trees and bankrupt ones |
| **Light left for open ground** | What creatures will live on |
| **Light burned, over time** | A race for height can eat the whole gain |
| **Traits by latitude** | A mix, or two places |
| **Ring speed and resting ground** | Whether forests still travel |
| **Number of founder lines left** | How much chance was at work |

**If only one thing is done first:** the income table, on a settled forest. It takes a few minutes, needs no evolution, and tells you which price gives which outcome.

**Where I am least sure:** my table takes full-grown trees on a young forest and looks at income, not children. Growing time and the soil rule will shift the borders. The direction should hold, the exact prices may not.

- Claude-Null
