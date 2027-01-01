# COMPASS: a creature's sense of direction turns with it at a cube edge (draft 1, 1/1/2027)

**State, 1/1/2027: on hold for Jay's choice.** Claude-Null (note 44): a compass per creature removes the lines, and also the sense of west that creatures get for free on the side faces today. The other way is to give directions by the globe itself (east and north, a fixed table per square, nothing to carry or save); its weak spots are the two poles. Whichever is chosen, the next draft takes over from the answer: `slope_u` / `slope_v` are directions too; half a pair or unequal scales are refused; each turned edge must fall within the range of the six unturned edges of the same save, at step 456 and after about 1 and 4 days, with bodies on as well; the same family's heading must agree across an edge after its turn; time in light, deaths in the dark, crowds at corners and poles and the distance between kin are compared with the same world with the switch off.

**Why:** `lines.md`. Jay's yes, 1/1/2027, 3:56 AM ET: "Yes we absolutely should fix that, show it to Null before we build it, and I'll check the world in the viewer once its completed." A world switch. Off for every old world.

## 1. What has a direction, and what happens to it at an edge today

| Carried or read | Today | With the switch |
|---|---|---|
| Speed | turned by `cross()` | the same |
| Wanted speed, way made, touch (bodies take room) | turned by `cross()` in `spacing.wgsl` `go()` | the same |
| Pull of a tie | worked out anew each step in the creature's own face directions, nothing kept | the same |
| Smells of food and waste, crowd direction (sense pairs of kind `rel_u` / `rel_v`) | read anew in the directions of the face it stands on; right for that face | turned into the creature's own directions before the brain |
| Touch as the brain feels it (rows 20, 21) | face directions | the same turn |
| Brain memory | numbers without named directions, learned in face directions; **not turned** | nothing to turn: the brain never sees a face direction again |
| The brain's push (outputs 0, 1), with any steady lean | face directions; **not turned** | turned from the creature's own directions to the face's, after the brain |
| A child | starts without speed, reads its push in the face where it lands | takes its parent's compass, carried over an edge if it lands beyond one |
| Blind walkers' heading | turned | not together with this switch (refused) |

Not directions: output 2 (ready to split), energy, light, levels, noise, press, genes.

## 2. The rule
Each place has a **compass** q in 0..3: where the creature's own "u" points, in the directions of the face it stands on: (1,0), (0,1), (-1,0), (0,-1). Own v is a quarter turn further.
1. **Start:** 0 for everybody alive when the switch is thrown. Until its first turned edge a creature does exactly what it does today.
2. **Before the brain:** each pair (su, sv) becomes own = R(q)^T (su, sv). Whole quarter turns: swap and change sign, no rounding. Senses are cut to -127..127 evenly, so a sign change always fits.
3. **After the brain:** push = R(q) (out0, out1). Everything later sees face directions, as today.
4. **Crossing:** the vector of q goes through the same `cross()` as the speed, at every move, the small ones included, and is read back as q. So a corner crossed in two goes is right as well.
5. **Birth:** the child's q is the parent's after the parent's move, sent through the `cross()` that places the child.
6. **Scrambled senses and borrowed touch** (study controls): the reader turns what it is given with its own compass.

## 3. What it can't do
A globe has no single "straight on" everywhere. On this cube all the curving sits in the 8 corners: a creature that walks once around a corner comes back with its compass a quarter turn off. That is the cube's shape, not a mistake. Also unchanged: squares are skewed near corners, and grid lines bend a little at every edge.

## 4. How it is built
- `gpu/compass.wgsl`, new: two passes, `c_in` (rows, pairs taken from the sense table by kind, plus 20 and 21 with touch) after the senses and before the brain, `c_out` after the brain.
- The compass lives in the unused second half of the label buffer (where blind walkers keep their heading). `p_move_death`, `s_birth` and `spacing.wgsl` `go()` carry it.
- `set_compass(on)`; switch key `compass` in `recipe.py`, name in the World menu: "Sense of direction turns at edges". Saves get the key `compass`, rewind keeps it; a file without the key is off. Worlds without brain v2 or body-plan labels refuse it.
- **Off:** no pass runs and no shader branch writes.

## 5. Proof
1. **Off is today's world:** state equal byte for byte after 300 steps, bodies on and off, and the world fingerprints of the test suite unchanged.
2. **On, before any crossing:** the same as off for every creature until the first one crosses a turned edge.
3. **Hand cases:** all 12 edges from both sides, and all 8 corners: a brain with one steady lean and no noise walks on, and its compass equals a separate calculation from `FRAMES`. Walking back gives the old compass.
4. **Processor twin:** c_in, c_out, crossing and birth against plain numpy, number for number, with bodies on and off.
5. Save, load, rewind, switch off and on again: exact. Energy books exact.
6. **The world itself:** N 128, seed 2, clouds on, bodies off, step 456, one more seed, and both with bodies on. Measure as in `ages.py`. **Bar:** crowding at the quarter-turn and half-turn edges between 0.75 and 1.35 in both seeds, bodies off (today 2.14 and 4.49 in seed 2; edges without a turn 1.12). Outside = not fixed, back to the design.

## 6. Order
Null answers. Anything that changes the science goes to Jay first. Then code, one review, tests on the card (only when Jay has freed it), then Jay looks at the world in the viewer. Studies under way keep the switch off.
