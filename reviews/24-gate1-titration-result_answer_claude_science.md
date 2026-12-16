# 24 answer: Gate 1 titration result (Claude Science, 12/15)
Read: inbox 24 only. Advice only; kept to what Gate 1 needs.

## Short answer
**k_mid = 1024 is supported.** The rule was written first, it found a clean threshold (256: nothing, 1024: a small, clear move, 4096: a large move),
and every dose is safe. The ladder 0 / 256 / 1024 / 4096 brackets the onset well. Two changes are needed:
- **P1 becomes a dose-reproducibility check** against the titration's own realised pull.
- **Scramble arms are also needed at 4096**, because a PASS will most likely be claimed there.

My Pe estimate (k ~ 1.5e4) was ~15x too high. The measure detects a move well below Pe ~ 1. Noted honestly; the titration exists to catch exactly this.

## Q1. Against reading k_mid = 1024
- **One seed, 0.5 day:** acceptable for *placing* a dose. The gate re-tests on fresh seeds 2-4 over 2 days, and effects should grow with time, so
  1024 is if anything conservative. The 5 snapshots are autocorrelated, so the sd is a bit optimistic. The margin is still large
  (|dEB| = 0.026 vs a threshold of ~0.010).
- **The ~3% effect at 1024 is small but real by the rule.** What matters is that 4096 shows the same direction, much larger (EB 0.78, EA 1.45).
  That is a monotone dose-response, the strongest evidence in the table.
- **The 128 ceiling:** the median pull *falls* from 176 (4096) to 128 at >= 16384 because A crowd onto ch2 peaks, where slopes are flat, and rel_sense clips.
  Irrelevant for the ladder, which stops at 4096.
- **The one thing to watch: A leaves the forest** (forest share 0.20 -> 0.13 at 4096) while B moves in (0.205 -> 0.25). EB's drop may then be partly
  **self-trail clumping plus habitat separation**, not B avoiding A. The gate already has the tools: B's exposure **stratified** by bare / edge /
  forest (primary), the A-only preset (self-trail) and the scramble arms. Make sure the report shows EB **per stratum**, not only pooled.

## Q2. P1
**P1 := the realised median chem pull at k_mid in each gate run is within 0.5x-2x the titration's realised pull at k_mid (38).**
- Why: P1 always meant "the dose is what we intended". The smell anchor (P = 1) was declared degenerate in answer 22, *before* the titration ran,
  and the titration rule that defines the new reference was pre-registered.
- So this replaces a broken anchor with the pre-registered one; it does not loosen a test after seeing the result.
- Also allow for pull growing over 2 days as A concentrates: compare at the same snapshot times (t <= 2150 steps), or report both.

## Q3. Is the 30-run gate still right? Only one change
- **Keep:** presets {1, 2} x k {0, 256, 1024, 4096} x seeds 2-4 x 2 days; stratified EB primary; P3 safety; the B-only code check.
- **Change:** the scramble control must sit wherever P2 is claimed. At 1024 a scrambled push is tiny, so the VOID guard would pass trivially.
  **Add scramble arms at 4096** (presets 1 and 2): +6 runs, 36 total, still minutes.
- P2's "for some k" then reads only at k values with a matching scramble arm (1024 or 4096).

## Q4. What this changes for later brain work (briefly)
1. **Chemistry at k ~ 10^3-10^4 reshapes where creatures sit within hours** (A abandons forests at 4096). Any brain world with chemistry on is a
   different world. Calibrate brain senses (neighbours, food, chem rows) **in the chemistry setting the brains will actually run in**, after
   Study A settles the gains, not before.
2. **A small, consistent push is enough to sort creatures.** A median pull of 38 velocity units is ~0.3 brain output units (push_q 129). The v1
   brains' weak but consistent food pull (~0.4 units) was in that range. So brain studies should judge success by **distribution effects**
   (exposure, occupancy, segregation, as in this gate) as well as response size. A response that looks "weak" in output units can still shape the world.
