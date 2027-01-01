# Do own-waste eaters really gain, or do creatures slide over a line?

Asked 1/1/2027, after the Owner saw own-waste eaters thrive in the 16-day worlds ("Yes I think its something very much worth checking"). Saved files only, on the processor: no run, no card, nothing in `gpu/` changes.

## The method and the reading, fixed before any diet of these worlds was looked at

Known when this was written: `long-run.md` (shares by label, and which label the ancestors had), `who-eats.md` (in earlier worlds most own-waste eaters are nearly grass or plains eaters) and `kinds.md`. Not looked at: any diet number of these worlds.

**What a diet is.** Four inherited shares that add up to 100 %: grass, grass waste, plains, plains waste. They say what a creature *can take up*. They are not a count of what it ate.

**The label.** `ways()` in `gpu/bp_terrain.py`: 75 % or more from one fresh food = grass or plains eater. Below that, if its two largest shares are one fresh food and the waste of that same food, and together 80 % or more = own-waste eater. 75 % or more waste = waste eater. The rest = everything.

**What the saves hold.** Diets were written down only in whole-world saves; the daily files hold the label and each creature's ancestor of the day before. So:

| | diets | labels and ancestors |
|---|---|---|
| start, day 16, both worlds | yes | yes |
| bodies, day 18 (`spacing/day`, without the new directions; its own short run) | yes | no |
| bodies, real and borrowed touch | day 32 | every day |
| no bodies: clear, other dice, drifting clouds, frozen clouds | day 32 | every day |

Diets "over the days" can therefore only be shown at the start, near day 18 and at the end. The chain of daily ancestors links each creature of day 32 to its ancestor of day 16, and both diets are known.

**Checks first:** the labels worked out from the saved diets must equal those in the daily file, creature by creature; every ancestor must be a living creature of the day before.

1. **How the diets are spread.** For each of the four foods: mean, and the tenth, half and nine tenths points. Then, among creatures whose two largest shares are a fresh food and its own waste, together 80 % or more (own-waste, and the grass and plains eaters beside them): the fresh food's share in bins of 5 points. **Separate groups at the line:** the lowest bin from 65 to 85 % holds at most half of the highest bin on each side of it. Otherwise **no gap at the line**: the cut runs through a crowd.
2. **Moving the cut** to 65, 70, 75 and 80 %, all else the same. **The rise does not hang on the cut** if at 65 % and at 80 % it is at least two thirds of the rise at 75 % (in points). The rise = share on day 32 minus share on day 16.
3. **Sliding or growing.** The rise at 75 % is split exactly, over all creatures of day 32 and their ancestors of day 16:
   - **Families grew:** the share of day 32 whose ancestor was already an own-waste eater, minus the share of own-waste eaters on day 16.
   - **Changed label:** those who became own-waste eaters, minus those whose ancestor was one and who are not. Split by how far the diet moved, in points that went to another food: **slid** = less than 10 points, **really changed** = 10 or more. Also given for 5 and 15.
4. **Chance.** Each creature also inherits four shares that do nothing in these worlds (the idle waste recipe), with the same kind of small change at birth. They get the same labels, the same table and the same split. A rise in diets not clearly above that of the idle shares says nothing about selection. It is one comparison per world, because all creatures of a world share one history.

**What this can't show:** what anyone ate; why bodies favour a diet; whether 16 days of few surviving lines would come out the same with other dice.

## Bet

| Who | Bet | Counts as right if |
|---|---|---|
| The coordinator (Claude) | At least a third of the rise is creatures crossing the line (65 %) | "slid" is at least a third of the rise in both worlds with *real* touch; in one of them = half right |
| Jay | "I say at least at least a half, maybe 4/6ths is closer, 70% sure." | "slid" is at least half of the rise, same two worlds |

Jay's bet came at 4:26 PM ET, 1/1/2027. Claude had opened the numbers a minute before (4:25 PM); Jay had been shown none. How a bet counts as right was fixed before the numbers, for "slid"; for Jay's share the same rule is used.

# Result (1/1/2027)

**In short: the line runs through the middle of a crowd, so the label makes the change look bigger than it is. In the mixed world the whole net rise comes from lines that changed label, most of them by a move of 5 to 15 points. Among the specialists two thirds is families that already were own-waste eaters and grew. Over all creatures, the share of waste in the diets did not change.**

Every check held: labels worked out from the diets equal the daily files in all worlds, and no ancestor is missing in any chain. Tables: `own_waste_diets.py`, counts asked for later: `own_waste_more.py`. Picture: `own-waste-diets.png`.

**1. One crowd, no gap at the line,** at the start and in every world. On day 16 the fullest bin was 75 to 80 % fresh food, directly above the line: 21.0 % of all creatures (mixed) and 21.5 % (specialists). By day 32 with real touch the fullest bin lies below it (65 to 70 % and 70 to 75 %).

Mean share of each food, and in brackets the tenth / half / nine tenths points:

| | grass | grass waste | plains | plains waste |
|---|---|---|---|---|
| mixed, day 16 | 32.3 (1 / 18 / 80) | 18.2 (1 / 18 / 37) | 34.9 (1 / 21 / 83) | 14.6 (1 / 13 / 34) |
| mixed, day 18, bodies, own short run | 32.7 (2 / 15 / 78) | 18.0 (2 / 19 / 36) | 35.4 (2 / 20 / 81) | 13.9 (1 / 12 / 37) |
| mixed, day 32, real touch | 32.0 (1 / 16 / 74) | 18.1 (3 / 16 / 36) | 35.2 (4 / 16 / 77) | 14.7 (1 / 13 / 37) |
| specialists, day 16 | 32.5 (1 / 12 / 80) | 17.7 (1 / 14 / 42) | 36.0 (2 / 19 / 82) | 13.9 (1 / 14 / 30) |
| specialists, day 18, bodies, own short run | 33.1 (1 / 12 / 80) | 17.5 (2 / 13 / 41) | 35.2 (3 / 18 / 76) | 14.2 (1 / 13 / 31) |
| specialists, day 32, real touch | 33.4 (2 / 13 / 76) | 17.2 (2 / 14 / 38) | 34.8 (3 / 17 / 75) | 14.7 (1 / 13 / 37) |

Both wastes together: 32.8 % on day 16 and 32.8 % on day 32 (mixed), 31.6 and 31.9 % (specialists).

**2. The rise hangs on the cut,** by the rule, in both *real* worlds. It is a rise at every cut, but its size goes from 3 to 29 points.

| own-waste eaters, rise in points, with the cut at | 65 % | 70 % | **75 %** | 80 % |
|---|---|---|---|---|
| mixed: real touch (11.5 to 40.4 % at 75) | +8.5 | +24.0 | **+28.8** | +18.1 |
| mixed: borrowed touch | +1.5 | +8.1 | **+17.5** | +10.4 |
| mixed, no bodies: clear / other dice / drifting / frozen clouds | +4.2 / 9.0 / 2.7 / 5.4 | +7.6 / 13.0 / 10.7 / 13.7 | **+5.8 / 12.6 / 16.0 / 18.3** | -3.3 / 3.2 / 13.6 / 13.9 |
| specialists: real touch (20.9 to 44.5 % at 75) | +3.3 | +16.5 | **+23.6** | +11.6 |
| specialists: borrowed touch | +5.9 | +13.4 | **+16.2** | +4.0 |
| specialists, no bodies: same order | -0.1 / 1.9 / 0.5 / 5.0 | +0.8 / 2.7 / 1.4 / 9.5 | **+3.4 / 0.2 / 5.4 / 18.0** | +6.0 / -0.3 / 5.8 / 15.9 |

**3. Sliding or growing.** Points of the rise at 75 %:

| | rise | families grew | changed label | of that slid (< 10 points) | really changed | slid, share of the rise, limit 5 / **10** / 15 points |
|---|---|---|---|---|---|---|
| mixed, real | +28.8 | -4.8 | +33.6 | +6.6 | +27.0 | 3 / **23** / 72 % |
| specialists, real | +23.6 | +15.7 | +7.9 | -0.1 | +8.1 | 0 / **-1** / 28 % |
| mixed, borrowed | +17.5 | -1.3 | +18.8 | +11.8 | +7.0 | 16 / **67** / 90 % |
| specialists, borrowed | +16.2 | +1.4 | +14.8 | +6.8 | +8.0 | 8 / **42** / 83 % |

- **Two different stories.** In the mixed world the old own-waste families together lost share, and the whole net rise is lines that changed label; on day 16 they were grass eaters (52 %) and plains eaters (48 %). Among the specialists two thirds is families that were own-waste eaters on day 16 and grew.
- **The answer hangs on what counts as a small step.** Of those who became own-waste eaters, 60 % (mixed) and 84 % (specialists) had moved 5 to 15 points, so a limit at 10 cuts through them too.
- **Few lines.** Those who became own-waste eaters come from 9 ancestors of day 16 in the mixed world (three of them give 69 %) and 6 among the specialists (one gives 86 %).

**4. Chance.** The idle shares, labelled the same way, change by -3.3 to +7.2 points over all twelve worlds (mixed real +0.5, specialists real -1.0). The diets' rise is far above that in all four worlds with bodies. But lines of diets moved about as far as lines of idle shares (half of them 10 and 9 points, against 10 and 11), and few idle shares sat near the line (24 and 6 % in the same band, against 59 and 67 % of the diets), so they had less chance to cross. This comparison is weaker than it looks.

**Asked after the tables were read; explains, decides nothing:**
- **Nobody in the worlds with real touch lives mostly on the waste of their own food.** Own-waste eaters take up 50 to 75 % from one fresh food, and on average 24 to 25 % from waste. Four of five take up 65 % or more from the fresh food. In all twelve worlds at most 1,677 creatures lie below 50 %.
- **Those who became own-waste eaters** went from 15 to 20 % own waste (mixed) and 6 to 16 % (specialists). In the mixed world they gained more of the two *other* foods (+7 points) than of their own waste (+5).
- **Creatures whose largest food is fresh, and the same one as their ancestor of day 16** (69 to 80 % of all): own waste +2.7 and +3.4 points with real touch, -0.5 and -0.3 with borrowed touch, -1.7 to +1.9 without bodies. So a real move towards own waste is there with real touch, about three points; with borrowed touch there is none, though the label rose by 16 to 17 points.

## What it can't show
- What anyone ate, or why bodies favour these diets. Births still speak for a real advantage in the first two days (`long-run.md`), but by label, so the same line runs through that.
- How diets moved day by day: only the start, day 18 of another short run, and day 32 hold diets. Saving the four shares in the daily files would end that.
- Whether other dice give the same: a handful of lines decide each world.

## The bets

| Who | Bet | Came out |
|---|---|---|
| The coordinator (Claude) | At least a third slid (65 %) | No: 23 % (mixed) and none (specialists) |
| Jay | At least half, maybe two thirds (70 %) | No by the same rule. With 15 points as a small step: 72 and 28 %. The idea behind it, that the line exaggerates, holds |

**For the question how to name creatures:** the line at 75 % is not a place where creatures divide. Two creatures a few points apart get different colours, and moves of 5 to 15 points in 16 days gave 21 % (mixed) and 13 % (specialists) of all creatures a new colour.
