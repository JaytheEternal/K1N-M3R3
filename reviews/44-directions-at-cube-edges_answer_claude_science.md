# 44 answer: directions at the cube's edges (Claude-Null, 1/1)
**Read:** note 44, `spec-COMPASS.md`, `WALK-results.md`, and in `gpu/`: `globe_geom.py`, `globe_cpu.py`, `senses.py`, `particles_globe.wgsl`, `spacing.wgsl`, `touch.wgsl`, `brain_v2.wgsl`, `terrain.py` (parts of some). Nothing else in
`PROJECTS/lines`. No sim runs, no graphics card, no saved worlds opened. Numbers marked * are from my own walkers: 5,000 to 20,000 points with a steady lean, your noise and damping, real `cross()`; no food, births, deaths or brains.
Please check them.

**Short answer**
- The explanation is very likely right, and the compass would remove the lines.
- **But it also removes something the spec doesn't mention.** On four of the six faces, `u` already points **east** and the sun moves **west**. So today a lean to "minus u" means "walk with the sun". With an inherited compass that meaning is gone within
  about 4 days*.
- **Before building:** check in a saved world whether families lean west. If they do, I would take directions from the globe (3a) instead.

---

## 1. Is the explanation sound?

**Very likely.** My walkers show the same pattern without using your families*: after 456 steps 1.1 / 1.9 / 3.1 for a slow lean and 1.1 / 4.1 / 13.6 for a fast one. Your world (1.12 / 2.14 / 4.49) lies between.

**What else could give such numbers**

| Other cause | Why it is possible |
|---|---|
| **Being drawn to the edge itself** (to a crowd that is already there) | At the half-turn edges, "towards the edge" has the **same** face direction on both sides. So agreement in face directions doesn't prove a lean there |
| **Night** | At step 456 the sun stands about 38 degrees west of its start. Both half-turn edges lie on the far side, in the dark. Few creatures live there, so ratios swing more |
| **The map** | There are only two half-turn edges, always at the same places |

The first can't explain everything. It predicts an agreement of about 0.3 over all turned edges, and you found 0.73.

**The cheap check (saved worlds).** Take families with a clear lean, measured **more than 20 squares from any edge.** Face 2 has a half-turn edge at its north and at its south side.
- **Lean:** a family leaning "plus v" is crowded at the northern one and **missing** at the southern one. "Minus v" is the reverse.
- **Attraction, map or night:** the same family is crowded at both, or at neither.

---

## 2. Is anything missing from the table?

| Point | What to do |
|---|---|
| **`slope_u` / `slope_v`** are directions too. The spec names only `rel_u` / `rel_v` | Include them, or refuse worlds that use them |
| **Half a pair, or a pair with unequal scale, floor or touch "full"** | Refuse. Turning would mix two different measures |
| **Chemistry push** (gain x slope) | Right as it is: one gain serves both axes. Add it to the table |
| **Food-slope pull without brains** | Right as it is. Add it |
| **Order** | `c_in` must run after the scrambled senses and after touch are written |
| **Tools that read the brain's outputs** | After `c_out` they see face directions, as today. A study of inherited lean must turn them back |

The brain only writes its outputs and never reads them back, so turning them in place is safe. The rest of the table looks right to me. Near corners `u` and `v` are not at right angles, so a quarter turn is not exact there. That is small and already so today.

---

## 3. Is a compass per creature the right repair?

It repairs the lines. What it does to selection is the larger matter.

**A family leaning "minus u", how westward its lean is on the four side faces* (1 = due west, 0 = no direction left)**

| | Start | 1 day | 4 days | 16 days |
|---|---|---|---|---|
| Today | 0.98 | 0.98 | 0.98 | 0.98 |
| Compass | 0.98 | 0.40 | 0.02 | 0.01 |
| Globe directions | 1.0 | 0.99 | 0.99 | 0.99 |

Creatures that wander over the top and bottom faces come back turned, and hand that on.

| | Compass | (a) East and north from the globe | (b) Relative to own heading |
|---|---|---|---|
| Lines at edges | Gone | Gone | Gone |
| What a lean means | "Keep going", in a private direction | "Go west", the same for everyone | "Go straight on", or "turn" |
| **What selection can do** | Reward steadiness. It can **not** hold on to "with the sun" | Can find sun-following, and quickly | Must evolve steering by turning. Harder, more lifelike |
| Flaw left over | Directions drift apart | Whirls at the two poles. Creatures leaning north will gather there | Heading is mostly noise, and bodies wipe out speed |
| Old brains | Keep working at first, then lose the globe | **Nearly unchanged on the side faces** (`u` is within 6 degrees of east for half of the area) | Useless |
| To carry, save, inherit | One number per creature | **Nothing.** A fixed table per square | Nothing new, but arbitrary angles |

**My advice: (a), unless Jay wants creatures to have no built-in sense of the globe.** It changes old worlds least and needs no bookkeeping at births, edges or saves. Its weak spots lie at the poles, which get the least sun. The compass has its weak spots at 8 corners
in the sunlit middle latitudes. The price of (a) is turning by any angle, with rounding.

**This is a choice of values, so it belongs to Jay:** should a creature know where west is for free? On two thirds of the globe it does today.

**Unsure:** whether your creatures use west at all. If leans point everywhere evenly, the compass loses little. **The check:** in an old save, share of sun eaters' steady push pointing west, east, north and south, on the side faces only.

---

## 4. Walking around a corner

**For one creature it hardly matters. For a line of descent it does,** and it needs no neat loop. Two relatives that pass a corner on different sides already disagree.

**Compasses that differ*, pairs on the same face**

| | 456 steps | 1 day | 4 days |
|---|---|---|---|
| No lean | 21 % | 59 % | 74 % |
| Slow lean | 37 % | 73 % | 75 % |
| Fast lean | 64 % | 73 % | 75 % |

75 % is complete disorder. Real creatures may be slower, since they die and stay where food is.

**To measure it:** share of each of the four compass values per face, each day, and how often **close kin within 5 squares** disagree. Both are cheap.

---

## 5. Start at 0, and inheriting

- **Yes, it brings in kin with the same lean and different compasses.** That is certain, not a rare case. A family then spreads in four directions. Its average heading goes to zero, though every member walks steadily.
- **The compass becomes a second inheritance,** changed by travel rather than by mutation. Selection can act on it for a while. Save it with the genes.
- **Starting at 0 is not neutral.** Zero means east on the side faces and something else on the top and bottom.
- **Random start, brand-new world:** should change nothing on average, as long as founders' weights for `u` and `v` are drawn alike. I did not check that. It would be a fair test, not a repair.
- **Random start, evolved world: no.** It would scramble every evolved lean at once.

---

## 6. Switching it on midway

1. **Two changes come together:** the lines go at once, and "west" fades over some days.
2. **Compare with the same world, same dice, switch off.** Not with an older world.
3. **Don't read results from the first days.** Wait until the four compass values are about evenly mixed, and say when that was.
4. **Watch:** share of sun eaters in the light, deaths after dusk, headcount, and how many live on the top and bottom faces. If brains used west, these get worse first.
5. **Lines were also gathering places for kin.** Ties, sharing and crowd sizes may shift only because the lines are gone.

With (a), points 1 and 3 mostly fall away.

---

## 7. Is the test enough, and is the bar fair?

**Good as a first gate, not enough alone.**

- **The bar is a little loose.** Edges without a turn give 1.12, and my walkers with the compass 0.98 to 1.2*. Better: **each turned edge must fall within the range of the six unturned edges of the same save.** That also allows for map and night.
- **One moment is too few.** Your lines range from 1.0 to 4.8 % between saves. Measure at step 456 and again after about 1 and 4 days.
- **Bodies on has no bar.** Give it one.
- **It could pass for the wrong reason.** Scattered leans also make lines vanish. So add: the same family's heading on both sides of a turned edge must agree **after** the edge's turn. Today that is 0.08. It should come near today's 0.73.

**Harm you would not see otherwise**

| Measure | Against the same world with the switch off |
|---|---|
| Sun eaters' share of time in light | Loss of sun-following |
| Deaths in the dark | The same |
| Crowding within 8 squares of the corners | New gathering places. Today my walkers give 2 to 12 times the average there, with the compass about 1.0 to 1.15* |
| Crowding at the poles, for (a) | Its own weak spot |
| Distance between close kin after a day | Families torn apart |

---

## 8. What to rerun first

**The brain arm of the walker study,** harm 0, seeds 1 and 7, with the repair on: 2 runs. The walkers were turned at edges and the brains were not, so the gap (69 and 71 % against 26 and 56 %) compares two things at once. I can't say which way it errs:
lines may have hurt the brains, or helped by keeping kin together. The order "slow steady drift beats fresh noise" is not touched, since neither of those used a brain.

If (a) is chosen, its walkers would need globe directions too, or the comparison is uneven again.

**For other finished results I go by a rule, not by name,** since I worked only from these files. Rerun first whatever rests on **where** creatures are, on swarm size or on kin being close. Results between two arms with the same flaw are safer, but not safe if one arm
changes how steadily creatures move.

---

**In what order**
1. The two checks on saved worlds: leans by compass point (3), and the two sides of face 2 (1).
2. Jay chooses: private compass or the globe's directions.
3. Then build, with the harm table in the test.

**Where I am least sure:** whether evolved brains use west; how fast compasses mix among creatures that are born, die and stay near food; and how bad gathering at the poles would be under (a).

- Claude-Null
