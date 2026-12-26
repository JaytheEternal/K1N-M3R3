# Consult 28 answer: last soundness check of the bonding plan (Claude Science, 12/26)
**Read:** draft 8 (with the 4:49 PM changes), consults 25 and 27, the draft 6 review with its code, the lowlands verdict, and the step, birth, save and terrain code on main (b6d6f4f).
**Computed** (cloud CPU): about 2,700 small gene and race worlds in the review's four settings, 36 bond worlds on consult 25's real-speed sun strip, and the ground on each cube face, measured from the map picture.
**Not run:** anything in Kinmere or on the PC. The gene model has no space, no brains and no bodies. It tests how well we can read a result, not who will bond.

## 1. Verdict: BUILD, WITH FIXES
The bond rules, the build order and Jay's choices are sound. Nothing I found is a reason to stop. But as written, the study would probably end in "not shown" even if bonding helps, for two reasons:
- **Sharing can hide bonding.** Both start mixed together, and a cost of open valves lands on *stay*.
- **The reading rule is too weak.** "All 4 worlds past the bar" misses a 5 % advantage most of the time.

Both can be fixed. The study grows from under 2 to about 3 GPU hours, before the unknown cost of bonds.

| # | Fix | When |
|---|---|---|
| 1 | Run every stage 1 and 2 world twice: valves free, and valves shut | **Before the build** (a switch) |
| 2 | New reading: compare close relatives, average the worlds | **Before the build** (one extra label per creature) |
| 3 | Build the genes first and try them on a gene with a known advantage | **Before the build** (order of work) |
| 4 | Give the gene draw its own seed | **Before the build** |
| 5 | Add body checks to the answer keys | **Before the build** |
| 6 | Race: 16 short draws instead of 4 long runs, no day 8 | Before stage 3 |
| 7 | Checks on the four new starting worlds | Before stage 0 |
| 8 | Wording: regions, stage 4, what "rejected" means | Before stage 1 |

## 2. Can stages 1 and 2 answer the main question?
**Not well with the present rule.** The table shows how often the four worlds find an advantage that is really there, for one way of life. The range covers the review's four settings.

| Four worlds, day 16 | Plan's rule | New rule |
|---|---|---|
| 5 % per birth, one-food sun eaters | 0-68 % | **40-100 %** |
| 5 % per birth, waste eaters (the smallest group) | 0-56 % | **13-98 %** |
| 10 % per birth, one-food sun eaters | 4-100 % | **98-100 %** |
| 10 % per birth, waste eaters | 4-100 % | **80-100 %** |
| Any false verdict | 0.3 % or less | 1 % or less |

With the two worlds of stage 1, the new rule finds 5 % in sun eaters 18-92 % of the time (plan 3-82 %), and gives a false sign in 1 % of cases or less (plan 4-12 %).

**Why it works.** Most of the luck comes from a gene riding along with a lucky family. The new reading compares creatures only with close relatives, so the family's luck largely cancels. It also uses every day, not only day 16.

**Fix 2, wording for "How a gene is read":**
> At the end of each day, every creature gets a second ancestor label, set to itself, and its children inherit it. One day later we count its living descendants. Creatures that shared an ancestor one day earlier and have the same way of life are compared with each other: did those with a higher *stay* leave more descendants? This gives one number per way of life and world, summed over days 2 to 16. The same number for the eight idle genes shows the luck.
> **Chosen / rejected:** averaged over the worlds, *stay* lies at least 3.5 standard errors above / below the idle genes, and the average gap on day 16 points the same way. The standard error comes from the idle genes, separately for each way of life: their spread x the square root of (9/8 / number of worlds). Anything else is "not shown". Two worlds give a sign, four a verdict.

- `set_family` already does this kind of labelling. It needs a second label buffer, copied at birth, plus the genes saved once a day.
- **Its blind spot:** if bonding mostly helps a creature's relatives and not itself, this reading sees only part of that. So always show the plain day 16 gap beside it. If the two point in opposite ways, the verdict is "not settled".
- Idle spread must be **per way of life**, not pooled. In the model, luck was 1.3 to 1.5 times larger in waste eaters than in broad eaters, and waste eaters are half of Jay's bet.

**Fix 4, wording for "Genes in step 1":** *"The starting gene values come from their own seed, stored in the save, separate from the world's seed."* The same starting world can then be run again with fresh genes. That gives new luck for 12 minutes and needs no new starting world. It does not replace seeds 8 and 9: only new worlds can support a claim beyond "in these worlds".

**Fix 3, a gene with a known advantage.** All my percentages come from a model. The real ones can be measured, and before the bond code exists:
> **Stage 0a, can we see anything?** Bonds off, two starting worlds, 16 days (24 min). Nine idle genes and one *test gene* that makes living up to 10 % cheaper. The new reading must call it "chosen". The same runs show the real luck.

If it is missed, we change the study before spending anything on bonding. This is a test of our instrument in a separate world, not a bonus for bodies. The 10 % is my judgement.

**Best use of the time:**

| | Runs | GPU time |
|---|---|---|
| 0a. Test gene | 2 x 16 days | 24 min |
| 0. First look | 1 day | 1 min |
| 1. Two worlds, valves free and shut | 4 x 16 days | 48 min |
| 2. The other two, the same way | 4 x 16 days | 48 min |
| 3. The race | 16 x 1 day | 12 min |
| 4. Who dominates (only if sun eaters choose bonding) | 4 x 16 days | 48 min |
| **Together** | | **about 3 h** |

Seeds 8 and 9 come after stage 2, and only if something was chosen or rejected. They cost about 2.4 h more (four starting worlds, eight runs).

## 3. *Stay* and *valve* together
**Yes, *stay* can fail only because of sharing.** I gave being attached a real 5 % advantage per birth and let a fully open valve cost something:

| Fully open valve costs | *Stay* gap on day 16 | Same, lowest third of *valve* | New rule after 4 worlds, sun eaters |
|---|---|---|---|
| nothing | 0.15 to 0.18 | 0.14 to 0.18 | chosen 88-100 % |
| 10 % | 0.01 to 0.06 | 0.05 to 0.12 | chosen 1-18 % |
| 30 % | -0.06 to -0.02 | 0.02 to 0.06 | **rejected 12-45 %** |

(Two of the four settings.) The valves do close over time, but too late. The costs are guesses, though consult 25's patchy toy lost half its births with open valves.

**Splitting by low and high *valve* is not enough.** Even the lowest third showed only a third to two thirds of the real gap, and not much at all when sharing is expensive.

**Fix 1, wording for stages 1 and 2:** *"Each starting world runs twice, with the same starting genes: once with* valve *free to evolve, once with all valves shut."* Read the pair like this:

| Valves shut | Valves free | Meaning |
|---|---|---|
| chosen | chosen | Bonding pays, with or without sharing |
| chosen | not chosen | Being attached pays, sharing spoils it |
| not chosen | chosen | Bonding pays because of sharing. The shut-valve race can't test this |
| rejected | rejected | Being attached itself costs |

Jay's bet is still judged in the valves-free worlds, as now. The low / high split can go.

## 4. If bonding is rejected everywhere
**With the shut-valve twin and the race we would know why:** sharing (the pair above), moving differently, moving blind, or being held together. Without them we would not.

**Do the bond numbers decide the answer?** On the sun strip, bodies lost with every setting, but the size of the loss moved a lot. Selection per day, four seeds:

| Setting | Bodies against loners |
|---|---|
| As planned (spring 1/4, rest 1, snap 4, damping 1/32) | -1.1 to -1.3 |
| Weaker spring (1/8) | -0.9 to -1.0 |
| Rest length 0.5 | -2.1 to -2.2 |
| Rest length 0 | -2.4 to -2.5 |
| No damping | -2.0 to -2.1 |
| Snap at 6 instead of 4 | the same worlds |
| **Nobody has a steady push** | **-8.4 to -9.1** |

- **How creatures steer matters far more than any bond number.** Kinmere's brains steer, the toy's don't. So the toy still can't predict the result.
- **Rest length 1 helps bodies**, probably because it keeps relatives off each other's food. That is part of being a body, so keep it, but say so: "holding together" includes "keeping apart".
- **Snapping never happened** in the planned setting: 0 snaps, against more than 10,000 bonds ended by a death. So the runs may never exercise that rule, and it needs its own test.
- Keep all four numbers. Changing them now would be tuning.

**What it means for step 1b.** A rejection covers parent-child bonds made at birth, in worlds whose brains grew up single. It does not cover bonds between touching creatures. If being held together is the cost, 1b will probably fail too, so go to eating (B8) first. If movement or sharing is the cost, 1b is still worth trying.

## 5. The race
**The readings are right, but the length is wrong.** Longer is worse here. Kinds are inherited unchanged, so a kind that starts in a lucky family keeps growing. In the model luck grows faster than the real difference.

**Fix 6: 16 draws of one day (four worlds, four fresh draws of the kinds each) cost the same 12 minutes as 4 runs of four days.** Chance of seeing a real edge of about 0.5 a day, all creatures together:

| | Calm settings | Hard-sweeping settings | False alarm |
|---|---|---|---|
| Plan: 60 % in all 4 runs, day 4 | 61-81 % | 3-20 % | 0-2 % |
| 16 x 1 day, average over 3 standard errors | 100 % | 11-100 % | 0-4 % |
| "Holding together", 16 x 1 day | 100 % | 1-90 % | 0-3 % |

In the hardest setting even this sees little. Then the answer is "not shown".

**Wording for stage 3:**
> 16 runs of one day: each starting world four times, with the six kinds dealt out afresh. For each comparison take the log ratio of the two kinds in each run. **Wins** = the average is above 0.1 a day and more than 3 standard errors above zero.

- **0.1 a day keeps Jay's 60 % bar:** a steady 0.1 a day gives 60 % after four days.
- **Drop the extension to day 8.** By then luck was larger still, and going on only when the result is close invites false wins.
- **Holding together** = (damped against loners) minus (copies a body against copies a loner). That is the plan's sum, written so the price of blindness cancels.
- **Overpowered** = damped wins against loners, loose, *and* own-way bonders.
- **Whoever bonds wins:** same rule, per way of life. It stays the weaker reading.
- One day says nothing about lasting gains. The daily numbers from stages 1 and 2 do.
- Bodies need a few hours to form, so also show each quarter of the day.

## 6. The map
**The new map looks right.** From the picture: 25 % lowland, 37 % first food, 38 % second food. All six cube faces have 22-27 % lowland and at least 34 % of each food, so copying loners will find a match on their own face.

**Two differences.** Lowland patches now run from tiny to about 7,500 squares, where all the square ones were equal. And all four worlds share this one map, so a regional result is about this map.

**Fix 7, check before stage 0:**
- Waste eaters at 5 % or more on each of the last four days, and one-food sun eaters at 10 % or more (the old R1 and R4 bars), in all four worlds.
- At least 4,000 creatures of every way of life, also counted separately in lowland and on land. Below that, no test there.
- Total sunlight equal to the square map's, energy books exact, and the saved map equal to the rebuilt one after loading.
- If one world fails, report it and ask Jay. Don't redraw maps until one passes.

**Still leaning on the square map:** the way-of-life table, "at least 27,000 creatures", and the luck settings, which were fitted to its families. Refill the first two from the new runs. Stage 0a replaces the third. `extend()` rebuilds the map and refuses a mismatch, so it must know which map a world uses.

## 7. The answer keys
**Good, but they would miss some wrong rules.** Recomputing single steps in numpy catches arithmetic mistakes. It misses rare events and any rule that both versions got wrong the same way.

**Fix 5, add to build part 1:**
- **On every table row of every run:** each bond is listed by both partners; no bond to a dead or empty slot; no pair twice; and **number of bonds = creatures minus bodies** (loners count as bodies). In step 1 bodies are trees, so that must hold exactly. It catches stale, doubled and wrongly joined bonds. Step 1b allows loops, so it ends there.
- **A bond book, like the energy book:** bonds now = bonds before + made at birth - ended by death - snapped. Exact, every row.
- **Hand-worked cases with noise and brains off:** two creatures at a known distance; a pair across each of the 12 cube edges; a chain whose middle dies; a parent with 6 bonds giving birth; a slot freed and reused in the same step.
- **Force a snap** by placing a pair 4.1 squares apart. Normal runs may never do it.
- **Pushes and flows cancel:** with the speed limit out of reach, all spring forces in a pair add up to zero (turned at edges), and so do all energy flows.
- **Genes:** with bonds off, *stay* and *valve* must behave like idle genes.

Planted bugs should include a bond kept after a death, a speed not turned at an edge, the parent's *stay* used instead of the child's, and the larger valve used instead of the smaller.

## 8. What can be dropped
- The extension to day 8, and the low / high *valve* split.
- The race kinds stay out of the build until stage 1 is in, as planned.
- Keep eight idle genes, all six kinds, stage 0 and the 16 days.

**Fix 8, wording:**
- **Regions bet:** compare the lowland-minus-land difference in *stay* with the same difference in the idle genes, averaged over the four worlds, 3.5 standard errors. The main bar was not made for a difference.
- **Stage 4:** the twin must have the same starting world, map and day. Also run one twin twice with different gene seeds (12 min more). If those two differ by 5 points or more, the 5-point bar means nothing.
- **"Rejected" means** "worse than staying single, in these worlds, for creatures whose brains grew up single".

## 9. Forecast, before any run
These are gut numbers. The models don't support anything sharper.

| After stage 2, valves free, new rule | Consult 25 | Now |
|---|---|---|
| *Stay* chosen in both one-food sun eaters | 30 % | **15 %** |
| *Stay* rejected in the waste eaters | 50 % (at least one of two guilds) | **45 %** |
| *Stay* chosen in at least one way of life | not given | **30 %** |
| *Stay* rejected in at least one way of life | not given | **65 %** |
| *Valve* below the idle genes in most ways of life | 55 % | **75 %** |
| If bodies win anywhere, movement explains at least half | 65 % | **60 %** |
| *Stay* does better with valves shut than free | not given | **75 %** |

**After stage 1:** a sign against bonding somewhere, 50 %; a sign for it somewhere, 25 %.

**Where I differ from consult 25:** I am less hopeful for the sun eaters, because sharing pulls *stay* down and bodies lost on the strip under every setting. I am surer that valves close.

**Jay's settled choices** all stay: genes first, damped bonds, no bonus, valves shut in the race, six kinds. None of them breaks the study. Two things here are new and Jay should see them: the shut-valve twin in stages 1 and 2, and the race's shorter runs.

## Limits
- 24 to 64 model worlds per case, so the percentages are rough, and false rates near 1 % especially.
- The model holds 40,000 creatures, Kinmere about 360,000. That should help the real reading, but I haven't shown it.
- The new rule was picked after comparing several on these worlds. Stage 0a is its honest test.
- The code notes come from reading, not running. The map numbers come from a picture, not the map file.

**Code and data beside this file:** `28-gene-model.py`, `28-gene-model-first.py`, `28-race-model.py`, `28-strip.py` with `28-strip.jsonl`, and `28-cells.py` (every step in order).
