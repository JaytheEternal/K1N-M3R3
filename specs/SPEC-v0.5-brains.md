# SPEC v0.5 -- brains (first layer) + a recorded no-brain baseline

STATUS: OWNER ANSWERED 12/10: D1, D2, D4, D6-D10 APPROVED; D3 CHANGED (senses one at a time, measured);
D5 CHANGED (observe first, see below; still open for discussion). Plus: a steps -> days clock in the viewer.
(Was: DRAFT 12/10.) Docket order: v0.2b-v0.4 DONE -> "layers: brains -> bonds -> eating ->
stealing, one toggleable layer at a time". Brains are the next line, not a leapfrog.

## Why
Today every creature steers the same way: a FIXED pull up the food slope (channel 0) plus noise, the same
strength for all (`tg16` in globe_cpu.py step 6). Genes only choose what a creature absorbs (a) and gives off (w).
So nobody can evolve a better way to move, flee a crowd, follow kin or rest at night. A brain per creature makes
behaviour heritable and lets evolution find it.

## What we already know (measured)
- Brain cost probe 12/8 (gpu/brain-runs): i8 whole-number brains are the fastest AND bit-exact (CPU == GPU).
  At 255,000 creatures: ~1k numbers 1.1 ms/step, ~4.4k 2.7 ms, ~10k 5.3 ms (memory-speed bound).
- This PC: graphics memory 16 GB, ONE graphics buffer at most 2 GB (so big brain tables are split in parts,
  as the probe already did), system memory 15 GB.
- Owner world: N=128, sun 6000, room for 450,000; ~391-406k alive (food-limited).

| Brain size (numbers) | Brain table at 450k slots | Extra time per step at ~400k alive (estimate) |
|---|---|---|
| ~1,000 | 0.45 GB | ~1.7 ms |
| ~4,400 | 2.0 GB | ~4.2 ms |
| ~10,000 (Owner's ideal, 12/8) | 4.5 GB (3 parts) | ~8.3 ms (brains alone ~120 steps/s) |

## Decisions for the Owner

**D1 Baseline first (v0.5A). APPROVED.** Note: 1 day = 4,300 steps, 1 year = 12 days = 51,600 steps, so the
baseline run = ONE SIM YEAR (51,600 steps). Docket 12/9: "baseline worth recording BEFORE brains (a control)". Recommend:
one real run of TODAY's sim at the Owner world (start from 5, ~50,000 steps = ~12 days), saved as a .kin
every 10,000 steps, plus a log every 100 steps: population, births/deaths, average + spread of the diet genes,
crowd count. Later brain runs are compared against it (same seed, same world). This is also our first long
"real run".

**D2 Brain size. APPROVED.** RESULT 12/10 (runs/brain_bench): H=64 = 8,776 numbers ~110 steps/s at the Owner world
-> first brain run uses ~8.8k (64 sense slots, 64 hidden = memory, 8 outputs). ~1.4k ~290/s, ~4.5k ~180/s. Recommend: size is a WORLD SETTING (in the New world panel), chosen once per world.
First brain run at ~10,000 numbers (Owner's ideal) if it keeps >= ~30 steps/s at the Owner world; else ~4,400.
We measure before deciding (job V5B bench).

**D3 Senses (inputs, ~24).** Recommend, all whole numbers scaled to the same range:
- food slope on each of the 4 channels, 2 directions each (8) -- the globe's seams are already handled
- level of each channel on my square (4)
- my energy (1), my speed in 2 directions (2)
- sunlight on my square now (1) -- day/night
- how crowded my square is (1)
- a random number (1) -- lets brains choose to explore
- MEMORY: the brain's own previous outputs fed back in (~5) -- a small short-term memory, almost free.
OWNER DECIDED 12/10: add the senses ONE AT A TIME and measure each one's effect against the baseline before the
next (slower, but real data). Order proposed (Owner may reorder): S0 no senses (only the random number + memory) ->
S1 food slope -> S2 my energy -> S3 levels on my square -> S4 the other channels' slopes -> S5 sunlight -> S6 crowd
-> S7 my speed. Each step = one run of the same length, same seed, compared on the baseline's log columns.

**D4 Actions (outputs). APPROVED** (Owner asked for a plain-English walk-through: given in chat 12/10). Recommend for v0.5: steer push in 2 directions (replaces the fixed food pull) and
"ready to split" (a creature may wait for more energy before having a child). What it gives off (w genes) stays a
gene for now. Reserved for later layers: messages (bonds B3), bite (B8).

**D5 How the first brains start.** Owner world starts from only 5 creatures; random brains would likely wander off
and die. Recommend: the first brains are WIRED TO ACT EXACTLY LIKE TODAY'S CREATURES (food-slope -> steer,
everything else 0), then mutation changes them. So a brain world starts as the baseline and can only drift from
there -- a clean comparison. Alternative: random brains + a bigger start (e.g. 50,000).
OWNER DECIDED 12/10 (open for more discussion): OBSERVE FIRST. Start brain worlds with random brains and today's
start (5 creatures); if they all die, raise the start step by step (e.g. 5 -> 50 -> 500 -> 5,000) until they
survive -- if that is ever needed. Other option to test: keep 5 but start them CLOSE TOGETHER. The 'wired like
today' brain stays as a TEST tool (proof 2) and an optional start mode.

**D6 Inheritance. APPROVED.** Recommend: a child copies its parent's brain with small random changes (each number has a
small chance to move by a little; the rate is a world setting). No learning during life in v0.5 (brains are
fixed from birth; evolution does the work). Learning = a later idea.

**D7 Brain upkeep. APPROVED.** Docket idea: complexity must earn its keep. With one fixed size per world, size cannot
evolve yet, so recommend: a small fixed energy cost per step for having a brain (setting, default 0 at first so
the first comparison is fair), and size-that-evolves as a later step.

**D8 Exact + toggle (rules we keep). APPROVED.** i8 numbers, whole-number sums: GPU == CPU bit for bit (proven the same
way as the globe). Brains are a toggle: "brains off" must give EXACTLY today's sim, bit for bit (no regression).

**D9 Save + rewind with brains. APPROVED.** A 10k brain table is ~4 GB, so 20 full rewind copies (~80 GB) cannot fit in
15 GB. But a brain never changes during a life; it only changes when a child is born into a slot. Recommend:
rewind snapshots keep only the brains of slots that got a NEW child since the last snapshot (~200 births/step x
100 steps x 10 KB = ~0.2 GB each), so 20 snapshots still fit. Save files store the brains of the living only
(~1-4 GB at 10k; compressed).

**D10 Seeing the brains. APPROVED.** Recommend: hue already shows diet; add a View option "colour by brain family"
(similar brains = similar colour) so we can watch brain lineages spread. Simple version first.

**D11 (Owner idea 12/10) Sim clock.** The status line shows sim time in human terms next to the step number, for
example `step 21,500 = day 5 of year 1` (1 day = 4,300 steps). Recommend building it with V5A (the baseline log
uses the same days). Spec detail to confirm: whole days, or also the time of day (the sun position).

## Jobs (after approval; local team builds, Claude proves)
- V5A baseline recorder + the long run (no brain code; log + .kin every 10,000 steps; one sim year) + D11 clock.
- V5B brain table + forward pass on CPU and GPU (i8), toggle off == today bit for bit; speed bench at the Owner
  world for ~1k / ~4.4k / ~10k -> Owner picks D2.
- V5C senses + actions wired into step 6 (MOVE) and step 8 (SPLIT); seed brains = today's behaviour (D5).
- V5D births copy + mutate brains; save/load + rewind (D9).
- V5E viewer: brain size in the New world panel, colour by brain family; then the first brain run vs the baseline.

## Proofs (must be able to fail)
1. Brains OFF == v0.4 sim bit for bit (300 steps, cpu and gpu).
2. Brains ON, mutation 0, seed brains: == brains OFF bit for bit (the wired brain IS today's creature).
3. Brains ON: GPU == CPU bit for bit (300 steps, with mutation).
4. Exact continue: save at 150, load, run 150 more == run 300 straight (with brains). Same for rewind.
5. Energy ledger error stays 0.
6. Speed at the Owner world reported for each size (before D2 is settled).

## V5D detail (12/10 5:46 AM, from measurements at the Owner world; scratch measure_brainsave*.py)

Measured (start 5, brains H64, cap 450k, ~328k alive):

| measure | value | plain English |
|---|---|---|
| whole brain table on the GPU | 4.05 GB | every slot, alive or not |
| living brains | 2.95 GB | what a save must keep |
| plain zip of living brains | 2.0 GB, 63 s | too big and slow |
| FAMILY-SORTED DIFFERENCE + zip | 0.36 GB (12%), ~45 s, round trip exact | relatives sit side by side; 93% of bytes equal the neighbour's |
| memories (hidden values) of the living | 21 MB (each fits one signed byte: -127..127) | cheap |
| slots whose weights changed per 100 steps | ~24,000 = 216 MB | one rewind snapshot's brain cost |
| PC memory | 15.1 GB total, ~6 GB free | the real limit for rewind |

D9 CORRECTION: the D9 estimate ('20 snapshots fit') missed two things: memories change EVERY step (not only at
birth), and 20 x 216 MB = 4.3 GB of RAM, more than is safely free.

V5D1 SAVE / LOAD WITH BRAINS. Brains-off saves stay format 1, byte for byte (D8). Brains-on saves = format 2: adds
the living slots' brains packed as 'family-sorted difference' (sort by the first 16 words, store each brain's byte
difference from the previous one, zip) + their memories as signed bytes. Load restores them exactly. Proof
(Qwen3.8 writes it): save at 150, load, run 150 more == 300 straight, brains + memories included, GPU and CPU.
Cost: a full-world brain save takes ~45-60 s ('saving...' shows) and ~0.4 GB on disk.

V5D2 REWIND WITH BRAINS. Each snapshot keeps the memories (21 MB) and an UNDO list: the old brain of every slot a
child overwrites, read on the GPU just before the overwrite (~240 brains/step = ~2 MB/step, cheap). Rewinding plays
the undo lists back newest first = exact. No full copy of the table is ever needed. Depth is limited by a memory
budget (oldest snapshot dropped when over budget); small test worlds still keep all 20.

V5D3 RECORDER. Final-step save; brain columns in the log: share of creatures whose brain says 'split' (out2 > 0),
mean push size, mean distance moved per step; --resume works with brains.

V5D2a BRAIN ROWS BY SLOT (spec v0.5 V5D2, stage a; FLIP-THE-ORDER TRIAL: Qwen4 codes from this spec, Qwen3.8 proves it).
Why: rewind with brains (V5D2) keeps an UNDO list: the OLD brain of every slot a newborn child takes over, read just
before the overwrite (~240 rows per step). get_rows() reads the WHOLE table piece by piece (fine for a save, far too
slow every step). V5D2a adds fast row access by slot to brain.py. No world or viewer change in this stage.

New in gpu/brain.py (keep everything that exists unchanged):
A. GpuBrains.listed_children(count) -> np.int64 array of the first `count` CHILD slots in the LIST buffer.
   LIST holds uint32 pairs (child, parent), pair k at words 2k and 2k+1 (written by copy_mutate or by the world's birth
   kernel). count 0 -> empty array (read nothing).
B. GpuBrains.get_rows_fast(slots) -> (W, HS): the brains (uint32, shape (n, BW)) and memories (int32, shape (n, H)) of
   the listed slots, in the order given. Must equal get_rows(slots) EXACTLY. Method: one command encoder with one
   copy_buffer_to_buffer per slot (its W row from the right block: block = slot // per, row = slot % per, offset
   row*BW*4, size BW*4; its HS row from HSb at slot*H*4, size H*4) into two staging buffers (usage COPY_DST|COPY_SRC),
   submit once, then read each staging buffer once. Empty slots -> two empty arrays with the right shapes.
C. CpuBrains.get_rows_fast(slots) -> same as CpuBrains.get_rows(slots).
D. put_rows(slots, W, HS) on BOTH classes: write the listed slots' brains and memories; EVERY OTHER slot keeps what it
   had (unlike load_rows, which zeroes the rest). GPU: one queue.write_buffer per slot for its W row and its HS row.
   CPU: self.W[slots] = W; self.HS[slots] = HS. Empty slots -> nothing happens.
Rules: slots may come in any order; a slot is never listed twice in one call; works across all blocks (a small `per`
forces several blocks).

Proof (Qwen3.8, gpu/test_brain_rows.py, prints BRAIN ROWS OK): GPU and CPU brains built the same way (randomize +
copy_mutate, set_state for memories), several blocks via a small per (as brain.py --selftest does), H 16:
 1 get_rows_fast == get_rows on GPU and on CPU, slots in random order incl. first/last slot of each block.
 2 listed_children(n) after gpu.copy_mutate(kids, pars) == kids; listed_children(0) is empty.
 3 the UNDO use: read old = get_rows_fast(kids) BEFORE copy_mutate; after it, put_rows(kids, old) gives back the whole
   table (get_state) exactly as before the copy_mutate. GPU and CPU.
 4 put_rows leaves every unlisted slot unchanged (W and HS), GPU and CPU; GPU table == CPU table after the same puts.
 5 empty lists: shapes (0, BW) / (0, H), nothing changed.
 6 speed: get_rows_fast of 240 slots on capacity 60000, H 64 is at least 5x faster than get_rows of the same slots.

V5D2b WORLD UNDO LOG (spec v0.5 V5D2, stage b; flip-the-order: Qwen4 codes, Qwen3.8 proves).
Both worlds (globe_gpu.py and globe_cpu.py) get an UNDO LOG of overwritten brains, off by default:
- __init__ sets self.undo = None. Anyone may set world.undo = [] to switch it on (and None to switch it off).
- In step(), when brains are on, there are births, and self.undo is not None: JUST BEFORE the children get their
  parent's brain (GPU: before self.brains.mutate_listed(births, ...); CPU: before self.brains.copy_mutate(j, i, ...)),
  read the children's OLD brains and append ONE entry for the step:
      (t, slots, W)   t = the step's t (world.t at the start of the step), slots = np.int64 array of the child slots,
                      W = their old brains, uint32 (n, BW).
  GPU: slots = self.brains.listed_children(births); W = self.brains.get_rows_fast(slots)[0].
  CPU: slots = np.asarray(j, np.int64); W = self.brains.get_rows_fast(slots)[0].
- Steps without births add nothing. Brains off: nothing ever added. The undo log never changes the simulation.
Use (stage c, the viewer): to go back to a time T, put the entries with t >= T back newest first:
  brains.put_rows(slots, W, brains.get_rows_fast(slots)[1]); weights only change at birth (D6), so the whole weight
  table is then exactly what it was at T.

V5D2c3 REWIND WITH BRAINS IN THE VIEWER (spec v0.5 V5D2, stage c3; flip: Qwen4 codes, Qwen3.8 proves; BATCH with V5D3).
FOUND 12/11: the viewer's rewind calls world.reset(), which in a brains world clears and re-randomizes EVERY brain.
A. world.reset(keep_brains=False) on BOTH worlds (globe_gpu.py, globe_cpu.py). keep_brains=True: brains (weights AND
   memories) stay exactly as they are (CPU: the same CpuBrains object); everything else resets as before. Default False
   = today's behavior, bit for bit.
B. NEW gpu/rewind.py, class Snaps(keep=20, budget=1_000_000_000) (D12 = A, 1 GB):
   - snapshot = (t, parts, field, mem, undo). take(world): brains on -> mem = world.brains.get_memories(), undo = a new
     empty list, world.undo = that list; brains off -> mem = None, undo = None (world.undo untouched).
     Append, then drop the OLDEST while len > keep, or while len > 1 and nbytes() > budget (equal = kept).
   - nbytes(): sum over snapshots of parts.nbytes + field.nbytes + mem.nbytes (if any) + for every undo entry
     (t, slots, W): slots.nbytes + W.nbytes.
   - rewind(world) -> the step t gone back to, or None (no snapshot with t < world.t; nothing changes). Target =
     the NEWEST snapshot with t < world.t. Brains on: every undo entry of the target and of every newer snapshot is
     put back NEWEST FIRST (put_rows(slots, W, get_rows_fast(slots)[1])), then reset(keep_brains=True), set_field,
     set_parts, brains.set_memories(mem); the target's undo list is emptied and becomes world.undo. Brains off:
     reset(), set_field, set_parts (as today). Both: world.t = t; snapshots newer than the target are removed.
   - clear(), len(Snaps).
C. viewer.py uses Snaps(keep=SNAP_KEEP) instead of its deque; take_snap/rewind/rebuild call it; the rest of rewind()
   (step, HISTORY, next_snap, paused, status) stays.
Proof (Qwen3.8, gpu/test_rewind_brains.py, REWIND BRAINS OK): exact rewind with brains (state == the state at the
snapshot, then replay == a straight run; the span must hold one slot overwritten twice), brains off unchanged, rewind
twice, keep, budget edges (exactly 2 sizes kept / one byte less kept 1), reset(keep_brains), nothing older -> None.

V5D3 RECORDER BRAIN COLUMNS (flip: Qwen4 codes, Qwen3.8 proves; BATCH with V5D2c3).
A. world.last_outputs() on BOTH worlds: brains on -> np.int32 array (capacity, 8), a copy of every slot's outputs from
   the last step's think (GPU: one read of brains.OUT; CPU: keep the think result of step()); brains off -> None.
   Only defined after a step.
B. baseline_run.py: brains off = every row and header EXACTLY as today (test_brains_globe compares rows with the
   recorded baseline year). Brains on: three columns appended: split_share (alive creatures with output 2 > 0, over
   alive; 0 is NOT split), push_mean (mean over alive of sqrt(o0^2 + o1^2) * brain_push / 127, squares per step),
   speed_mean (mean over alive of sqrt(vu^2 + vv^2) / 65536, velocity rows as int32); all f"{x:.5f}", no alive ->
   0.00000. --brains 0|1 (default 0) and --brain-H (default 64) for a fresh run; default --name is baseline_y1 for
   brains off, brains_y1 for brains on. run() also saves at the final step when it is not already a save step.
   --resume of a brains save continues exactly. (Baseline speed for the impact study comes from the .kin saves.)
Proof (Qwen3.8, gpu/test_recorder_brains.py, RECORDER BRAINS OK): headers, last_outputs GPU == CPU, the three values
recomputed by hand (incl. a creature with output 2 exactly 0), GPU row == CPU row, final-step save, exact resume.

DECISION D12 (Owner): rewind memory budget with brains. OWNER CHOSE A (1 GB), 12/10 5:52 AM.
  A) 1 GB  -> ~5 snapshots = rewind up to ~500 steps at the Owner world (all 20 on small worlds). RECOMMENDED: safe
     beside everything else in RAM; can be raised later in one line.
  B) 2 GB  -> ~9 snapshots = ~900 steps. Works, but risky with ~6 GB free while other programs run.
  C) no rewind with brains for now ('b' says not available); saves still work.
