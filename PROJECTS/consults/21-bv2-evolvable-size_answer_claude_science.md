# Consult 21 answer: evolvable brain size (Claude Science, 12/18)

Read: consults/21-bv2-evolvable-size.md, proofwork/spec-BV2.txt (Part 1, W1-W10, CS 21, V1-V10), gpu/brain.py
(layout, fair_scale, GpuBrains: 4 blocks, per-slot X/HS/OUT/LIST), gpu/globe_gpu.py 323-331 and 668-672,
gpu/particles_globe.wgsl pay step (cost = cb_q + move + SA M5 tolerance cost tc), PROJECTS/BV2-V10-evo-birth.md.
Computed on Jay's PC (Claude Science device kernel, run run_aahnwmp38vy76xc3fkt7rf9snx: bytes per slot, block limit,
V4 pool sizes, cost ladder). Check: the run gives back consult 18's I64 H32 = 4.42 GiB at 1M. Nothing in the spec,
code or saves changed. Advice only; the picks marked OWNER are science choices for Jay.

## Short answer
Evolvable size is a good idea and cheap to make room for NOW, but it should not be switched on in F5.
**Pick: option B, "build it in, keep it off for F5".** The first GPU build stores every brain at a maximum of
32 hidden units with a per-creature active size h (start 16), and wires the grow/shrink mutation and a brain upkeep
cost as dials whose zero setting is byte-identical to fixed H16. F5 runs exactly as registered (fixed H16). Evolvable
size then gets its own registered study (BV2-S) from the same brain-era day-0 saves, with a cost ladder.

## Q1 Mechanism
- **Size gene h** per creature, in steps of 4 units (brain.py packs 4 int8 per word and asserts H % 4 == 0):
  h in {4, 8, ..., 32}. Units 0..h-1 are active; the rest have all weights 0 and memory 0.
- **At birth** (after copy, before V4 draws): with p = grow16/65536 the child gets h + 4 (if h < 32); independently,
  with the same p, h - 4 (if h > 4). Default grow16 = 256 (1/256 per birth each way). SYMMETRIC on purpose: with no
  cost and no benefit there is no built-in direction, so any trend in mean h is selection, not the dial.
- **New units = Owner choice 1 / CS 13 rule**: random incoming (W_in column, W_hh from old units into the new ones,
  bias) at the founder scale; ZERO outgoing (W_out rows, W_hh from new units into old ones, self-weights). The child's
  outputs are byte-identical to the parent's at the moment of growth: growth is neutral until later mutations wire the
  new units in. (Copying an existing unit, the "gene duplication" route, is closer to biology but needs halving its
  outgoing weights, which integer rounding cannot keep exact. Not recommended.)
- **Shrinking** drops the top 4 active units and zeroes all their weights and memory (a later regrow starts fresh; no
  dormant hidden wiring).
- **Mutation (V4)**: keep the fixed 28 + 28 draws per birth; the pool becomes the ACTIVE weights only. So the rate per
  weight falls with size (run: pool 1680 at H16 -> 3728 at H32; 1.67 % -> 0.75 % of weights touched per birth). This is
  a real hidden cost of a big brain (slower fine-tuning per weight) and matches the biological pattern that mutations
  per genome per generation stay roughly constant as genomes grow. Every report gives mean h, the size histogram and
  per-weight rates.
- **Why not H64**: H64 at 1M is 9.90 GiB and breaks the 4-block limit (max 854,888 slots, run). Also H64 at today's
  wiring has loop gain 45.6 and 20 % saturated hidden units (V10 report): chaotic. Cap 32 now; raising the cap later
  is a buffer-size change only.

## Q2 Cost model
- **OWNER: amend choice 6 (no thinking cost).** An upkeep cost is the thinking cost Jay switched off on 12/14. Without
  it, only the implicit costs remain (mutation dilution, chaos at large H), which is not "bigger brains must pay".
- **Recommended form: per-step upkeep per active 4-unit block, paid with the basal cost**, like the SA M5 tolerance
  cost precedent (tc16 as a share of cb_q). Re-split so that H16 pays exactly today's basal:
  `cost = cb_q + u * (h - 16) / 4`, `u = (cb_q * bc16) >> 16`. At h = 16 every creature pays today's cost, so day-0
  economics, the V1-V10 calibration and the pre-brain BP results are untouched at founding. Smaller brains pay less
  (down to H4), bigger ones more. Integer and deterministic.
- **Size**: default "a whole H16 brain = 5 % of basal" (u = 1.25 % of basal per block): H32 pays +5 % of basal, H4
  saves 3.75 % (run, cost ladder). Anchor: vertebrate brains are commonly cited at a few percent of resting
  metabolism (humans far higher) with a roughly constant cost per neuron. Those figures are from memory, not checked
  in this consult; they set the order of magnitude, not the value.
- **OWNER: the cost is a science dial, so BV2-S runs a ladder: bc16 at 0 (free brains: does size grow from benefit
  alone?), 1x (5 %) and 4x (20 %).** The 0 arm is also the control for the dial: its expected mean h stays 16 under
  neutrality (symmetric rates); an individual lineage drifts about +-3 units (sd) over ~67 generations of a 16-day
  brain era at 1/256 per birth each way.
- Not now: a birth (development) cost. It changes the split rule and is harder to calibrate; add only if upkeep alone
  gives an odd result.

## Q3 GPU memory and buffers
- Bytes per slot at I64, O16, R8, including X/HS/OUT/LIST (run): H16 2,568 B (2.39 GiB at 1M); Hmax 32 4,744 B
  (4.42 GiB at 1M, 2,003,248 slots max in 4 blocks). So the evolvable layout costs +2.0 GiB over fixed H16 and fits
  the 16 GB card with room (V5 already budgeted 4.42 GiB).
- **Layout v2 (job a)** gets Hmax (32) in the header and one u32 word per slot for h (in the brain table, not in
  parts rows). Strides use Hmax; the think kernel loops to h for that slot, so compute scales with mean h, memory with
  Hmax. Saves carry h.
- **Job (d)** gains grow/shrink and the active-only pool. **New job (i)**: the upkeep line in the pay step
  (particles_globe.wgsl, next to tc), with a report-only total like T.tolcost.
- Zero = identical checks: grow16 0 and bc16 0 inside the Hmax-32 layout must equal a fixed-H16 run step for step;
  plus a speed check (the wider stride may slow H16 a little; report it).

## Q4 Interaction with V1-V10 and F5
- V1, V2, V9, V10 (sense bank, rows, CH v2, centred cover): independent of brain size. Unchanged.
- V1b / V10 pick H16 and CS3 at I64: still the founders' design. Note: H24-H32 were never shown to pass the W7 bars
  (seed 3: no H32 design passed), so a grown brain is not "known evolvable". That is fine for BV2-S (evolution
  decides) but is why F5 should not depend on it.
- V4: pool = active weights; identical when sizes never change.
- V5: capacity 1M holds with Hmax 32. V6 scrambled arm, V7 outputs, (5) smoke check, (6) recalibration: unaffected.
- **F5 stays as registered, at fixed H16 (grow16 0, bc16 0).** Turning size on in F5 adds a second moving part to the
  brain vs pre-brain contrast, the written predictions assume fixed H16, and the result would hang on an uncalibrated
  cost number.
- BV2-S prediction worth writing first: consumers (g1/g3, who must find ch1/ch3 food that is harm to others) evolve
  larger h than the sun-eating guilds at cost 1x. Report mean h per guild.

## Q5 Options
- A. On from the first brain-era run (F5 includes it). Fastest to "real" evolution, but confounds F5 and leans on an
  untested cost dial. Not recommended.
- **B. Build it in, off for F5, then BV2-S (PICK).** Roughly +2 GiB, one extra word per slot, one extra small job (i),
  and a few lines in (a) and (d). No second save format later.
- C. Fixed H16 now, add size later. Cheapest today, but a second layout and save version and redoing jobs (a) and (d)
  later. Not recommended: the expensive part is the layout, and it is being written now.
- D. Hmax 64. Does not fit at 1M (above) and is chaotic at today's wiring. Not now.

## Q6 First Antigravity job
**BV2-SIZE-REF (CPU answer key, numpy only)**: add per-creature size to brain_v2_ref.py behind a switch: h per brain,
grow/shrink at birth with the hash3 salts (W8 table gets two new salts), new-unit rule (random incoming, zero
outgoing), shrink zeroing, V4 draws over active weights only, plus a selftest with four checks: (1) grow16 0 = today's
ref byte-identical; (2) outputs identical right after a grow; (3) shrink then regrow leaves no old weights; (4) pool
size and draw counts per h match the formula. Small, self-contained, no GPU, testable on the PC in seconds, and the
GPU jobs copy it later. Not the WGSL upkeep line: it touches the sim core and needs GPU runs to test.
