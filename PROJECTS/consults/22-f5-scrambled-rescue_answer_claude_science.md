# Consult 22 answer: why g3 survives in brain-era worlds even with scrambled senses (Claude Science, 12/19)
**Read:** consult 22, F5-results.md, cap_check.py and its log; bp_detect.add_guild / pure_diet / set_founders; bp_ladder.brain_params /
seeded_spinup / arms; globe_gpu set_parts.
**Computed** (Claude Science VM on the Owner's PC, read-only): runs/f5-s{1,7,8,9} and the pre-brain matches (bp-d4-v15 for seed 1,
bp-f4-s{7,8,9}). Daily means = rows grouped by 4,296 steps (24 x 179).
**Not opened:** spec-BV2 V5/V6 text, the wgsl lines.

## The one new fact that reframes F5: the era difference is there with NO harm, and it is about consumers
At **hz 0**, over 4 days (daily means, day 0 -> day 4):

| | pre-brain | brain era |
|---|---|---|
| **g3** | 50.2k -> 11.5 / 13.7 / 9.2 / 17.5k (s1/7/8/9) | 45.6 -> 32.2 / 33.5 / 27.5 / 29.0k |
| **g1** | 75 -> 33 / 42 / 29 / 42k | 63 -> 89 / 85 / 106 / 100k |
| **g0** | 132 -> 170 / 141 / 168 / 156k | 121 -> 105 / 104 / 116 / 107k |
| **g2** | 133 -> 165 / 168 / 174 / 158k | flat (113-123k) |

- **In pre-brain worlds, producers grow and consumers collapse even without harm.** In brain-era worlds, consumers hold or grow and producers
  shrink.
- So F5's "g3 survives at 1/4" is mostly a **harm-independent consumer advantage of the brain-era world**. Harm at 1/4 then pushes the already
  falling pre-brain g3 to extinction, and the holding brain-era g3 survives.
- **It is neither a sensing effect nor a harm-avoidance effect.** The scrambled arm fits this.

**Two more cheap readings:**
- **Births per creature per row at hz 0:** brain 0.145-0.162, pre-brain 0.175-0.184, so the brain era turns over ~15% slower.
- **n at day 0:** brain 339-360k, pre-brain 382-398k. The g3 **share** at day 0 is the same in both eras (13.5-14.1%). Fact 1's "g3 ~11% lower" is
  just the whole population being ~11% lower, not a g3 deficit. Day-0 tile structure (maj/min A and B) is similar too.

## Q1. Which causes carry it
**Ranked:**
1. **C1, motion: specifically the loss of the food-slope pull.** In the brain era the push replaces the pull for everyone (wgsl 922-925, per your
   note).
   - Producers must track the moving sun band. Consumers' food (producer leak) sits wherever producers are.
   - Losing the pull should therefore hurt **producers** more than **consumers**, which is exactly the hz-0 pattern.
   - The 18% faster motion (costs speed^2) and the ~11% lower n at equal mean energy point the same way: energy goes into motion.
2. **C2, the split gate.** It fits the ~15% slower turnover and the thinner low-energy tail (fact 2). It may tilt consumers too (fewer, sturdier
   creatures through famine dips).
   - It cannot be separated from C1 with existing columns. Pre-brain CSVs have no per-guild births or food.
3. **C3 (noise, constant, memory)** acts **only through the outputs** (push, gate). It is not a separate channel: it would explain *why* a blind
   push or gate behaves as it does, once C1 or C2 is shown to carry the effect. Defer it.
4. **C4 (spin-up world): unlikely.** Day-0 shares and tile structure match the pre-brain ones. The evolved push fields from the spin-up count under
   C1, not C4.
5. **C5/C6 (capacity, hashes, the capped boom): unlikely to carry a 4-day trajectory.** The boom settles within about an hour (Q3b). They can't be
   ruled out without the world-swap step below.

**No-GPU readings that would still help (optional):**
- Per-guild mean speed and energy at day 0 from branch.npz, brain vs pre-brain. Do producers' and consumers' energies differ between eras?
- Producer density versus light, by hour, in hz0 of both eras. If the pull loss is the cause, pre-brain producers should sit more on lit squares.

## Q2. Minimal diagnostic
**Code dials (new, both settable after load, both off = today):**
- **brain_motion 0:** keep the food-slope pull and ignore the push.
- **brain_gate 0:** split at split_q whatever output 2 says.

**Step 1 (about 8 runs, ~48 min GPU):**
- Brain-era day-0 saves of **seeds 1 and 7**, **hz 1/4, scrambled ON**. Use 2 seeds first, and add seeds 8 and 9 only if the result is ambiguous.
- Cells (motion, gate):
  - **(push, gate)** = F5's scrambled arm, reused.
  - **(pull, gate)**, **(push, split_q)**, **(pull, split_q)**: 3 new runs per seed.
  - (pull, split_q) is pre-brain rules on the brain-era world.
  - Plus **(pull, split_q) at hz 0**: 1 run per seed, to see whether the consumer collapse returns.
- **Registered reading:** g3 at day 4 as a share of day 0.
  - **Retained** if >= 12% on both seeds (F5 scrambled: 14-21%).
  - **Lost** if <= 5% on both (pre-brain: 0-0.1% on three seeds, 9.5% on seed 8).
  - Anything else: ambiguous, so add seeds 8 and 9.
- **Reading the result:**
  - (pull, split_q) **lost**: the world doesn't carry it (C4/C5 out), the brain machinery does.
  - Only (pull, gate) lost: **motion (C1)**. Only (push, split_q) lost: **gate (C2)**. Both lost: the two act together.
  - Also report consumer and producer shares at hz 0 per cell, to show the mechanism (the consumer collapse should return with the pull).

**Step 2, only if (pull, split_q) still retains (the world carries it), ~4 runs:**
- The pre-brain day-0 save (F4 branch.npz) with **fresh random brains, scrambled**, against the brain-era save with brains off.
- This needs loader support for attaching brains to a pre-brain save (new code).

## Q3. Registration wording
- **Don't claim "brains rescue g3".** Suggested ROBUST wording:
  > "In brain-era worlds g3 survived 4 days at harm 1/4 on 4/4 seeds (pre-brain: extinct or near on 3/4). The same era difference appears with
  > no harm (consumers g1 and g3 hold in brain-era worlds and collapse pre-brain), and the scrambled arm survives too. So the survival belongs to
  > the brain-era world's motion and splitting rules, not to sensing and not to harm."
- **The brain (sensing) effect, as registered:** "Full senses add 7-14% g3 intake over scrambled at 1/4 (4/4)." The g3 count difference is
  CONTINGENT.
- **Correct the capacity note.** The report's "most likely a counter reading, not refused births" is disproven by cap_check: 1,496,908 births
  were refused (seed 1, 34 steps).
  - By V5 the four spin-ups are **flagged**. Record it as a **stated deviation**: refused births during a known transient pulse right after
    add_guild g3, 4 days before day 0, with the arms themselves valid.
  - Say that the brain vs pre-brain comparison also differs in capacity (1M vs 2M) and in brain mutation during the spin-up.

## Q3b. The boom: not a ledger bug but a pent-up stock pulse. Fix the protocol before the next seeded spin-up.
- **stock3 at add g3:** 1.456-1.497e12 on all four brain seeds; **one hour later 6.8-7.5e9**, about 200x lower.
- **stock1 at add g1:** 1.487-1.577e12, falling to 7.6-12.1e9.
- Each consumer's channel piles up for 4 days with no eater. The 2% newcomers land on it, and the whole web booms through cross-feeding (g3 writes
  ch0, which feeds g0; g0 feeds g1). Then it busts.
- Pre-brain CSVs have no stock column, but their add-hour births (1.18-1.27M) show the same pulse. Your set_parts guess is unlikely to be the
  driver: add_guild injects only k x e_init_q (~5.5k creatures' worth).
- **Small real gap worth closing:** set_parts recomputes the total, so the energy check doesn't see that injection. Have add_guild assert
  total_after - total_before == k x e_init_q.
- **Cheapest confirmation (CPU or a 1-hour GPU replay):** log stock1/stock3 and the per-step ledger error through the add hour. The stock should
  fall as births rise, with error 0.
- **Does it touch F4/D4?** Yes, every seeded spin-up has the pulse. At 2M it never bound, so their validity holds. But every day-0 world went
  through a boom-bust bottleneck (lineage and spatial founder effects).
- **Fix for future spin-ups:** add each consumer once its channel holds about **10x its steady-state stock** (a few 1e10, i.e. within hours), not
  after 4 days. Run at a capacity that never binds.
- **Rerun F5?** Not needed for its conclusion, given the deviation note. Rerun at 2M with the fixed protocol only if F5 becomes a cited baseline,
  which also removes C5. Cost ~4 x (20 min spin-up + 3 x 6 min) ~ 2.5 h.

## Q4. Next step
1. **The Q2 Step-1 diagnostic** (two small dials, ~48 min GPU). Without it, more seeds (F6) only re-measure an effect nobody can attribute.
2. **The add-protocol fix** (stock-triggered add + the add_guild energy assert) before any new spin-up.
3. **Then the evolvable-size build** (consult 21).

**Science note:** if C1 holds, brain creatures lost the pull's free sun-tracking and haven't re-learned it (full senses add only 7-14%). That is a
concrete target for brain evaluation: does a brain re-acquire producer sun-tracking given time or more seeds?
