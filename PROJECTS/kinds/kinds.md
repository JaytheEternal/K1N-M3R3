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

---

# Results (12/30/2026)

**Short answer: several kinds.** On day 37 of the N 200 cloud world the label covers three groups: two families that travel with the sun (30 %),
lowland mixers that live mostly on waste (24 %), and the broad edge of the ordinary grass and plains eaters, which stay in place (45 %).
Jay's sighting was right. Picture: `kinds.png`. Read: 6 saves of the N 124 world (they are also the "day 50 world"), 18 of the N 200 cloud world.

## The fixed rules, read off
| | N 124, no clouds (6 saves, day 6 to 49) | N 200, clouds (18 saves, day 3 to 291) |
|---|---|---|
| 1. At least 2 clumps count | 6 of 6 | 18 of 18 |
| 2. At least 2 matched in the next save | 5 of 5 steps | 11 of 12 steps |
| 3. Family overlap between two clumps, highest | 1 % | 0 % |
| 4. More clumps than the idle recipe | 1 of 6 (fewer in 1) | 12 of 18 (fewer in 4) |

- **Verdict: several kinds, they last, and they are different families.** The same with smoothing 2 and 4.5 (highest overlap there 16 %).
- **Not more clumped than chance.** The idle recipe breaks into about as many clumps, because a few founder families are left and each keeps its own numbers.
  So the clumps alone do not show that evolution made these kinds. Not part of the rule: in the N 200 world 31 of 34 diet clumps stayed in place from save to save, 13 of 27 recipe clumps did.
- **No diet at all: nobody**, in any save. The four shares always add up to 100 %, so the line in `ways()` for it never applies.
- **Close to a line** (within 5 points of another label): 62 to 84 % in the N 200 world from day 37 on; in the N 124 world 72 to 85 % up to day 14, 28 to 36 % after.

## The clumps (grass food / grass waste / plains food / plains waste, means of the "everything" creatures, N 200 day 37)
| Clump | Diet, % | Part of the label | In the lowlands | All its creatures, by label |
|---|---|---|---|---|
| plains-leaning | 8 / 14 / 65 / 12 | 55 % | 13 % | 27 % everything, 39 % own waste, 34 % plains |
| waste-leaning | 13 / 47 / 20 / 20 | 24 % | 80 % | 65 % everything, 35 % waste |
| grass-leaning | 65 / 12 / 16 / 7 | 20 % | 12 % | 9 % everything, 66 % own waste, 24 % grass |

By the rule, the plains-leaning and grass-leaning clumps are **cut by a line**: most of their members carry other labels. Only the waste-leaning clump is mostly
"everything", and only up to day 80; later it leans further to waste and most of it is labelled waste eater. In the N 124 world the clumps that are mostly "everything" hold
60 to 81 % of the label from day 14 on. So what the label means changes from world to world and with time.

## Jay's sighting, day 37
- **Different ones, by the rule:** the gap between lowland and land is 0.59 over clumps (halves of the land: middle 0.27, highest 0.36) and 0.59 over families.
  The family figure is weak evidence: halves of the land differ almost as much (middle 0.49, highest 0.58).
- **Single creatures do cross the coast:** of 157,608 followed for at least half a day, 57 % spent at least a tenth of their time on each side, 29 % stayed in the lowlands, 14 % on land.
  Other labels cross as well (33 to 81 %).
- **Some really follow the sun:** 54 % of the 17,579 on land. Grass, plains and own-waste eaters: 1 to 6 %.

**It is two families** (traced back to the save, not part of the fixed rule). Of the creatures on land followed for at least half a day, 94 % of these two families follow the sun, against 2 % of all
others, with the same counting. Founder 217394 (diet 16 / 5 / 64 / 15) sits inside the plains-leaning clump and began as a plains eater; founder 378260 (66 / 12 / 16 / 6) sits inside
the grass-leaning clump and began as a grass eater. Each has added the other fresh food. The diet clumps did not show them: they share a clump with families that stay.
A third family, 682842, follows less strictly (77 %), carries other labels and is nearly gone by day 40.

**They last** (`dayside.py`, not part of the fixed rule): in all 17 saves from day 37 to 291, 0.0 to 1.3 % of the two families' land creatures are on the night side, against 5 to 10 % of all land creatures.
They are 1 to 9 % of the world each. That fits travelling all along, but only days 37 to 41 were followed creature by creature. In the N 124 world two families (636 and 872) are missing at night in the same way (0.2 to 1.8 %);
  at most 5 % of 636 are ever labelled everything.

**A guess, not tested:** a traveller leaves its own waste behind and crosses both grass and plains, so eating both fresh foods suits it. One that stays can eat its own waste.

## What this can't show
- Two worlds, both seed 2, each with one history. Whether travelling evolves again in other worlds is open.
- Half a day is a long life here, so the creatures followed are the long-lived ones. Over an eighth of a day the picture is the same: 78 and 85 % of the two families, 2 to 4 % of the other large land families except 682842 (39 %).
- 13 of the 18 saves of the N 200 world fall on whole days and show the same half of the world lit.

Commands: `extract_diets.py`, `clumps.py`, `verdict.py`, `sighting.py` (needs the ring study's replay), `followed.py`, `dayside.py`, `picture.py`. No graphics card.

Reviewed by Gemini (gemini-4-hydrogen) on 12/30/2026. Fixed after it, and everything run again: cells below a pass now go uphill as the rule says (before, some went to the
higher peak); the distance to "own waste" now also counts diets whose two largest shares would swap; the "in both" and "on land" groups no longer share creatures at exactly a tenth.
No verdict changed. The share close to a line rose (from 28 to 50 % to 62 to 84 % in the N 200 world).
