# GLOBE DIRECTIONS: creatures sense and push in east and north (final design, 1/1/2027)

**Jay's choice, 1/1/2027, 4:25 AM ET:** option 1, directions from the globe, the same for everybody. It replaces the private compass of `spec-COMPASS.md`.
Reasons and measurements: `lines.md`; Claude-Null's advice: note 44. A world switch, key `compass`, off for every old world. Off = today's world, byte for byte.

## 1. The rule
Today a brain smells and pushes in the directions (u, v) of the cube face it stands on. With the switch, in **east** and **north** of the square it stands on.

1. **Table.** For the middle d of each square: east = z x d (made length 1), north = d x east. Tu and Tv are the ways one goes over the globe per square along u and v.
   J = [[Tu.east, Tv.east], [Tu.north, Tv.north]], divided by sqrt(det J), so det J = 1. (east, north) = J (u, v), and the way back is
   inverse J = [[J11, -J01], [-J10, J00]]: one table serves both ways. Kept as `rint(J * 16384)`, four i32 a square.
2. **Senses, after every sense is written and before the brain:** each pair (su, sv) becomes J (su, sv): smells (`slope`, `rel`), crowd, and touch (slots 20 and 21, only while bodies
   take room). Rounded to the nearest, halves away from zero. If the larger of the two is above 127, both shrink by 127 / larger (cut toward zero), so the direction stays.
3. **Push, in the move:** (tx, ty) = inverse J (out0, out1) * push_q, in 64 bits, rounded once at the end. The brain's own outputs stay as they are: east and north.
4. **All the rest is unchanged:** speed, ties, room-making, noise, births, cost, levels, energy, light, press, the split output.
5. **Borrowed senses** (the study controls): the reader turns what it is given with its own square.

**Why J and its inverse, and not a plain turn:** the two are each other's inverse, so a brain that only follows a smell walks as it does today. Only a lean, or a mix of the two axes, means
something new. Squares are skewed by up to 30 degrees near the cube's corners; a plain turn would be off there.

**Nothing to carry, inherit or save** except the switch itself.

## 2. The poles
- No square's middle is a pole (N is even), so east and north exist everywhere. In the four squares around a pole they differ by a quarter turn from one to the next.
- **Who leans north ends at the pole.** That is what "north" means and no table can avoid it: directions on a globe must break somewhere. Fading them out near the pole
  would only make a new seam, a ring around it. So the poles are left as they are, and measured.
- **Toy** (`globe_walkers.py`, 100,000 walkers with the steady leans of real families, no food, no deaths; crowding against the average):

| | edges, no turn | quarter turn | half turn | corners | less than 4 squares from a pole | 4 to 8 | 8 to 16 |
|---|---|---|---|---|---|---|---|
| today, step 456 | 1.13 | 2.41 | 5.98 | 3.3 | 0.6 | 0.6 | 0.6 |
| **globe, step 456** | 1.04 | 1.09 | 1.07 | 1.0 | **25** | **8** | 2.7 |
| today, step 4300 | 1.19 | 2.07 | 8.91 | 7.4 | 0.1 | 0.2 | 0.2 |
| **globe, step 4300** | 1.03 | 1.01 | 1.17 | 0.4 | **111** | **42** | 13 |

- So the lines go and **the poles become the gathering place.** In the toy nobody starves or has children, so this is the worst case. In the world the poles get the least light:
  families that lean north should starve there and become fewer. That is a guess until a run shows it.

## 3. Build
- `gpu/compass.py`, new: `table(geom)`, and the plain numpy twins `turn_in` and `push_out`.
- The table goes behind the 168 numbers of the edge map in `em_buf`: no new binding. `PStep.pad1` becomes `compass`: bit 0 = on, bit 1 = touch is a pair too.
- `particles_globe.wgsl`: a new pass `c_in`, and one branch in `p_move_death`.
- `set_compass(on)`; refused without second-generation brains, with the blind walk, with half a pair, or with a pair of unequal settings.
- Save key `compass` (only while on), rewind, reset, recipe and World menu: "Same directions everywhere (east and north)".

## 4. Proof
1. Off: state equal byte for byte, bodies on and off; all fingerprints unchanged.
2. Table against a separate calculation (small steps over the globe). `c_in` and the push against numpy, number for number, bodies on and off.
3. Save, load, rewind, rerun from the record, off and on again: exact. Energy books exact.
4. **The world** (N 128, clouds on, seed 2 and one more, each also with the switch off; step 456, about 1 day, about 4 days; once with bodies on): `edge_check.py` passes, and each turned
   edge lies within the range of the six unturned edges of the same save. A family's heading agrees across a turned edge after the turn (0.08 today, should come near 0.73).
5. **Harm table, on against off:** sun eaters' share of time in light, deaths in the dark, crowding within 8 squares of the corners and of the poles, distance between close kin.
   Reported to Jay, whatever it shows. No bar was set for the poles before the run.

## 5. Not in this switch
Option 3 (steering by turning) and a sense of light direction: Jay's ideas for later.
