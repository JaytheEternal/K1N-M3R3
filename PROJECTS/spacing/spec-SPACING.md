# Spec SPACING: bodies that can't pass through each other (build spec, 12/31/2026)

The Owner chose on 12/31: when two creatures meet, both shift aside while moving; 8 small moves per step, 4 if 8 is too slow; a creature pays for the speed it tries for, being shoved is free; a body's size is its stored energy, a third of a square wide at one unit, and the heavier one gives way less; touch is felt from the start.
**Answer key: `gpu/spacing.py`** (slow, whole numbers, numpy), wired into the processor world (`gpu/globe_cpu.py`: `world.spacing = 8`). Where words and `spacing.py` differ, stop and ask. Its own checks: `gpu/test_spacing.py`. Ready answers for the card: `gpu/ref_spacing.npz`.

Units: 65536 = one square; energy 2^20 = one unit; L = squares per face side x 65536. T(x, n) = x / n cut toward zero, n > 0 (WGSL's `/` on i64). isqrt = floor of the square root, exact. All sums and products in i64 / u64. No float anywhere.

## A. The rules

**A1 Size.** r = min(isqrt((energy x r16^2) >> 20), 32767) with r16 = 10923, a setting from 0 to 10923 so that a study can let bodies grow slowly after switching on; from the energy after paying in this step; it stays the same through the step. So two bodies never touch from farther than 65534 = just under one square.
**A2 Order of a step.** `p_move_death` works out the wanted speed W as today (push, noise, tie pull, clip, speed limit), pays for W, and removes those who ran out of energy, but moves nobody: place unchanged, speed row = W. Then the spacing passes (A3 to A6) for everybody still alive. Then letting go of ties (`b_clear`, with the new places), then births as today. Leftover energy of a dead one lands on the square it stood on (it is always 0 while `death_q` is 1).
**A3 Small move.** n = 8. In small move k = 0..n-1 everybody moves by T(W (k+1), n) - T(W k, n), on both axes, at once.
**A4 Making room.** Then, from one snapshot of all places, for each creature i and each other living creature j with D = place of j minus place of i, d2 = Dx^2 + Dy^2 < (ri + rj)^2:
- d = isqrt(d2). If d2 = 0 (the very same spot): d = 1, and D = (+1, 0) for the lower slot and (-1, 0) for the higher one; on the second axis instead of the first if (slot i + slot j + t + k) is odd. t = the number of the running step, before it is raised at the end of `step()`.
- gap = max(ri + rj - d, 0); share = (energy j << 16) / (energy i + energy j), cut; give = gap x share. Test the distance first: only then divide (two bodies of size 0 never touch). The sum of two energies passes 2^32, so add them in u64.
- S += (T(-Dx x give, 131072 d), T(-Dy x give, 131072 d)); press += give >> 17.

So each pair closes half its overlap, the light one doing most of it. The limit: if |Sx| or |Sy| is 2^30 or more (a huge pile), first both become T(S, 65536), or the squares pass 2^63. Then, if |S|^2 > 16384^2 (a quarter of a square): S = T(S x 16384, isqrt(|S|^2)) on both axes.
**A5 Then everybody moves by its S,** after the limit, at once.
**A6 The speed you really had.** A = the sum of all moves of A3 and A5 in this step. Each move is added to A in the axes it starts in; then A turns if the move crossed an edge. New speed = A, shortened to `vmax16` in the same way as S if it is longer (the cut can leave it one unit over, as `scale_v` does today).
**A7 Touch.** Kept per slot, three i32: (tu, tv) = sum of the S of this step, after the limit, and press = sum of all press, held at 2^31 - 1 after every small move. 0 for the dead, the newborn and every slot not alive.
**A8 Cube edges.** Every move goes through `cross()`. W, A and (tu, tv) all turn with the axes. D across an edge is that of `bond_look` (spec BOND P2): the other one's place in i's own axes, for the four faces that touch i's face. From j the same pair gives exactly -D, turned. Two faces that don't touch never meet.
**A9 Books.** Spacing changes places and speeds only, never energy. Being shoved costs nothing in that step; the speed it leaves is paid for in the next step, as any speed is today. The step's `error` stays 0.
**A10 Switch.** `spacing` = small moves per step, 0 = off. Off is today's world byte for byte. Refused together with the blind walk (`brain_walk`; the processor world refuses that setting anyway). `reset()` switches it off, as with ties. While it is off there is no touch: `touch` is None on the processor, all 0 on the card.

## B. The passes on the card (job 1, Muse's app)

**B1** One new file `gpu/spacing.wgsl` and one new class in `gpu/spacing_gpu.py`, with buffers and a bind group of their own. `particles_globe.wgsl` changes in one place only: the branch of A2 in `p_move_death`.
**B2** How neighbours are found is free, as long as every pair of A4 is counted once from each side. In real worlds a creature has about 50 others near enough to check with bins half a square wide, and up to about 115 creatures stand on one square; nothing may break or be left out in a denser place, not even with everybody on one square (only slower). A fixed number of places per bin is therefore not allowed. Suggested: count per bin, prefix sum, scatter, afresh for every small move. Near a cube corner two of the nine squares around a creature can be the same one, or none: never count a pair twice.
**B3** Order can't matter: whole-number sums, one snapshot for all reads, each creature writes only itself.
**B4** `GpuGlobe.set_spacing(n, r16=10923)` switches it in a running world and `touch()` reads the three numbers per slot. No setting is saved yet and no sense reads it (job 2).
**B5 Checks,** in `gpu/test_spacing_gpu.py`:
1. Off is today: 300 steps of a world with brains, forests and ties, byte for byte.
2. Every case in `ref_spacing.npz`, number for number, all eight outputs. It can't hold the two guards that need tens of thousands of neighbours (the 2^30 step of the limit, press at 2^31 - 1): test those two functions alone.
3. 200 steps of a brainless world with r16 raised from 0 to 10923 over the first 100, card against `globe_cpu.py` with `spacing = 8` and the same `body_r16`: every table and the field equal after every step; the same with 4. (Needs scipy for the answer key; skip with a clear message if it is missing.)
4. 5,000 creatures on one square, and none at all: no crash, equal to the key.
5. `error` 0 on every step of half a day with brains and ties.
6. The time per step off, with 4 and with 8, at N 64 and N 200, creatures near those of real worlds (100,000 and 975,000).

## C. Senses, saves, switch (job 2, Qwen4)

**C1** New sense kind `touch` with `axis` 0 (first axis), 1 (second) or 2 (press) and `full` = the amount that reads 127: value = T(amount x 127, full), kept within -127..127. Rows 20, 21, 22 of the table. `full` comes from a measurement in a real world, as the other senses' numbers did; in the small copy 13107 (0.2 squares) for the axes and 65536 (one square) for press would read a middling 28 and 51, and full only for about one creature in a hundred.
**C2** What is felt is the touch of the step before.
**C3** The direct path from senses to pushes (`REFLEX_ROWS`) covers rows 1, 2 and 4 to 19 only. With touch on, rows 20 to 22 join at the END of that order, so founders get random weights there and children's changes can reach them. With touch off, every brain and every birth stays byte for byte the same.
**C4** A world made before touch has 0 in those direct weights and random ones into the hidden cells; nothing is rewired when it is loaded.
**C5** Saves carry `spacing`, whether touch is felt, and the touch table; rewind restores all three; an old save opens with spacing off. `recipe.switches` offers *Bodies take room*. *Numb* = spacing on, rows 20 to 22 left out.
**C6 Checks.** Save, load and rewind in the middle continue the same world byte for byte. Numb and full differ in nothing until the first brain reads a touch. A creature shoved from one side reads the right sign on every face and right after crossing an edge.

## D. Counting (job 3)

**Passing through:** in one step the two change sides (D before and D after have a negative dot product) and at some moment their centres are closer than half of ri + rj. Counted along the real way of small moves, by replaying one step with `spacing.step(on_move=...)` from a read of the world just before it moves; for worlds without spacing the straight way. Given per creature per step, for all, for the sunny side, for the night side and for the lowlands.
Also: creatures per square (median, most crowded tenth), share pressed, wanted against real speed, number alive, body sizes, each by way of life. The sense test (same step with and without the touch rows) gives the steering.

## E. Before any study run

Time per step decides 8 or 4 (told to the Owner). Then the first look of the design page: 4 runs, numb and full in two worlds, with the bets written down first.
