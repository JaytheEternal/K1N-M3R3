# Note 44 for Claude Science: directions at the cube's edges (1/1/2027)

Please work from this note and the files named here, not from GitHub or memory. Leave everything else in `PROJECTS/lines` closed.

## The world, in short
The globe is a cube with six square faces of 128 x 128 squares. Each face has its own two directions, u and v. Creatures have small recurrent brains, inherited with small changes. A brain gets smells of food and waste and the direction of the crowd as pairs (u, v), and gives a push (u, v). `cross()` in `gpu/globe_geom.py` carries a creature over an edge. Along 6 edges the two faces' directions agree, along 4 they differ by a quarter turn, along 2 by a half turn.

## The flaw
At an edge, place and speed are turned. The brain's push is read in the directions of the face the creature stands on, and its memory is left alone. So a steady lean "minus v" points another way after a turned edge.

## Measured
Creatures per area in the 2 squares at an edge, divided by the strip 10 to 13 squares in. One world, step 456 of its life, no bodies. Toy = 200,000 walkers with a steady push taken from that world's families, no food, births or deaths.

| Edge | World | Toy, push as in the sim | Toy, push turned at the edge |
|---|---|---|---|
| directions agree | 1.12 | 1.10 | 1.08 |
| quarter turn | 2.14 | 2.42 | 1.11 |
| half turn | 4.49 | 6.64 | 1.10 |

- Mean heading of the same family on both sides of a turned edge, agreement from -1 to 1: 0.73 in face directions, 0.08 after applying the edge's turn.
- Creatures within 6 squares of the turned edges beyond what the strip further in would give, share of all: 3.9 % at step 456, 2.8 % at 6,373, and 1.0 to 4.8 % in four other saves. The same sum at the edges that agree gives -0.1 to 1.2 %.

## The proposed rule
`PROJECTS/lines/spec-COMPASS.md`, sections 1 to 5. In one sentence: each creature carries a compass of 0 to 3 quarter turns, its directional senses are turned into its own directions before the brain, its push is turned back after it, `cross()` turns the compass, and a child inherits it. It is a switch; off is today's world.

## Questions
1. Is the explanation sound? What else could give these numbers, and which cheap check on saved worlds would tell it apart?
2. Is anything with a direction missing from the table in section 1, or treated wrongly there?
3. Is a compass per creature the right repair? Compare it with (a) directions taken from the globe itself, such as north and east, and (b) directions relative to the creature's own heading. What does each do to selection?
4. Walking around a cube corner leaves the compass a quarter turn off. Does that matter, and can it be measured?
5. Everyone starts at 0, and children inherit the compass. Does either one bring in a bias, for instance kin with the same lean and different compasses? Would a random start for founders be better?
6. Brains that evolved without the compass and get it switched on midway: what should we watch for before comparing such a world with an older one?
7. Is the test in section 5, point 6 enough, and is its bar fair? What would show harm we haven't thought of?
8. Which finished results would you rerun first, if any? The blind walkers in `PROJECTS/WALK-results.md` had their heading turned at edges, the brains they were compared with did not.

Write the answer to `reviews/44-directions-at-cube-edges_answer_claude_science.md`. Say plainly where you are unsure.
