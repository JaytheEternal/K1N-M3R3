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

**C1** New sense kind `touch` with `axis` 0 (first axis), 1 (second) or 2 (press) and `full` = the amount that reads 127: value = T(amount x 127, full), kept within -127..127. Rows 20, 21, 22 of the table. **`full` = 13107 for both axes (0.2 squares) and 65536 for press (one square).** Measured in one real world (N 64, step 321,911, 8 small moves, one day to settle, then one day, 114,000 alive; 12.2 % not touched at all): the axes read 22 in the middle and 80 at the 90th percentile, 1.7 % are at 127; press reads 22 and 108, 6.5 % are at 127. That fits the rule the other senses were set by (a typical reading near 30, at most 15 % at 127). A higher number for press would spare the top but make the typical shove fainter.
**C2** What is felt is the touch of the step before.
**C3** The direct path from senses to pushes (`REFLEX_ROWS`) covers rows 1, 2 and 4 to 19 only. With spacing on, rows 20 to 22 join at the END of that order (21 direct rows instead of 18) in all three touch modes of C5, so founders get random weights there and children's changes can reach them. The mode never changes the number of rows, the founders' weights or what a birth draws; it only changes what the three rows read. With spacing off there are 18, and every brain and every birth stays byte for byte today's.
**C4** A world made before touch has 0 in those direct weights and random ones into the hidden cells; nothing is rewired when it is loaded.
**C5** `touch_mode`: what rows 20 to 22 read while spacing is on: 0 = *numb* (they read 0), 1 = *real* (one's own touch), 2 = *borrowed* (the donor's, C5b). Saves carry `spacing`, `r16`, `touch_mode` and the touch table; rewind restores all four; an old save opens with spacing off. `recipe.switches` offers *Bodies take room* (touch real).
**C5b Borrowed touch** (the comparison arm): a living creature i reads rows 20 to 22 from the touch of slot d = LIST[hash3(TCH_SALT, t, i) % n_alive], all three numbers from the same d, as they stand in d's own axes; LIST = the living slots of that step, lowest first, as in `b_scr_fill`; TCH_SALT = 0x54434800. d may be i itself. A new d every step. Only these three rows are borrowed; `brain_scramble` and its rows 1, 2 and 4 to 19 stay as they are. Same weights and same amount of signal as real touch, but it says nothing about one's own surroundings.
**C6 Checks.** Save, load and rewind in the middle continue the same world byte for byte. Numb, real and borrowed differ in nothing, births included, until the first brain reads a touch that is not 0. Borrowed: with one creature alive it equals real; with many, each row read equals the key's row of d, and the other rows equal those of real in the same step. A creature shoved from one side reads the right sign on every face and right after crossing an edge.

## D. Counting (job 3)

**Passing through:** in one step the two change sides (D before and D after have a negative dot product) and at some moment their centres are closer than half of ri + rj. Counted along the real way of small moves, by replaying one step with `spacing.step(on_move=...)` from a read of the world just before it moves; for worlds without spacing the straight way. Given per creature per step, for all, for the sunny side, for the night side and for the lowlands.
Also: creatures per square (median, most crowded tenth), share pressed, wanted against real speed, number alive, body sizes, each by way of life. The sense test (same step with and without the touch rows) gives the steering.

Measures from the consult (note 42), on every look: area covered per square and the share of squares above 100 %; distance from the birthplace after 1/10 and 1/2 day; kin among touching neighbours against shuffled family labels; way made by own push against by shoves, by energy; effort spent against neighbours (speed tried for minus way made); deaths after dusk by depth in the crowd; energy at splitting; generations per day.

**Ties, looked at closely (the Owner's wish, 12/31):** share of creatures tied; number and sizes of bodies, largest one; distance of tied pairs; ties lost per tied creature per day, apart by cause (snapped by distance, partner died, let go); cost of moving and crowd around tied against single ones, within the same way of life; *stay* and the other tie genes. In "tied against single" comparisons each creature keeps the group it had at the start of the period, and those who leave the count are counted too (lesson of `bonding/night.md`).

## E. Runs (the Owner's yes, 12/31)

Time per step decides 8 or 4 (told to the Owner). Bets are written down before anything runs. Worlds: the two starts of bonding stage 1 (`s1-mixed-free`, `s1-spec-free`), ties on. Bodies grow over day 1: at step s of it r16 = 10923 x s / 4300, cut; day 1 is never part of a result.

1. **Check:** both starts, today's rules against spacing with real touch: the growing day and one full day after it. Look for a jolt, trapped crowds at dusk, and everything under *Ties*. The Owner gets the tie numbers before the long runs start. Stop and ask if `error` is not 0, if ties snap more than twice as often as today, or if the share tied differs from today's by more than a quarter.
2. **First look:** 16 days, both starts, *real* against *borrowed*: four runs. Results from days 2 to 16, per day and per generation. The finished runs without spacing are background only, since lives there are also faster and dearer.
3. Then a new world, N 200 or more, with spacing, real touch and clouds from the first day, for the Owner's eyes.

World sizes are not pooled: the day's edge moves 4N / 4300 squares per step. "More alive" says nothing about room, because slower lives alone raise it as much (small copies: 27 to 37 % with a stronger brake and no bodies, 23 % with the rule). Two starts give signs, not a claim; a claim needs a second set of dice.
