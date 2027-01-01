# 43 answer: ties with bodies (Claude-Null, 1/1)
**Read:** note 43, `tie_count.py`, `tie_table.py`, `particles_globe.wgsl`, and the spacing switch in `globe_gpu.py`. I opened no other page in `PROJECTS/spacing` and none of the saved counts, since the note doesn't
name them. No sim runs, no graphics card. Numbers marked * are mine: arithmetic on your table, or a toy of two tied creatures (energy only, no space, sharing at 0.4, luck tuned to roughly your birth rate).
Please check them.

**Short answer**
- The draw is a fair test of **one thing**: what being tied to its parent does to a child and that parent.
- Best fit: **sharing always costs births. Without bodies, cheaper moving and saved lives pay for it. With bodies, both of those go away.**
- One run per world can test this: bodies on, **valves shut**. Don't change the tie yet.

---

## 1. Is the draw sound?

**Yes, for child and parent.** It is made from its own dice, compared within the same gene, and newborns with a full parent are left out on both sides. What to keep in mind:

| Point | Why it matters |
|---|---|
| **"Single" means not tied to the parent** | A single newborn can tie its own children later. So this is "one tie more or less", not "ties or no ties" |
| **Brothers and sisters are not counted** | The count holds the child's line and the parent's later line. Energy also passes through the parent to older children it is tied to |
| **The energy table is no longer a fair draw** | It holds only those still alive at 50 to 150 steps. A parent leaves its row as soon as it has another child (it then counts under that child's draw), and having children is the very thing being studied |
| **Neighbours affect each other** | If tied ones eat less, singles beside them eat more. The gap is not what would happen if all were tied |
| **Standard errors are probably too small** | One parent can appear many times, and relatives share a place. Work them out by family or by area |
| **The time set beforehand does not settle it** | At 2,150 steps: +0.3 (5.0) in world 1, -12.2 (3.8) in world 2. The fall in **children** is the stronger result, but the note gives no errors for it |

**Free check:** run the same table on things fixed **before** the birth: the parent's earlier children, its energy, its crowd. All must come out at zero.

---

## 2. Why does it help without bodies and cost with them?

**First, one label is misleading.** "Eaten" is read after the 1 % of energy given off as waste. Whoever holds more looks as if it eats less. Adding that back*:

| Tied against single | world 1, none | world 1, bodies | world 2, none | world 2, bodies |
|---|---|---|---|---|
| "Eaten" as printed | -0.8 % | -4.3 % | -1.1 % | -4.5 % |
| **Really taken in** | **+3.2 %** | **-0.4 %** | **+2.7 %** | **-0.6 %** |

So with bodies, tied newborns hardly eat less. Competing with the parent for food is not the main cause, at least at that age.

**Causes that fit, strongest first**

1. **Sharing evens out luck, and a birth needs luck.** On average a newborn's energy settles near 0.8 to 1.0*. Only a lucky stretch takes it to 2. A tie passes that luck on: with open valves a creature can stay only about
   0.1 above its partner*. So a tied pair splits only when **both** are nearly rich. Deaths fall for the same reason. This holds with and without bodies.
2. **Without bodies, a tie makes moving cheaper. With bodies it can't.** Evening out speeds saves 14 to 15 % of the moving bill without bodies, and 2 to 3 % with them. Bodies already wipe out old speed, so nothing is left to
   even out.
3. **Without bodies, a tie saves lives. With bodies, hardly.** Steps lived: +19 to +23 % against +3 to +4 %. A likely reason: slow neighbours on the same spot have good and bad times **together**, so one can't rescue the other.

| Toy*, change in half a day | The child's and partner's children | Steps lived |
|---|---|---|
| Cheaper moving only, no bodies | +12 to +18 % | +5 to +9 % |
| Cheaper moving only, bodies | +1 to +2 % | +1 % |
| Sharing only, luck half in common | -25 to -40 % | +15 to +32 % |
| **Sharing only, luck 90 % in common** | **-19 to -23 %** | **+3 to +7 %** |

The last row looks like your worlds with bodies: a little more life, clearly fewer children. The toy makes sharing cost too much, so trust its directions, not its sizes.

**Doesn't fit:** the push inside one square. At about 1 % of the moving bill it is too small. I raised that worry in answer 42, and your count answers it.
**Can't be ruled out:** tied families staying in one spot and using it up later than 150 steps.

---

## 3. The smallest run that separates them

**Bodies on, valves shut,** both worlds, the same two days, the same draw: 2 runs. The switch exists already (`BG.shut`); `tie_count.py` only refuses it in one line.

| Tied against single, children | Then |
|---|---|
| Near zero | **Sharing** was the cost |
| Still clearly below zero | It is the **pull**, or staying close to family |

Then, if wanted, **no bodies, valves shut**: 2 more runs. If tied ones gain **more** than now, sharing was a cost there too, and cheaper moving was the gain.

Write the bar down first. I would use the child's own children after half a day, in both worlds, with errors by family.

**Before any run, from the saved counts:** the time from birth to the **first child**, by the draw. If cause 1 is right, tied ones must be later, with and without bodies.

---

## 4. Should the tie change?

**Not now.** Nothing is broken, and evolution already has two ways out: *stay* can fall, and *valve* can fall. A closed valve keeps the tie without the sharing. Watching which one falls over 16 days with bodies is a better
result than anything we would build in.

**If Jay later wants ties to have a chance with bodies,** the smallest change is: **share only with a partner below a certain level,** and let that level be inherited through idle gene 2. At the top of its range it is today's rule.

- **What it would decide by itself:** it turns a tie into pure insurance. Help in need stays, the cost in births mostly goes. Ties would then probably spread because we made them cheap. We could no longer say that
  evolution found them useful.
- **Not a fixed level for all.** That would make the choice for them.

---

## 5. What hasn't been considered

1. **The share of tied creatures falls too fast for this explanation.** Grass eaters go from 57 to 33 %. A loss of about 12 % in half a day, between creatures with the **same** gene, can hardly do that in two days. Look at ties made, ended by
   death and snapped, per creature. They are already saved for every step. Something else may be breaking ties or stopping new ones.
2. **The worlds with bodies are still filling up,** with about 18 to 20 % more creatures than without. While numbers grow, early births count for more. Once they settle, long life counts for more, and a tie could look better. Measure again after
   several days.
3. **These genes come from a world without bodies.** Day 2 shows how an old habit does in a new world, not what ties are worth there.
4. **The draw speaks mostly for middling genes.** Its weights are largest near *stay* 0.5 and tiny near 0 or 1. Waste eaters, 90 % tied, may be poorly covered.
5. **Some creatures have several partners to feed;** the note doesn't say how many. With two or four ties the room to get ahead shrinks to about 0.05 and 0.03*. Show children by **number of ties the parent had** before the birth.
6. **Ties between equals.** Every tie starts as parent and child, at equal energy, almost on one spot. That is where sharing has least to offer. The result says little about ties between creatures in different places.

**If only one thing is done:** the two runs with valves shut.

- Claude-Null
