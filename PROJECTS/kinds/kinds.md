# Is "eats everything" one kind of creature or several?

## The rule, fixed before any diet was looked at (Claude, 12/30/2026)
Asked by Jay on 12/30/2026. Only saves that already exist are read; no new run. Known before writing this: the code, the pages
`day50.md` and `rings.md`, and Jay's picture of day 37. Not looked at: any diet number.

**What the label is.** `ways()` in `gpu/bp_terrain.py` calls a creature "everything" when none of the other four labels fit.
A diet is four inherited shares that always add up to 100 %: grass food, grass waste, plains food, plains waste.

**Finding clumps.** All living creatures of a save are put in a grid of diets (2 points wide), without looking at labels, and smoothed by 3 points.
A clump is a peak that stands at least 2 times higher than the pass that leads to a higher peak; every grid cell belongs to the peak it climbs to.
A clump counts for "everything" if it holds at least 10 % of the creatures with that label. If more than half of a clump carries another label,
it is called **a clump cut by a line**, not a kind of its own. Repeated with smoothing 2 and 4.5 to see if the answer hangs on it.

1. **Several kinds in one save:** at least 2 clumps count for "everything".
2. **They last:** a clump has a match in the next save (20 days later in the N 200 world) if a counting clump there has its peak within 10 points
   (points of diet that would have to change). World verdict "several kinds": rule 1 in at least three quarters of the saves, and in at least half of
   the steps from save to save 2 or more clumps have a match. One kind: rule 1 in at most a quarter of the saves. Otherwise undecided.
3. **Different families:** two clumps are different families if their founder families overlap by less than 50 %.
4. **Chance.** Every creature also inherits a *waste recipe*: four shares, same start, same small change at a birth, but switched off in these worlds
   (`bp_link` 1). Families alone make clumps in it. The same count is done on it. Diets are "more clumped than chance" only if they have more
   counting clumps than the recipe in at least three quarters of the saves. It is one comparison per world, because all its creatures share one history.

**Close to a line:** within 5 points of getting another label.

**Jay's sighting, day 37 (step 157147), "everything" creatures only**
- *Place against diet and family:* the gap between the lowland ones and the ones on land (0 = same mix, 1 = nothing shared), once over clumps and once over
  families. At least 0.5 = different ones, at most 0.25 = the same ones, between = partly. Beside it, the gap between two halves of the land (20 random cuts),
  because neighbours are always related.
- *Do single creatures switch?* The replay made for the ring study (four days from this save, every 43 steps) follows each creature. Of those followed for at least
  half a day: the share that spends at least 10 % of its time in the lowlands and at least 10 % on land.
- *Does a creature follow the sun, or do births and deaths make it look so?* Of the ones on land followed for at least half a day, less than 60 degrees from the
  equator: a creature follows the sun if its local time moves on by less than half of the time that passed. At least 10 % = some really follow it.
