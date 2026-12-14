# 19 answer: Gate 1 spec draft review (Claude Science, 12/14)
Read: inbox 19, proofwork/spec-G1-DRAFT.txt. Physics facts from my earlier code reading (noise 0.1 per axis, velocity damping 0.9,
smell push ~384/65536 sq/step at a typical slope, ~4 creatures/square at N128). Advice only.

## 0. Two things to fix before anything else
1. **World size.** The draft says **N 320 (default)**. The Owner world, and every number we have calibrated (density ~4 per square,
   smell crowds, slopes), is **N 128**. At N 320 there are 614k squares, so 300k creatures is ~0.5 per square. Written chemicals become
   sparse and patchy, which makes a **false negative** likely, and runs are ~6x slower. Use **N 128** (capacity 450k, sun 6000), unless
   N 320 is a deliberate choice; if it is, recalibrate everything.
2. **The B-only arm is not a real negative control.** Nothing ever puts energy into ch2 in B-only (sun -> ch0, death and dead trees -> ch1,
   fruit -> ch0, initial field ch0 only). So the ch2 slope is exactly 0, the push is exactly 0, and **B-only at any k is bit-identical to k 0**.
   It is a free *code* check (Gate 0 territory), not a control for *measurement* artefacts: identical runs give identical measures by construction.
   - **What is missing is a "push without information" control:** A+B (and A-only) at k_mid with the **chemistry sense scrambled** (random sign
     per creature per step, the same trick as brain_senses 2). That keeps push size, speed, movement cost and crowd churn, and removes direction.
     It is the control that catches the biggest false positive (Section 1, item 1). If CH1 has no scramble flag, it is a small shader option,
     worth adding before Gate 1.

## 1. Strongest case against the draft (false PASS / false FAIL)
**False PASS:**
1. **Movement-cost artefact.** Any added push raises speed and speed^2 cost, and changes dispersal, survival and crowding, whatever
   its *direction*. B's exposure (M2), dispersal (M4) and population (M5) can move with k purely because B moves more.
   **Caught only by the scrambled-sense arm** (above).
2. **Self-trail contaminating the cross-lineage read.** A is pulled up the ch2 slope, which includes its own diffusing deposit (10% per
   neighbour per step). A's clumping (M3) can be self-trapping, not "A and B sort out". **Note: B never writes ch2, so B's response is purely
   to others' writes. B's exposure (M2-B) is the clean cross-lineage measure.** Make it the PASS clause; treat M3 as supporting.
3. **Habitat edges.** A forest/bare binary misses forest *edges*, where fruit, crowds and ch2 all change fastest. B pushed down the ch2
   slope can end up "out of forests" as a habitat effect that the binary null does not fully absorb (Q3).

**False FAIL:**
1. **N 320 density** (above).
2. **P1's yardstick is too strict.** A push is compared with the per-step noise step. But a *consistent* push accumulates through velocity
   damping (a steady drift of ~10x the push), while noise does not. The smell's push is only **~0.06x the noise step**, and it still makes
   ~50 crowds of ~200. Requiring 0.25x noise asks for ~4x the smell's push, close to k_high, so k_low/k_mid would "fail readability" even
   where they demonstrably move creatures (Q6).
3. **2 seeds** make "more than the seed-to-seed spread" a comparison against a single difference (Q5).

## 2. Q1-Q8
- **Q1 smell:** keep it OFF for all of Gate 1. The poison study and Study A are no-brain worlds with smell off too, so a smell-ON arm
  answers a question no later step asks. Skip it.
- **Q2 intake proxy:** Gate 1 is physics and needs no intake measure; population, exposure and dispersal suffice. Mean energy is a poor
  intake proxy (capped by E1, reset by splits). **For Study A, build a per-lineage-class absorbed counter per channel** (a few atomics,
  e.g. by gene-sign class) with the poison study's shader work, not now.
- **Q3 habitat null:** the within-class shuffle is good, but **stratify by forest cover in 3 classes (bare / edge / forest)** or by cover
  deciles, not 2. Also report **exposure on forest squares only** (like M3). Both are cheap.
- **Q4 no-self variant:** A-only + A+B is an acceptable substitute **because B's own read is self-free** (B writes ch3, feels ch2).
  Base the cross-lineage PASS on B's M2. Keep A-only for the self-trail flag. No shader variant needed.
- **Q5 seeds:** **3 seeds**, and require the **same sign of the k vs k 0 difference in all 3** plus an effect larger than 2x the
  within-run snapshot sd (block-bootstrap over the hourly snapshots). No-brain N128 runs are cheap. With the scramble arms the grid is
  presets {1, 2} x k {0, low, mid, high} + scramble {1, 2} at k_mid, x 3 seeds = 30 runs of 2 days.
  (B-only can be one run per k at one seed, as a code check.)
- **Q6 thresholds:**
  - Replace P1 with a **calibration check**: the realised median push at k_mid is within 0.5-2x the intended P (the smell push). The real
    test of readable is P2 against the scrambled arm.
  - Population within 10%: fine. Max crowding <= 5x: fine. Ledger 0 / no overflow: fine.
- **Q8 forest spin-up:** "cover changing < 5% per day" may never hold if a slow global cover swing remains (the prototype swung 8-35%).
  **Measure the cover trace once, then freeze a whole number of days** (at least the prototype's ~30) as a constant in the spec. Spin up
  once per seed, **save it, and load the same mature world for every arm of that seed**, so arms share an identical start and identical
  forest (forests ignore creatures).
- **Q7 false positives the later order would not catch:** the **movement-cost artefact**. Study A in the poison world will also see "force on
  vs off" differences that are partly just more movement. Carry the **scrambled-chemistry arm into Study A** too. Its gene-selection read
  vs gains-scrambled-at-birth handles *inheritance*, but not *direction vs magnitude*.

## 3. Measures and PASS, as I would set them
- **M1:** report only (realised push distributions by lineage, as calibration).
- **M2:** stratified by bare / edge / forest. **Primary = B's exposure ratio**, k vs k 0 **and k vs scrambled**.
- **M3:** report, supporting. Read it together with the A-only self-trail flag.
- **M4:** keep. Add **dispersal vs scrambled**, which isolates direction from movement.
- **M5, M6:** keep. Add mean speed by lineage (the movement-cost check).
- **Cluster life:** report only.

**PASS** (all, for some k, N 128, 3 seeds):
- **P1:** the calibration check holds.
- **P2:** B's stratified exposure is below its k 0 value **and** below the scrambled-sense arm, in 3/3 seeds, by > 2x the within-run sd.
- **P3:** safe, as drafted.
- **VOID** if the scrambled arm alone produces P2-sized exposure changes. That means the "effect" is movement, not chemistry.

On B-only as a free negative control: right that it is free, wrong that it is enough. It proves the code is silent without a source,
which Gate 0 should already cover. The control that protects the read is **scrambled direction at the same k**.
