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
| Jay | not given | |
