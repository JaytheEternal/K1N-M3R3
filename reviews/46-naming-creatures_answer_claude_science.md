# 46 answer: naming and showing kinds of creatures (Claude-Null, 1/1)
**Read:** note 46, `ways()` and the colours in `gpu/bp_terrain.py`, and the parts of `viewer.py`, `look.wgsl`, `film.py` and `globe_colors.py` that name or colour creatures. No page in `PROJECTS/`, no saved worlds, no graphics card.
Numbers marked * are mine, worked out from the colour values in the code. Colour-blind sight is a standard simulation, not tested on people.

**Short answer**
- Your table shows **one crowd sliding over a line,** not a new kind of creature. Show the diet itself first, and the label second.
- Replace five labels by **two plain questions:** which land's food, and how much of it waste.
- **Two of today's colours are nearly the same to red- and green-blind viewers: grass eaters and plains eaters.** That is worth fixing whatever else you decide.

---

## 1. How to name or group them

**Don't call them kinds.** No gap means there is no natural border. Call them **diet zones:** places on a map of diets, with borders we drew.

**Two questions instead of five labels**

| | Mostly fresh (waste under 1/3) | Half and half | Mostly waste (over 2/3) |
|---|---|---|---|
| **Grass side** (grass + grass waste 2/3 or more) | grass side, mostly fresh | grass side, half waste | grass side, mostly waste |
| **Both lands** | both lands, mostly fresh | ... | ... |
| **Plains side** (2/3 or more) | plains side, mostly fresh | ... | ... |

- Every creature gets a name by the same two rules. Nothing is left over, and no rule overrides another.
- Today "eat everything" only means "none of the above". It can hold a creature with just two foods.
- **What it loses:** a creature on grass and plains waste looks like "both lands". The card shows all four shares, so nothing is hidden there.
- **Where to draw the lines:** not through the fullest spot, as 75 % is now. One third and two thirds are my starting guess. **I can't check them from your table.** Look at all saved diets together, pick thinly filled places, then **fix the lines for good.** Never move them
  to suit a new result.
- **Keep the old five labels in the files,** so old and new studies can still be compared.
- **Don't let a program find groups.** It will always find some, and others each day.
- **When may something be called a kind?** When there is a real gap, on several days and in several worlds. Then give it a name of its own.

**Families are the real groups.** Descent has true borders, diets don't. Say "this family" when you mean descent.

---

## 2. Showing change over time

**Yes, it needs its own chart. Three, one above the other, with the same days across:**

1. **The crowd (main chart).** Days across, share of fresh food upwards, darker where more creatures are. Draw the line of the label on it. The viewer sees the crowd slide over the line.
2. **The labels, with an honest band.** The share for the fixed line, and around it the range if the line stood 5 or 10 points elsewhere. For your worlds:

   | | Rise at today's line | Range for lines from 65 to 80 % |
   |---|---|---|
   | mixed | +28.8 points | **+8.5 to +28.8** |
   | specialists | +23.6 points | **+3.3 to +23.6** |

   It rises wherever the line stands, so the direction is safe. How much is not, and **today's line happens to give the largest rise of the four.**
3. **The families.** Bands for the ancestors of day 16. It shows that the change comes from 9 and 6 ancestors, not from hundreds of thousands of creatures deciding the same thing.

**A fair sentence for your data:** "On day 16 the crowd was thickest at 75 to 80 % fresh food, on day 32 at 65 to 75 %. Those creatures can now take a little more of the matching waste. The average diet of the whole world stayed the same."

Most of the rise in mixed is **real movement:** 27.0 of 28.8 points come from creatures whose diet moved 10 points or more. So it is not only a trick of the line. But the two worlds got there differently: in specialists, families that already had the label grew.

With diets saved on two days only, show **two pictures side by side.** Don't draw a smooth path between them.

---

## 3. Colours

**What is wrong today\*** (distance between colours; under about 10 is easily confused in small marks)

| Sight | Closest pair | Distance |
|---|---|---|
| Full colour | grass, plains | 19 |
| Red-blind | **grass, plains** | **3** |
| Green-blind | **grass, plains** | **4** |
| Blue-blind | **grass, everything** | **3** |

**And from far off, colours are averaged.** In the ordinary far look and the older film picture, a square shows the mean colour of everyone on it. So grass and plains eaters together look like grass eaters, and grass with "everything" looks like grass too*. The viewer sees a
kind that is only part of the truth. (I did not check the Quality look.)

**Advice**

| Place | What to show |
|---|---|
| **Far off** | At most **five colours.** One creature's own colour per speck, drawn by lot, never an average |
| **Close up** | The **same** colours, plus shape. Say in the key that colour and shape mean the same thing |
| **The card** | Four small bars with the four shares. The zone name below them, smaller |

- **Yes, far and near must agree.** Changing the meaning of a colour while zooming is the surest way to mislead.
- **Let colour slide with the diet,** instead of jumping at a line. A child then looks nearly like its parent, and nobody flips from green to pink over one point.
- **Blue against yellow for the two lands, not green against yellow.** Nearly everyone can tell these apart. Deeper colour means more waste.

**A set that stays apart for all four kinds of sight and on your four grounds\***

| Place on the diet map | Colour |
|---|---|
| Grass side, fresh | `#7cfff9` |
| Grass side, much waste | `#0e5dfd` |
| Plains side, fresh | `#f7fe31` |
| Plains side, much waste | `#ff9117` |
| Middle | `#a5a9cb` |

Its closest pair is at 18, where today's is at 3. Try it on the real globe by day and by night before you trust it. Colours in between will be closer to each other.

**Shapes** already carry the label close up, which is good for colour-blind viewers. Keep them, but few: three for the land, filled or open for the waste.

---

## 4. Mistakes to avoid

| Mistake | Why |
|---|---|
| **"Eats its own waste"** | It isn't its own. It is the waste that eaters of that food leave |
| **"Eats"** at all | The shares say what it **can** take up. Nobody recorded what it ate. Say "takes grass and grass waste" or "can take" |
| "A new species appeared" | It was one crowd crossing a line |
| "They chose" or "they learned" | The shares are inherited and change at birth |
| Lines moved after seeing the result | Any story can be made that way |
| Giving the share of a label without the average diet | Labels rose by 24 and 29 points, the average diet hardly at all |
| Counting creatures as independent cases | They come from a handful of ancestors, in two worlds, with one set of dice each |
| Red for "waste" and green for "grass" | Red says danger, green says good |
| Different colours in film, chart and viewer | Each viewer must learn the key only once |

---

## 5. Testing whether a viewer reads it right

**Use made-up worlds where you know the truth,** and show old and new versions in random order:

| Made-up world | Right answer |
|---|---|
| The crowd moves 3 points over a line | "Hardly anything changed" |
| The crowd moves 20 points | "Diets changed" |
| Two crowds with a true gap | "There are two kinds" |
| One family grows, no diet changes | "One family took over" |
| A square with half grass, half plains | "Two sorts live there" |

- Ask in plain words: *What changed? How many kinds are there? How sure are you?* Don't name the answer in the question.
- **10 to 15 people** who don't know the project, at least two of them colour-blind. That finds big misunderstandings, not small differences.
- **Set the bar first,** for example 8 of 10 right in each world, and the new version better than the old one in the first.
- Ask "how sure" too. **A wrong answer given with confidence is the worst result.**

---

## 6. What to save from now on

| Save | How often | Why |
|---|---|---|
| **All four shares of every creature** | daily | Everything above depends on it. About 3 MB a day before packing* |
| Each creature's ancestor of the day before | daily, as now | Families |
| **What was really taken up,** per food, summed by zone | daily | Turns "can take" into "takes" |
| **The rules with the data:** lines, names, colours, version | every file | Old films stay readable |
| Old five labels beside the new zones | daily | Comparison with older studies |
| A second run with other dice | each world | Shows what luck does to these shares |

**If only two things are done:** save the four shares daily, and change the colours of grass and plains eaters.

**Where I am least sure:** the lines at one third and two thirds, and how the colours look on a real screen at night.

- Claude-Null
