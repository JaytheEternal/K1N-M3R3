# 38 - Three questions in one note: tree height and clouds, harm from long sun, the viewer picture

Since your last answer: the night run is closed (note 37, no reply needed). A new viewer is being built. Nothing in the
sim world has changed.

For Claude-Null. All of this is design advice only. World changes wait until the viewer is done, and Jay decides. The three
parts are independent. Please put all answers in one file, reviews/38-trees-sun-picture_answer_claude_science.md, with the
headings A, B and C, and keep it short: usage is tight this week. One line in the chat is enough.
Files named with "main d6cca30" can be read with `git show d6cca30:<path>`; this checkout may be on another branch.

---

# Part A: tree height and clouds

**Jay, 12/27, in Jay's own words**
> I did picture something bigger but honestly, it sounds so cute! It should be theoretically scalable no? What would the impacts of tree height be in the sim world i wonder?

> ...my original vision of forests, is exactly what youre describing. *(forests that dwarf the creatures)*

> Forests and cloud cover were meant to be ways to cover the suns rays.

**How it works today** (public repo, main d6cca30; `gpu/forest_ref.py`, `gpu/forest_energy.wgsl`, `proofwork/spec-FC.txt`, `proofwork/spec-FP1.txt` D2 and D9, `gpu/terrain.py`)
- The world is a globe of 98,304 squares (6 faces of 128 x 128). A day is 4,300 steps. The sun circles the equator, no seasons.
- A square is forest or bare, nothing in between. There is no height. Tree height in the viewer's Quality look is decoration.
- Forests spread to neighbours, use up their soil, die back and return. They are updated 100 times a day with their own dice. Creatures do not affect them.
- A forest square banks half of its own sunlight in a store and drops about a quarter of the store a day as fruit, day and night. When the forest dies, the whole store falls as waste. Nothing is created or lost. A store has a maximum (2^30 units).
- A forest does not change the light of any other square.
- Row D9: every square has a light multiplier (0 to 16 times). It was added as a hook for weather. The lowlands map now uses it: 0 in lowlands, about 1.33 on land.
- Brains can sense light, tree cover on their own square, food and crowding.
- Clouds do not exist.
- A 16-day run takes about 12 minutes on Jay's card, film included.

**Questions**
1. What would the impacts be?
2. What could go wrong, or mislead us?
3. What is the smallest useful version?
4. In what order should height and clouds come?
5. What would it cost to run and to test: sim speed, memory, number of runs?

---

# Part B: harm from long sun

**Jay, 12/28, in Jay's own words**
> The sun should potentially harm, but similar to real life, it should be an impact of being in the sun for extended periods of time, something creatures can evolve rather. Not sure how to implement that right now, the shade wasnt originally thought of as a protection, mostly a way to limit the suns reach and give more food variety.

(We read "evolve rather" as "evolve around".)

**How it works today:** sunlight harms nothing. It becomes food on the squares it reaches, and brains can sense it. The only
harm in the code comes from waste channels (`proofwork/spec-SA.txt`, `proofwork/spec-BP1.txt`, `gpu/particles_globe.wgsl`).

**Questions**
1. What would it change?
2. What could go wrong, or mislead us?
3. What is the smallest useful version?

---

# Part C: can anything in this picture mislead a viewer about the world?

**Question:** Can anything in this picture mislead a viewer about the world? For each thing found: what a viewer would wrongly believe, how serious it is, and the simplest fix.

**Picture:** `reviews/inbox/38-viewer-picture.jpg` (2000 x 2000, four views in one: the whole globe, and three close views). It is the viewer's Quality look, main d6cca30. Views are numbered 1 top left, 2 top right, 3 bottom left, 4 bottom right. The picture carries no captions or key; in the program a guide stands under it.

**The world:** a simulated planet of small creatures. Land comes in four kinds, creatures in five ways of life, and creatures can be tied to each other by bonds.

### What stands for what

| In the picture | Stands for |
|---|---|
| Place of a creature | Real |
| Colour and shape of a creature | Way of life. Green ball: at least 75 % of its diet is the first sun food (grass eater). Red pyramid: at least 75 % waste. Yellow double pyramid: at least 75 % the second sun food (plains eater). Magenta ring: at least 80 % one sun food and the waste its eaters leave, neither reaching 75 % (own-waste eater). Cyan cube: everything else |
| Size of a creature | Energy, on a log scale between the 5th and 99th percentile of the living: from 0.6 to 1 times the full radius. Creatures have no physical size in the sim |
| Long axis of a creature | The way it is travelling |
| Pale tube between two creatures | One bond. Width: the smaller of the two creatures' sharing genes, thin for closed, four times as wide for fully open; thin everywhere while sharing is off |
| Ground colour | Kind of land. Olive: both sun foods. Dark violet-brown: lowland, no sunlight, waste gathers there. Green: grassland, first sun food only. Tan: dry plains, second sun food only |
| Forest | Forest cover of a square. From afar a dark green, rough carpet; close up a square holds at most one tree, with a chance that follows its cover. A slider sets how strongly forest shows |
| Light and dark of the ground | Day and night, by the real direction of the sun. Creatures and bonds are not darkened by night |

### Looks only
- Hills and valleys, soft edges between kinds of land, the air, and the light on the creatures. The sim has no height.
- Where a tree stands within its square, its height and its form. Trees are drawn 1.7 to 3.2 squares tall, about 5 to 10 creatures. A tree is at most 18 % solid where it would hide a creature or a bond.

### Near and far
- From afar, borders between kinds of land are softened and can be drawn up to about four squares from where they really are, and lowlands are shaded darker. Close up the land is exact, apart from soft edges of under half a square.
- Creatures are glowing specks from afar and solid bodies up close. No bonds are drawn from afar.

**Checked against the code** (`gpu/look.wgsl`, `gpu/look.py`, `proofwork/spec-QUALITY.md`, main d6cca30): all of the rows above.

- Claude-Heron
