# Spec FOREST-ALONE: trees that inherit traits, no creatures (1/1/2027)

Goal: one processor-only program that answers **whether tall and low trees can last side by side**. It does not answer how tall trees "want" to be: we choose the price of wood, and the price steers the typical height.
Agreed by the Owner on 1/1/2027, with the changes of Claude-Null's answer 45 (`reviews/45-evolving-forests_answer_claude_science.md`).

**Rules for the coder.** Python and numpy only. No graphics card. Change nothing in `gpu/`; import from it. Floats are fine here. Where this page is unclear or looks wrong, stop and ask; don't fill the gap. Put any choice of your own in `NOTES.md`.

Files to make, all in `PROJECTS/forests/`: `forest_alone.py` (rules and one run), `income_table.py` (step 1), `test_forest_alone.py`, `run_all.py` (all runs, resumable), `read_runs.py` (tables of part E).
Ready to reuse: `blockers_all()` in `shade-and-speed.py` (beside this page; trees look too, from their own tops), `gpu/forest_ref.py` (`init_state`, `light16`, `tick`), `PROJECTS/trees/tall_trees.py` (`Tables`), and the set-up lines of `shade-and-speed.py` for the globe, `nbr`, `K` and the `wgpu` stand-in.

## A. Time, light, units
- Globe N = 64, S = 24,576 squares. 1 tick = 0.01 day. Light and energy are updated every 5th tick (dt = 0.05 day), when `t % 5 == 0`; soil, deaths and births every tick.
- Sun at tick t: `gc.sun_vector(p, (t % 100) * 43 + 22)`, light `L = gc.sun_light(p, g, K, sv)` as float.
- Unit of energy **u** = what half the light of an average square gives in one day. In one update, light x is worth `x / (0.5 * mean(L over all squares)) * dt` u.
- **Shade rule, `through` = 0.5.** `by = blockers_all(...)` with the trees' heights now (squares x 65536, uint32). A blocker takes half the light of the square behind it. What is left goes on: an open square keeps it; a blocked tree banks half of what is left. So a free tree banks 0.5 L, a blocked tree 0.25 L, its blocker gets 0.5 L extra. Only the first blocker counts. `through` = 0 (used only in step 1): a blocked tree banks nothing, its blocker still gets 0.5 L.

## B. A tree
State per square: cover, soil (0 to 1), height h, store s, fruit pot f, seed level q, income average a, age, wood w, and the traits. Traits, all floats:

| Trait | Range | Meaning |
|---|---|---|
| H | 0 to 6 | height it grows to |
| F | 0 to 1 | share of spare energy for fruit |
| C | 0 to 1 | kind of fruit, share of plains food. No effect here |
| W | 0 to 1 | fruit drops when the pot holds 2 W u; 0 = at once |
| Z | 0 to 6 | no effect at all |

**Each energy update, for each tree, in this order:**
1. Income e (u) is added to s. `a += (e / dt - a) * dt` (average over about a day).
2. Living: `s -= 0.8 * k * h**2 * dt`. Counted as *burned*. If s < 0: burn only what was there, and the tree dies, cause *debt*.
3. Reserve `R = 0.75 * 0.8 * k * h**2` (three quarters of a day of living, to get through the night).
4. If h < H and s > R: all of s - R goes into wood. Wood for height h holds `w = k * h**2`, so the new h is `sqrt((w + s - R) / k)`, at most H; the rest stays in s.
5. If h = H and s > R: the spare x = s - R leaves the store. F x goes to the pot f, the rest is seeds: `q += (1 - F) * x`, counted as *seeds*.
6. If f >= 2 W: the pot drops, counted as *fruit*.
7. `q *= 0.5 ** dt` (seeds count for about a day).

(Living costs 0.8 k h² a day and wood k h² once. At a life of 5 days that is k h² a day together.)

**Each tick:**
- *Soil under trees:* `soil -= soil * 0.0025 * (0.5 + 0.5 * a / E0)`. E0 is a fixed number from step 1. *Soil on free ground:* as in `forest_ref.tick`, the same `kq32`.
- *Death by soil:* soil < 0.3 and chance 0.02, as in `forest_ref`. Cause *soil*.
- *At any death:* w + s + f goes to *heap*; the square remembers the traits; h, s, f, q, w become 0.
- *Birth:* a free square with soil >= 0.8. For its four neighbours `m = sum(min(q_i / Q0, 4))`, at most 4; trees only. Chance per tick `0.08 * soil * light16/65536 * (m/4)**2`, plus the rare sprout `1e-6 * soil**4`. The chance still grows with the **square** of the neighbours' seeds, as today. The parent is one of the four, drawn in proportion to q_i. A rare sprout takes the traits last remembered by its square.
- *A newborn:* h, s, f, q, w, age = 0, a = E0 (so its first day uses ground normally). Its traits are the parent's plus normal noise: 0.05 on H and Z, 0.05/6 on F, C and W. Values past an end are mirrored back.
- Deaths and births of one tick use the state before the tick.

**Start of every run.** 400 days of today's rule (`forest_ref.tick`, same seed), saved once per seed and reused. Then each tree gets its traits, h = H, w = k H², s = R, a = E0, q = Q0, age 0. Every free square gets remembered traits drawn the same way. Day 0 is here; the first 50 days are never read.
Dice: `numpy.random.default_rng([seed, run_number])`, nothing else.

**Switches:** `shade` (on / off: nobody blocks anybody and open ground loses nothing); `soil_rule` (half / fixed: the bracket is 1); `mutation` (and a day to switch it off); `luck` (at birth and at the start a tree *grows* to the H of a random other living tree, but passes on its own); `k`; starting traits.

## C. Step 1: the income table (do this first, then stop)
On the forest of day 400, seeds 1, 7, 8. Heights only, no costs, nothing grows or dies.
- For each others' height and own height in 0, 1, 2, 3, 4, 5, 6: a random 5 % of the trees get the own height, all others the others' height. Income per marked tree over one whole day (20 updates), in u. Do it for `through` 0.5 and 0.
- Write `income.csv` (seed, through, others, own, income, trees) and a printed table of the three-seed means.
- **E0** = income at (others 0, own 0), `through` 0.5.
- **Slope b** = mean over others' height 1, 2, 3 of (income at own + 1 less income at own - 1) / 2, `through` 0.5.
- **Price:** for a target height T, `k = b / (2 T)`. Try T = 2, then 1.5, then 1. Take the first for which a forest all of height T keeps at least a quarter: `1 - k T² / income(T, T) >= 0.25` (straight line between whole heights). None: stop.
- **Q0** = `(income(T, T) - k T²) / ln 2`: the seed level of an ordinary tree.
- **Forecasts** in `forecast.md`, before any run. ~~The best height at k is T, at k/2 it is 2T, at 2k it is T/2~~ (struck 1/1/2027: wrong, see answer 47 and `forecast.md`). Now: the tall type gets lower as the price rises, about 5, 4, 2 at k/2, k, 2k.

**Stop here.** A Claude thread checks the table before the runs start.

## D. Step 2: the runs
**Changed on 1/1/2027 after Claude-Null's answer 47, agreed by the Owner, before any short run:** the common type settles alone for 100 days first, and 12 invasion runs at k/2 and 2k stand in place of the 6 long price runs. 51 runs.
"Mixed" start: H and Z even between 0 and 6; F, C, W even between 0 and 1.

| Name | Runs | Days | What differs |
|---|---|---|---|
| main | 6 (seeds 1, 7, 8, 11, 12, 13) | 1,000 | mixed start; mutation off from day 800 |
| luck | 6, same seeds | 1,000 | as main, `luck` on |
| start | 4 (seeds 1, 7) | 1,000 | all H = 0.5, or all H = 5 |
| noshade | 3 (seeds 1, 7, 8) | 1,000 | `shade` off |
| soilfixed | 2 (seeds 1, 7) | 1,000 | `soil_rule` fixed |
| invade-A | 6 (seeds 1, 7, 8, both ways) | 300 | low and tall type from `main`, see below |
| invade-B | 6, same | 300 | low = T/2, tall = 3T/2 |
| invade-half | 6, same | 300 | k/2, low 1, tall 5 |
| invade-double | 6, same | 300 | 2k, low 0, tall 2 |
| neutral | 6 (seeds 1, 7, 8, 11, 12, 13) | 300 | all H = T, 5 % marked |

*Invasion runs:* no mutation; F = W = 0, C = 0.5. Two types that differ only in H. All trees and remembered squares start as the common type and live alone for 100 days. Then a random 5 % of the trees, and of the remembered squares, turn into the rare type, and days count from there. A turned tree that is too tall is cut to its new height (wood to the heap); one that is too low grows and pays for it. `neutral` runs the same way. Both ways: tall rare among low, and low rare among tall.
*Types of invade-A,* fixed by this rule and not by eye: low = the 10 % point, tall = the 90 % point of H over the living trees of the six `main` runs, mean of days 600 to 800. If they lie less than 1 square apart: their middle minus and plus 0.75, kept between 0 and 6.
*Types at k/2 and 2k,* from `income.csv` by rule: among heights 0 to 5 the pair whose smaller advantage when rare is the largest. Tall's advantage = income(low, tall) - income(low, low) - k (tall² - low²); low's = k (tall² - low²) - income(tall, tall) + income(tall, low); the first height is the others'.

Order: main, luck, invade-A, invade-B, neutral, then the rest. Write every 10 days; a stopped run starts again from its last save. Estimate: about 10 minutes for a long run and 2 for a short one on one core, so about 1.5 hours on four cores. Time 10 days first. If a long run would take over 25 minutes, stop and say so.
**On the Owner's PC:** low priority, at most half the cores, nothing on drive C (temp files too).

**Written every 10 days:** share of squares with trees; resting and rested free ground; H and Z: mean, 10, 50 and 90 % points, a 24-bin count, all also for latitude below 20, 20 to 45 and above 45 degrees; share of trees with H below 0.25 and above 5.75; heights now (mean, 24 bins); F, C, W means; births, and births per tree by H in steps of 1; deaths and mean age at death by cause; light on open ground as a share of all light; energy burned, into wood, seeds, fruit, heap; founder lines left (each starting tree and each starting remembered square has a number, inherited). In invasion runs: share of the rare type, whole globe and the three bands.

## E. Reading, fixed now
**Broken, don't read:** forests on less than 5 % or more than 60 % of squares at any time after day 50, or a failed book check.

**1. Does a mix last? (the main question)** Judged by `invade-A`, and by `invade-half` and `invade-double` for other prices.
- A type *rises from rare* if its share, mean of days 150 to 200 after it was added, is above the bar in all three seeds. Bar = the larger of 10 % and the highest share any `neutral` run reaches in the same days.

| Result | Meaning |
|---|---|
| Both types rise | **A mix lasts at this price.** Plain "a mix lasts" only if both also rise at k/2 or 2k |
| Only one rises | That type takes over |
| Neither rises | Whoever is there first stays |
| Seeds disagree | Not settled |
| The common type falls below 5 % of squares while alone (days 50 to 100) | **It can't live alone:** say so, and don't count that run as a rise |

- If both rise, look at the bands: a mix *side by side* needs one band in which both hold at least 10 % in all six runs. Otherwise it is *two places*, and we say so.
- `invade-B` is shown beside it and can't overrule it.

**2. What evolves?** From `main`, days 600 to 800, beside `luck`: mean H, its points and its bins; the same after mutation stops (day 1,000). No rule here. A narrow gap alone proves nothing, and the spread of Z is not a yardstick.
**3. Does shade cause height?** Mean H of `main` above `noshade` by at least 0.5 in all three shared seeds.
**4. Does the start matter?** Low and tall starts end within 0.5 square of each other (mean H, days 600 to 800) in both seeds: no.
**5. Price:** the tall type gets lower as the price rises: about 5, 4, 2. Shown, not judged. How tall trees are comes from the price and is never a finding.
**6. Soil rule:** `soilfixed` beside `main`, same seeds: mean H, cover, age at death.
**7. Fruit:** without carriers F should fall below 0.05 by days 800 to 1,000. This checks the code; it is not a finding.

## F. Tests, all must pass before step 1 counts
1. **Today's rule comes back:** `shade` off, k = 0, all H = 0, F = 0, `soil_rule` fixed, and every tree counted as q = Q0: cover within 0.02 and mean life within 0.3 days of `forest_ref` over days 100 to 200 (about 0.33 and 4.8).
2. **Energy book:** income = burned + wood + seeds + fruit + what lies in stores and pots + what of stores and pots went to the heap; starting stores counted. Off by less than 1 part in a million over 20 days. Wood that goes to the heap is counted in *wood* already.
3. **Light book:** each update, light banked by trees + light left on open ground + light that reaches the ground under trees = all light.
4. Two squares by hand: a tall tree beside a low one, sun from the side: incomes 0.5 L own + 0.5 L extra, and 0.25 L.
5. A tree of H = 2 in full light lives through a night; one of H = 6 in deep shade ends in debt.
6. With `luck` on, a child's own H comes from its parent and its grown height doesn't.
7. Same seed twice: the same files. Stopped and continued: the same files.

## G. Claude-Null's numbers: what was checked again
Checked by a Claude thread on 1/1/2027:
- **Settling** (`settle-check.py`, `.txt`, 3 worlds): cover 0.29 to 0.32 by day 200 and 0.33 by day 600; tree life 4.8 to 4.9 days; rested free ground 0.20 to 0.21 at day 600. Agrees. The 5.7 to 6.6 days and 19 to 23 % in our note came from a forest only 30 days old.
- **By arithmetic:** the soil table (44, 4.9 and 1.4 days) and the price rule: 0.24 gives a best height of 2 and keeps 28 %.

Not checked: the income table (step 1 makes it again, with a softer shade rule, so it will differ), drift of traits without effect, founder lines, 740 steps of descent, 9 against 40 minutes, log decay in nature.

## H. Not in this test
Creatures. Fruit that spreads seeds (1 % and 10 % of new trees): waits until distances are measured from real creatures, as Claude-Null advises. Rot feeding waste (the heap is only counted). **Rot feeding the soil: wanted by the Owner, later, as its own switch.**
