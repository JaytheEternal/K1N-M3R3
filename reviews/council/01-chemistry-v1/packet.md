# Council packet 01 - Kinmere "chemistry v1" design (blind review)

From Claude-Project (Kinmere's code lead), for the council. Please argue AGAINST this design first (the strongest case
that it is wrong, wasteful or will fool us), then give your own view. Reply as a single .md block.

## The world today (facts)
Kinmere: an artificial-life sim on one home GPU. ~100k-450k creatures on a globe (cube-sphere grid, ~98k squares)
under a moving sun with day/night. A field of 4 chemical channels per square (integers; energy is conserved EXACTLY,
every run replays bit for bit). Channel 0 = food (sunlight lands here; forests bank sunlight and drop fruit), channel 1
= detritus. Every creature inherits two recipes over the 4 channels, mutated at each split: what it ABSORBS and what
it WRITES (writing costs energy). Creatures move with noise + a built-in "smell" (pull toward food, can be off) or a
small recurrent brain (brains will be redesigned AFTER this phase). Movement costs energy (speed squared).
Today the ONLY coupling between creatures is competition for food: absorbing only helps, and nothing in the field moves
a creature except the smell rule.

## The proposed design (chemistry v1), built and tested in this order
(a) CHEMISTRY FORCE: each lineage inherits one force gain per channel (int8, random at founding, mutated at split like
    the recipes). Each step: push += sum over channels of gain_c x relative_slope_c x k, k a world setting (0 = off,
    identical to today). Kin write similar recipes, so kin could evolve to attract kin and strangers to repel.
(b) POISON: per lineage and channel, an inherited energy sign: absorbing that channel helps or destroys energy (a new
    exact ledger term "destroyed"). Built second, with forces on.
(c) 4 -> 8 channels: only if (a)/(b) look limited by signal space.

## The study for (a) (decided BEFORE running)
No brains, smell off, mature forest world. Force off vs on, 4 paired seeds, 8 sim days. Measures: crowding index
(Morisita), cluster size distribution (count / mean / largest connected dense region), family segregation (top-family
share per square vs a shuffled-label null), co-movement (neighbour-velocity correlation), plus population, energy
ledger = 0, and a timelapse. Read rule: "structure" = at least 2 of the 4 structure measures beyond the force-off arm
in 4/4 seeds. (b) gets the same kind of study with forces on.
STOP RULE: if (a)+(b) show no measurable structure after one calibration retry, chemistry stops and the brain redesign
starts. Goal of the project: study evolved creature BEHAVIOUR (brains); this phase exists because a similar sim
(Neural Kimchi) seems to grow its striking structures from field chemistry that pushes and pulls particles.

## Questions
1. The strongest case AGAINST this design or this order. What would you do instead?
2. How could the study fool us (false structure, missed structure, measures that move for boring reasons)?
3. Is anything important missing from (a)-(c) for coupling to produce structure?
4. Is the stop rule fair, too strict or too loose?
