# Lines of creatures along the cube's edges (1/1/2027)

**Jay's sighting:** dense, oddly straight lines in the dark lowlands. **Answer:** the strong ones are real crowds, and they sit on
edges of the cube the globe is built from. They come from how brains steer, not from waste, bodies or the drawing.

## Measured
Creatures a square in the 2 squares at an edge, over the strip further in (1 = no crowding). Step 456, N 128 seed 2, clouds on, bodies off:

| How far the face's directions turn at the edge | Real world (10 to 13 squares in) | Toy, push kept in face directions | Toy, push turned at the edge |
|---|---|---|---|
| not at all (6 edges) | 1.12 | 1.10 | 1.08 |
| a quarter turn (4 edges) | 2.14 | 2.42 | 1.11 |
| a half turn (2 edges) | 4.49 | 6.64 | 1.10 |

- The strongest single edge is south face to back face (half turn): 7.9 times.
- Families keep the same heading in the face's own directions on both sides of a turned edge (agreement 0.73); in true direction 0.08.
- Families whose heading points into a half-turn edge from both sides are crowded 9.9 times, those heading away 1.9 times.
- Food and waste in the dark lowland are lower at the edges, not higher.
- Extra creatures within 6 squares of the turned edges, share of all alive: 3.9 % (step 456), 2.8 % (6373), 4.8 % (N 124, 23349, bodies on),
  1.0 % (N 124, 58861, bodies on), 1.3 % and 1.1 % (N 124, 24600 and 60259, bodies off). The unturned edges give -0.1 to 1.2 %, so read these as about +-1 %.

## Cause
A brain's push is in the face's own directions (gpu/particles_globe.wgsl, MOVE). `cross()` turns place and speed at an edge. The brain's steady
lean is not turned, so after a half turn the same lean points back at the edge.

## Limits
- The toy has no food, births or deaths; it shows the steering is enough, not that nothing else adds.
- Upright streaks in Jay's pictures are not on an edge and are not explained.
- Step 1367 was not saved: its band was only laid over the screenshot, where it lies close to the edge near a cube corner.
- Brains have steered this way since 12/10/2026. The first-generation brain worlds checked show no clear crowding at quarter-turn edges
  (0.92 to 1.11); their saves are at midnight for the half-turn edges, which are empty then. Second-generation brains (12/18 on) show it.
- Effect on finished studies: see below.

Scripts: lines.py (map), seams.py (matched ground), heading.py (families), walkers.py (toy), ages.py, excess.py. Read only, processor only.

# Could this have changed finished studies? (1/1/2027)

Everybody within 12 squares of a turned edge (about a tenth of the living) left out of the saved end states. `leave_out.py`, `claims.py`.

**Bodies on against bodies off** (same hour, two days apart; the run with today's rules saved no end state, so its start stands in: its tied share
stayed at 61 to 62 and 58 to 59 % over both days, `day-check.md`):

| | mixed, before | mixed, bodies | change | specialists, before | specialists, bodies | change |
|---|---|---|---|---|---|---|
| tied, all | 60.6 % | 37.5 % | -23.1 | 56.1 % | 35.3 % | -20.8 |
| tied, edges out | 59.9 % | 36.5 % | -23.4 | 55.3 % | 34.3 % | -21.0 |
| *stay*, all | .433 | .256 | -.177 | .389 | .237 | -.152 |
| *stay*, edges out | .429 | .248 | -.181 | .383 | .229 | -.154 |

Creatures near the edges are tied more often (within 6 squares 67 and 61 % before, 47 and 42 % with bodies), but they are about 5 to 6 % of all in
both rules, so the fall is the same without them.

**Released claims, edges out, last state of each run:**
- Lowlands (TR1, 8 worlds with lowlands that gather waste): waste eaters 7.7 to 11.8 % become 6.8 to 10.7 %, still above the 5 % bar. Lowland share
  against land share 3.6 to 6.5 becomes 3.5 to 6.6 (bar 1.5). The rules over several days were not redone.
- Bonds bunch creatures up (herding.md): waste eaters 1.33 to 1.71 becomes 1.32 to 1.71; everything eaters 1.66 to 2.25 becomes 1.67 to 2.30.
- Stage 1, *stay* by way of life: moves by 0.01 or less in all four worlds.

**What the saves can't answer**
- Leaving creatures out does not undo what the edges did earlier: families that grew up there may live elsewhere now.
- The child counts of `ties-why.md` (-11.0, -12.7 %) and the gene readings of stage 1 hold no places. They can't be split by edge.
- All these saves are at midnight for the two half-turn edges, where only about 1 % of creatures are then.
- **One comparison is not equal at the edges:** in `WALK-results.md` (in 0.3.5) the blind walkers' heading is turned at an edge and a brain's lean is not.
  "Drift explains part of what the brain push does, not all" may hold some of that difference. Those runs would have to be repeated.
- Brain size (BV2-S), harm and the other older studies were not rechecked by place. Their arms share the same edges.

## The automatic check (1/1/2027)
`gpu/edge_check.py` measures this by itself after every study run, in the after-run check, and by hand on any save. It compares the 2 squares at an edge with the strip 6 to 9 squares in, only where ground and light match and not within 10 squares of a corner, and with lines drawn through the inside of the faces. `gpu/test_edge_check.py` plants the flaw in a toy world: the check must flag it, and must not flag the same walkers once their push turns at the edge.

**How LIMIT was set.** After looking at these saves, so they are not a fair test of it. A group is flagged from 1.2 times the ground beside it, and only when it is fuller than 99 of 100 random sets of inside lines.

| Saves | flagged | directions agree | quarter turn | half turn |
|---|---|---|---|---|
| 15 saves of 4 older worlds, half-turn edges mostly too empty to tell | 0 | 0.99 to 1.07 | 0.93 to 1.08 | 0.98 to 1.04 |
| 32 saves of worlds with today's brains, 14 of them ends of study runs | 24 | 0.91 to 1.18 | 1.07 to 2.10 | 0.92 to 5.04 |

**What it can't do.** One save is one moment. A world with the flaw can look ok at some hours, so read several saves before calling a world clean.

## Claude-Null's two checks (1/1/2027, `west.py`, answer in `reviews/44-directions-at-cube-edges_answer_claude_science.md`)
Null agrees with the cause and points out what the repair would take away: on the four side faces "u" points east, so a creature can know where west is without having to find out. The sun moves west.

**1. Do sun eaters use it? Partly, it seems.** Mean drift to the west as a share of the usual speed, at least 20 squares from an edge, 28 saves:

| | lowest | middle | highest |
|---|---|---|---|
| side faces, by day | -0.04 | 0.25 | 0.35 |
| top and bottom face, by day | -0.11 | 0.09 | 0.14 |
| side faces, at night | -0.42 | -0.01 | 0.03 |

- By day sun eaters go west, and more so on the side faces in 27 of 28 saves. Waste eaters show nothing like it.
- At night there is no drift west. So it is not a fixed lean; light, food or the crowd has to set it off.
- **Not settled:** the top and bottom faces differ in light too, and food gives a direction of its own. This does not prove that the faces' directions are the reason. A run with the repair on would.

**2. The two sides of face 2: no clear answer.** A family that leans one way should crowd one half-turn edge and be missing at the other. At step 456 families leaning "minus v" do crowd one side only (127 near, 50 further in; the other side 50 and 59). At steps 6,373 and 23,349 they crowd both. So later on something else adds to it, such as being drawn to a crowd that is already there. Most other saves have too few families with a clear lean there.

## First look with directions from the globe (1/1/2027)
Jay looked before hearing the numbers: "The lines are gone from what I can tell, and the activity at the poles has definitely increased as predicted."
The same world with the switch off and on from step 0: N 128, seed 2, clouds on, bodies off, step 456. `gpu/compass_check.py`:

| | off | on |
|---|---|---|
| edges, no turn / quarter turn / half turn | 1.12 / 2.14 / 4.49 | 0.96 / 1.08 / 0.94 |
| within 8 squares of a cube corner, against the average | 1.60 | 1.19 |
| less than 4 / 4 to 8 / 8 to 16 squares from a pole | 0.31 / 0.32 / 0.41 | 1.91 / 0.91 / 0.58 |
| sun eaters on the day side | 96.8 % | 96.7 % |

`edge_check.py`: PILED UP with the switch off, ok with it on, too few creatures at the half-turn edges to judge them there.
**One world, one moment.** Distance to kin read 0 in both (nearest kin on the same square), so it says nothing. Still open: about 1 and 4 days, a second seed, bodies on, deaths in the dark, families' headings across an edge.
