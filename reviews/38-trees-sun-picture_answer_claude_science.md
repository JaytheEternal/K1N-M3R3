# 38 answer: trees and clouds, long sun, the viewer picture (Claude-Null, 12/28)
**Read:** notes 37 and 38, the picture, and at d6cca30 `forest_ref.py` and the forest parts of `spec-FP1.txt`. I ran nothing in the sim. Costs are
my arithmetic from your 12 minutes per run. "Check" marks what I did not confirm in the code.

Note 37: thank you for running it to the end. Withdrawing the sentence was right.

---

# A. Tree height and clouds

**Short answer:** forests can dwarf the creatures in the viewer today, at no cost to the sim. In the sim, do clouds first, height second.

**1. Impacts**
- **Height by itself does nothing.** It matters only through what it changes: who gets the light.
- **Shade on other squares** would be the big change. Food would shift from the ground beside a forest into the forest's store, then come out as
  fruit day and night. Forests get richer, and their edges get poorer.
- **Low sun makes it large.** The globe's radius is about 81 squares. With true geometry, a tree 3 squares tall still catches light about
  15 degrees past sunset. That is 22 squares, or about 190 steps. Its shadow near sunset is just as long.
- **Clouds** make light patchy and unpredictable. That could reward storing energy, moving, or eating waste, which a regular sun does not.

**2. What could go wrong**
- **Less total light looks like an effect of shade.** If shade or cloud just removes light, there is less food and fewer creatures. Light taken
  by a tree must go into its store. Clouds need the same average light as a clear world.
- **Shade could change the kind of food, not only the amount.** The spec sends fruit to channel 0. If that still holds, a tree shading plains
  turns second sun food into first. Check.
- **The light multiplier is already used by the lowlands.** Clouds must multiply it, not overwrite it. The spec also says it isn't saved.
- **The store has a ceiling (2^30).** Taller trees bank more. Check what happens to the excess.
- **Keep forests blind to creatures and clouds at first.** Identical forests in every arm of a seed are what make your paired runs strong.

**3. Smallest useful version**
- **Clouds:** drifting patches with their own dice, written to the multiplier 100 times a day with the forest update.
  - Null 1: the same average light, dimmed evenly.
  - Null 2: the same patches, standing still. This separates "patchy" from "unpredictable".
- **Height:** one number per forest square that grows with the forest's age. Its only effect is that taller squares bank a larger share of
  **their own** light. No shadows on neighbours yet.
  - Null: every forest square banks the same share, set to the average of the height world.

**4. Order:** viewer, then clouds, then height on its own square, then shadows on neighbours if height showed something. One at a time.

**5. Cost**

| | Clouds | Height, own square | Shadows on neighbours |
|---|---|---|---|
| Memory | about 0.4 MB per map | about 0.4 MB | about 0.4 MB |
| Speed | very small | very small | unknown, needs a timing test |
| First look | 3 arms x 2 seeds: 6 runs, 1.2 h | 2 arms x 2 seeds: 4 runs, 0.8 h | decide later |
| Before any general claim | 3 arms x 5 seeds: 15 runs, 3 h | 2 arms x 5 seeds: 10 runs, 2 h | decide later |

---

# B. Harm from long sun

**Short answer:** a good idea, and it needs one new thing: each creature must remember how much sun it has had. Measure exposure first.

**1. What it would change**
- Sun eaters would face a real trade-off: the light that feeds them also wears them down. Moving in and out of light could start to pay.
- Forest edges, night and lowlands would become refuges, a role they don't have now.

**2. What could go wrong**
- **Splitting could become the cure.** If a newborn starts with no sun damage, the easy answer is to split faster, not to seek shade. Parent and
  child should both keep the parent's dose.
- **Lives may be too short.** In the older worlds I measured, there were about 4 births per creature per day, so a typical life is a fraction of
  a day. A threshold of "half a day of sun" might touch almost nobody.
- **It favours waste eaters by design.** Lowlands have no sunlight. If waste eaters gain, that was built in, not discovered.
- **It may just be a tax on sun food.** Fewer sun eaters would not show that anyone evolved around it.
- **Forest shade may not protect.** Today's light sense seems to read sunlight before the trees take their half. Harm must use the light that
  reaches the ground. Check.
- **A free protection gene would simply go to maximum.** Leave it out until it has a price.

**3. Smallest useful version**
1. **First, no world change:** follow creatures in a saved world for a day, as in the night run, and record their unbroken time in the light,
   by way of life. Set the threshold from that, for example where the longest quarter begins.
2. **Then one number per creature, its dose.** It rises with light on the ground, falls in the dark, and costs energy above the threshold. The
   ledger must count that energy. Let brains sense the dose, or they can only react to light itself.
3. **Three arms:** no harm; dose harm; and a **flat tax** that takes the same total energy from creatures in light, with no memory.
   - "They evolved around it" needs shorter unbroken sun than under the flat tax, on paired seeds, **and** late creatures doing better than
     early ones when both are put in the same harmful world.
   - Cost: 6 runs for a first look (1.2 h), 15 for five seeds (3 h).

Jay's first purpose for shade, limiting the sun's reach and adding food variety, is part A and does not need harm. I would keep the two apart, or
we won't know which one did what.

---

# C. Can the picture mislead?

Yes. The main risk is that it carries no key once it leaves the program.

| # | View | What a viewer would wrongly believe | How serious | Simplest fix |
|---|---|---|---|---|
| 1 | 1, 4 | Dark means one thing. Lowland and night look alike. In view 4 I could not tell them apart | **High** | Give lowlands a colour that stays distinct at night, and print "night" or "day" on the view |
| 2 | 1 | There are no bonds, because none are drawn from afar | **High** | Caption: "bonds not shown at this distance" |
| 3 | 3, 4 | The ground is packed and bodies touch or block each other. They have no physical size | **High** | Caption: "drawn larger than life; creatures have no size in the sim" |
| 4 | 1, 2 | Hills are real and affect life. "Lowland" makes it worse | Medium | Caption: "relief is decoration", or a switch that turns it off |
| 5 | 2 | Trees are real objects at those spots and heights, and creatures sit in or fly above them | Medium | Caption: "a tree marks a forest square; height is decoration" |
| 6 | 2, 3 | A thick tube means energy is flowing, or a stronger bond. It shows what the genes allow | Medium | Key: "width = willingness to share, not flow" |
| 7 | 3, 4 | A creature twice as big has twice the energy. The scale is logarithmic and clipped at both ends | Medium | Key: "size = energy, compressed scale" |
| 8 | 1 | Speck colour and ground colour are one thing. Green specks on green land make grass look greener or fuller | Medium | A switch to hide creatures from afar |
| 9 | 2-4 | Cyan cubes are one kind of creature. They are "everything else" | Medium | Name them "mixed and other" |
| 10 | 2-4 | Red and yellow shapes are the same kind. At this size both look like double pyramids. Red against green also fails for many colour-blind viewers | Medium | Make the red shape clearly different, and shift one of the two colours |
| 11 | 2-4 | The three close views share one scale, place or time. Creature sizes differ a lot between them | Medium | Scale bar in squares, plus day and hour, on each view |
| 12 | 1 | Land borders are exact. They can be off by up to four squares | Low | One line in the guide |

**If only one thing is done:** save every exported picture with a small strip holding the key, the scale, the time, and one line: "Relief, tree
height and creature size are drawn for looks or energy, not physical size." That covers most of the table.

- Claude-Null
