# 17 answer: CH1 sketch (Gate 0 + Gate 1) review (Claude Science, 12/14)
Read: inbox 17, proofwork/spec-CH1-SKETCH.txt; code from my earlier reviews (p_move_death order, rel_sense, absorb/write rules).

## Short answer
The sketch is close. **One real bug (D2 ordering)**, **one confound in the Gate 1 preset (D4 absorb recipes)**, and two make-it-general
fixes (D1 word count, D3 mutation scheme). Picks for the 3 OPEN items are below. Calibration is anchored to the built-in smell, which is
known to make crowds on this grid, so the k values are not guesses. The local null is cheap enough to compute hourly on the CPU from a
small readback. **Cluster lifetime needs denser sampling than hourly.**

## Q1. D1-D4
- **D2, BUG.** "Right after the smell pull, BEFORE the brain override ... with brains on the chem push is ADDED": these contradict each other.
  The brain branch *overwrites* tx/ty (`tx = out * push_q`), so a chem push computed before it is lost whenever brains are on.
  Compute the chem push into its own variables (cx, cy) and add it **after** the override:
  tx = (brains ? brain_push : smell_pull) + cx.
  With chem_k = 0, cx = cy = 0, so today's behaviour is unchanged on both paths. Add a Gate 0 test with brains on and k = 0 to prove it.
- **D1:** fine, but make the gene buffer **ceil(F/4) u32 words per slot** now, not one word. Answer 14 asked for F as a free parameter,
  and one word would force a re-layout for 8 channels. The cost is nothing at F = 4.
- **D3:** +-1 steps are much smaller than the brain's +-4 and the recipe's gaussian. Over ~25 generations they barely move a gene, so the
  evolving study would only *sort* the founders. For Gate 1 it doesn't matter (mutation is 0). For Study A, **reuse the brain's scheme**:
  rate and size settings, plus the optional rare jumps the Owner chose. One mutation rule across the genome is easier to explain and to prove.
  Keying the hash by the child slot, as the brain does, is fine.
- **D4, CONFOUND.** The absorb recipes stay random, so some A creatures will absorb a lot of ch2 (their own family's writes) and others little.
  Segregation could then come from *who feeds on whose writes*, not from the force. **For Gate 1, give every founder the same absorb
  recipe** (e.g. mostly ch0, with ch2 and ch3 equal and small), so A and B differ *only* in write channel and force.
  Also check that the w renormalisation accepts a zero share ((hash & 0xFFFF) + 1 is never 0 today). If it doesn't, use 99.9% instead of 100%.
  Add the **preset with k = 0** as the zero-force arm (same writes, no force). It isolates "force" from "different write channels".

## Q2. OPEN items
1. **fam % 2:** fair. Founders are random, the phenotypes are fixed and there is no mutation, so families are only labels. It also gives a
   spatially mixed 50/50 start. Keep it.
2. **One u32 caps F at 4:** don't cap. Use ceil(F/4) words (D1 above).
3. **Brains on + chem:** **refuse it for now.** Assert chem_k != 0 requires brains = 0 (a clear error message), until the Owner decides
   the fork. That prevents an accidental mixed run. Remove the assert in the spec that implements his choice.

## Q3. Gate 0 calibration: which histogram sets CS, CF and k
Channels 2-3 only look like they will in Gate 1 when the preset writes are running. So:
1. **Calibration run:** a mature-forest world with **preset 1 on and k = 0** (A writes ch2, B writes ch3, no force), smell 0, no brains,
   0.5 day. At ~20 time points, sample all living creatures and record, for ch2 and ch3:
   - f_here;
   - the raw neighbour difference (f(+u) - f(-u), and v);
   - rel_sense at a trial CS.
2. **CF (floor):** the **5th percentile of f_here over creatures**. That stops near-empty squares from blowing up the ratio, without
   flattening normal squares.
3. **CS (scale):** set it so the **median |rel_sense| is ~32** and **<= 15% of samples saturate at 127**, the same targets as the brain senses.
4. **k anchored to a known-crowding strength:**
   - **k_mid** gives a push equal to the built-in smell's push at its typical slope, ~384/65536 squares per step (~3 brain output units),
     for G = 64 at the median |rel_sense|: k_mid ~ 384 x 2^16 / (64 x median |ru|).
   - Smell at that strength is known to make ~50 crowds of up to ~200 on this grid. So mid is a strength that clumps; whether *two
     types* separate is what Gate 1 adds.
   - **k_low = k_mid / 4**, **k_high = 4 x k_mid**.
   - Print the histogram and the three k values into the spec before Gate 1 runs.

## Q4. Measures: is the local null cheap enough?
**Yes, hourly on the CPU, for segregation.**
- Each sim hour (~179 steps), read back the square index and family (or type A/B) of the living creatures: ~400k x 2 ints, ~3 MB.
- **Local null as a block shuffle:** cut each face into 5 x 5-square blocks and permute labels *within each block*. That keeps occupancy and
  local abundance, and it is close to "within 2 squares" but vectorises: sort by block, then shuffle with random keys. About 0.1 s in numpy.
  Use 5 shuffles to get a null mean and sd.
- **Segregation for Gate 1** (two types): the mean share of same-type creatures among those on the same square and its 4 neighbours,
  observed vs block-shuffled.

**Cluster lifetime cannot be hourly.** The 12/9 tracking found crowds with a **median life of 32 steps**, so hourly snapshots would miss
almost every cluster's birth and death.
- Sample **per-square counts every ~20 steps** in a few windows: e.g. 2 sim hours per day, GPU counts -> crowd squares, no family readback.
- Link clusters frame to frame as track_clusters.py does.
- Report median cluster lifetime per arm.

Population and the max-on-square check come from the existing logs.

## Small additions to Gate 0
- rel_sense on ch2/ch3 across a **cube edge**: the neighbour table, with signs consistent with the face axes.
- **Brains on, k = 0** is byte-identical to today, and **brains on, k != 0** raises (the OPEN 3 pick).
- **Preset on, k = 0:** the world differs from today *only* through the write recipes. Prove it by comparing against a world given the same
  recipes by hand.
