# Kinmere code review: simulation core (Claude Science, 12/13)
Scope: commit 6b77343 (local folder). Read in full: `gpu/brain.py`, `gpu/brain.wgsl`, `gpu/globe_cpu.py`.
Read the relevant parts of `gpu/particles_globe.wgsl` (senses, move, births) and `gpu/globe_gpu.py` (step order).
NOT reviewed: viewer, painter, field shaders, savegame/rewind, tests, tools. Data checks used the Phase C logs.

## Plain-English summary (for the Owner)
- **The code is careful and correct where it matters most.** No energy leaks, exact replay, the GPU matches the CPU, and the overflow
  checks feed the ledger. I found no bug that invalidates Phase C.
- **The biggest finding is a reframing, not a bug.** The built-in "food smell" movement in the no-brain world is very gentle: at a typical
  slope it pushes about **3 brain output units**. That gentle push is enough for the no-brain world to hold the most creatures.
  Brains push about **30 units on average, mostly in uninformed directions**. So the problem is not that the slope signal is too weak
  for brains to hear. Many random brains already respond about as strongly as the built-in movement. The problem is that the brain's own
  undirected pushing is ~10x larger than the useful signal, and every push costs energy.
- **Free test, no code needed:** run the no-brain world with `taxis_gain = 0` vs the normal 0.5. That measures directly how much following
  the slope is worth in this world. It is the simplest form of the competition test.
- **Three code issues worth fixing** (details below):
  - brain outputs lean slightly negative (rounding)
  - brain biases are too small to matter
  - when the world is full, births go to the lowest-numbered creatures first

  Each changes results bit-for-bit, so each should come as a world option, like `brain_senses`.

## 1. Findings that change the science
### 1a. Scale check: the built-in taxis vs brain pushes
- Built-in taxis (`globe_cpu.py` step 6, `p_move_death`): push = (food difference across the 2 neighbours) x tg16 >> 21.
  At the typical slope (sense ~24, i.e. ~24.6k quanta), that is **0.0059 squares/step = 2.98 brain output units** (push_q = 129/65536 per unit).
- Phase C mean brain push: 0.05-0.13 squares/step = **~25-65 output units**.
- Velocity is damped by 0.9 per step, so a steady push p becomes a drift of 10p. The built-in taxis gives a steady ~0.06 squares/step drift up the
  slope. Brain pushes are larger and change sign often. They raise speed (and the speed^2 cost) without steady drift.
- Measured trend (Phase C logs, push day 2 -> day 12):
  - blind S0 brains got *quieter* in 2 of 3 seeds (-0.06 and -0.003); the third was flat (+0.0003). The gain-0 blind runs fell in all 3.
  - S1 brains got slightly *louder* in 5 of 6 seeds (S1-H96 +0.002 to +0.012).
  - So the sense input seems to add drive that selection does not remove within a year.
- **Consequence for the plan:** S1b (scaling the sense up) helps signal-to-noise, but the bigger lever is the undirected push:
  - slot-0 noise amplitude
  - recurrent chaos: loop gain > 1 at gain 0, so the memory churns on its own
  - possibly a lower `brain_push` cap (0.25 squares/step = 42x the built-in taxis at a typical slope)

  Correction to my Update-3 answer: a competition-test sweep of 25-200% of *full* push is far too strong. Sweep around the built-in level
  instead (about 1-10 output units, i.e. 0.002-0.02 squares/step). The built-in taxis code can *be* the follower.

### 1b. Brain outputs lean negative (rounding)
`act(a) = clamp(a >> 9, -127, 127)` in both brain.py (numpy `>>`) and brain.wgsl. An arithmetic shift rounds toward minus infinity, so every
neuron and every output averages about **-0.5 units** low. On the push outputs that is a steady push toward -u and -v in *each face's own axes*,
worth ~0.01 squares/step of drift after damping. That is ~1/6 of the built-in taxis drift, so not negligible next to the signal brains should learn.
It also explains why "sign agreement" in S0 sat at 49% instead of 50%: an output just below zero rounds to -1, one just above rounds to 0.
- MEASURED (10,000 seed-1 founders, H64, slot-0 noise only, 150 steps after warm-up): mean output -0.44 (u) and -0.38 (v) units (SE ~0.27 each, close to the expected -0.5). The clearer sign: **53.6% of brains push on average toward -u** (expected 50%; with 10,000 brains that is ~7 standard errors). The same run shows random founders push **~67 units on average with a within-brain spread of ~71 units step to step**, i.e. large, fast-changing, uninformed pushes, matching 1a.
- Fix: round to nearest, `(a + 256) >> 9`, in both brain.py and brain.wgsl, behind a world option (e.g. `brain_round 1`). The CPU answer key
  is frozen, so either give the CPU brain the same option (one line) or prove the GPU version against a small numpy check, as with S1.

### 1c. Brain biases are almost useless
Biases b_h and b_o start at -64..64 (`randomize`) and are added *before* the >> 9. So a starting bias is worth at most 64/512 = **0.125 output units**.
Mutation moves a bias by at most +-4 per hit (1% chance per birth), so reaching one useful output unit (512) takes ~128 same-direction hits.
In practice brains have **no working bias**: no way to set "a default push" or "default: don't split" except through noise and memory.
- Fix options (world option):
  - scale biases by 512 (start range -64..64 units)
  - or, simpler and common in neuroevolution: **a constant input slot** (e.g. slot 3 = 127 always), whose W_in weights act as biases at
    the same scale as other weights
- This matters for split timing too. Output 2 > 0 gates splitting, and with no usable bias, "wait" vs "split now" is decided by
  noise and memory (split_share ~0.47-0.49 in the logs, i.e. close to a coin flip).

### 1d. Births at a full world go to the lowest slot numbers
CPU step 9 (`spl[:nb]`) and GPU `s_birth` ("the k-th splitter (slot order) fills free_list[k] if k < n_free"): when there are more splitters
than free slots, **the splitters in the lowest-numbered slots reproduce and the rest wait**. That is a selection rule unrelated to fitness.
- At steady state (320-390k alive, cap 450k) it never binds: ~260 births/step, ~60k free slots.
- It **does** bind in the first explosion: the Phase C logs show exactly 450,000 alive at step 300. During that window, lineages sitting in
  low slots win the race. Low slots are mostly the earliest-born, i.e. whichever founders split first. **This feeds the 5-founder lottery**
  discussed in the consults.
- Fix (world option): when n_split > n_free, order splitters by a per-step hash (random but deterministic) instead of slot number,
  e.g. rank by `h3(i, stream)`. On the GPU that needs a sort or a two-pass selection, so a simpler fix may be enough: start studies with
  a cap high enough that it never binds, or log how many steps it binds (a one-line recorder counter: `max(0, n_split - n_free)`).

## 2. Correctness: things that are right
- **Energy ledger:** every channel of energy in and out is counted (sun in, decay out, metabolism out). Writes, detritus and absorption are
  internal moves. The step's `error` compares totals before and after. Overflow is detected and wrapped (`& M`) rather than hidden, so any wrap
  shows up as ledger error. Good.
- **Absorb:** demand-proportional sharing when a square is oversubscribed (`gr = req*fv // D`) never grants more than exists. Integer floors
  leave tiny remainders in the field rather than creating energy. Good.
- **Brain maths fits in i32:** worst case |acc| = 32767 + 64x127x127 + 128x127x127 ~ 3.1M, far below 2^31.
- **Hashing:** weight bytes use c = 4*word + byte and bias words use c = 4*word with word >= OFF_BH, so their hash inputs never collide.
  Mutation "hit" and "size" use different bits of one hash, which is fine. `h % 255` modulo bias is ~1 in 2^32 (negligible).
- **Mutation by child slot, chemistry by parent slot:** both are deterministic and each parent splits at most once per step, so no collisions.
- **Selftest** covers randomize, think, copy_mutate (including rate-0 exact copy and the mutated share), state round trips, undo and memories.
  Solid.

## 3. Performance (brains = ~5x slowdown)
- `think_all_pass` dispatches one workgroup for **every slot of the capacity** (450k), alive or dead. At 320-390k alive that is 13-29% wasted
  work, and dead slots' memories are rewritten each step (harmless, but traffic). A compacted alive list (the step already builds scans)
  would give roughly that much speed back.
- Each thread reads weights one u32 at a time through `wget` with a block switch. That is fine for correctness. A later speed pass could
  move a creature's W_hh into workgroup memory in tiles, but the sim is memory-bound, so measure first.
- `GpuBrains.get_rows` reads the whole memory buffer (~115 MB at 450k x H64) for any call. `put_rows` writes one row per Python call.
  Both are fine for undo of a few hundred births, but slow if a future tool calls them for many slots.

## 4. Smaller items
- **Phase C logs show as modified in git** (`runs/c_*/log.csv`), but the only change is line endings (CRLF/LF); no data changed
  (`git diff --ignore-all-space` is empty). Either commit them as they are, or add a `.gitattributes` rule (`runs/**/*.csv -text` or `eol=lf`),
  so "byte-identical re-run" checks are not fooled by line endings.
- `sun_K` divides by `denom`, which is 0 when no square is lit at t=0 (the open docket item). `sun_total == 0` returns early, but a tiny or
  odd world can still hit it. Add a guard: `if denom == 0: return 0`.
- Velocity noise (`noise 0.1`) alone gives a typical speed of ~0.29 squares/step (sd 0.1 per axis, damping 0.9). Brain worlds run at 0.30-0.36.
  So most movement, and most of the move cost, is built-in noise that no creature can control. Worth knowing when reading speed results.
  A noise setting per study (or making noise heritable) is a lever for later.
- `slope_sense` truncates toward zero, then caps. That is symmetric and fine (unlike the brain's `>>`).
- `GlobeParams` asserts are good. Adding the S1 sense scale (`10`) as a parameter (`sense_shift`) would make S1b a setting rather than a code change.

## 5. Suggested order (fits the docket + consults)
1. **Family ID** (already planned).
2. **One "brain settings" spec**, all world options, default = today bit-for-bit:
   - `brain_round` (1b)
   - constant input slot (1c)
   - slot-0 noise amplitude
   - `sense_shift` (S1b)
   - a binding-births counter (1d)
3. **Free taxis test:** no-brain world, `taxis_gain` 0 vs 0.5, 3 paired seeds (~8 min each, 48 min total). This says whether slope-following pays.
4. Competition test at built-in-taxis push levels, then the founder ladder.
