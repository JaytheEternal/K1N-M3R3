# Consult 23 answer: the F5 diagnostic, the motion label, and why a blind push keeps consumers (Claude Science, 12/21)
**Read:** consult 23, F5-DIAG-results.md, consult 22 + answer, spec-BP1 v1.7 F6, particles_globe.wgsl p_move_death
(push replaces the taxis term; taxis_gain 0 in bp worlds).
**Computed** (Claude Science kernel, cloud, read-only copies of the 24 run CSVs: the 16 f5diag cells, F5 scr16384 and
F5 hz0 for seeds 1/7/8/9; script PROJECTS/consults/23-f5diag-cells.py). Days = rows grouped by 4,296 steps from day 0.
**Not run:** anything on the GPU.

## Q1. Label under F6: split the claim. Retention with the push is ROBUST; loss without it is CONTINGENT.
F6 defines ROBUST as "all seeds, N >= 3". Consult 22's "both seeds" was F6 for N = 2, so the honest extension to
N = 4 is "all four seeds", not "3 of 4". Read that way:

| claim (hz 1/4, scrambled) | seeds | label |
|---|---|---|
| With the push, g3 is RETAINED (>= 12%), gate on or off | 8/8 runs, 12.7-21.9% | **ROBUST** |
| Removing the gate alone does not lose g3 | 4/4 | **ROBUST** |
| Without the push, g3 is LOST (<= 5%) | gate: 3/4 (s1 9.5% ambiguous); split_q: 3/4 (s7 17.6% retained) | **CONTINGENT** |
| Push > no push, paired by seed, gate on | 4/4 | **ROBUST** (direction only) |
| Push > no push, paired by seed, split_q | 3/4 (s7 reverses: 12.7 vs 17.6) | **CONTINGENT** |

- So F5-DIAG-results' "ROBUST for motion (3/4 lost with no push)" overstates F6. Suggested wording:
  > "With the brain push, g3 kept >= 12% of its day-0 count at harm 1/4 on all 4 seeds, with or without the split
  > gate (ROBUST). Without the push it was lost on 3 of 4 seeds in each split rule (CONTINGENT: seed 1 ambiguous with
  > the gate, seed 7 retained under pre-brain rules). The split gate alone carries none of it (ROBUST). Senses
  > scrambled throughout."
- **The cleanest ROBUST result is at hz 0**, where the effect is large on every seed:
  - g3 at day 4: push 54.0-70.7% vs no push 3.1-22.2% (lower on 4/4 seeds).
  - g1 at day 4: push 83.7-104.4k vs no push 25.7-51.5k (4/4). g2: push 113-123k vs no push 172-192k (4/4).
  - **Caveat:** these two hz-0 cells differ in the gate as well as the push (push+gate vs no push+split_q). At 1/4 the
    gate alone did nothing, so the push is the likely carrier, but say "brain machinery (push, gate)" at hz 0 unless a
    no-push+gate hz-0 run is added (one run per seed, ~6 min).
- Not TYPICAL (N < 8, classes fixed for 2 seeds only).

## Q2. Mechanism: a blind push is a persistent walk, and consumers live on patchy, self-depleted food
**What the columns show** (report-only readings, all 4 seeds unless stated):
1. **Intake per head rises with the push, before any death difference.** Day-0 food per g3 at 1/4: push 7.19-7.39M,
   no push 6.68-6.74M (about +7-10%). Same at hz 0 (5.07-5.20M vs 4.76-4.79M). The channel stock (stock3) is about
   the same in both cells on day 0 (8.5-9.0e9), so the food is there; the no-push consumers reach less of it.
2. **Turnover falls with the push.** By day 3 at 1/4, g3 deaths per head per row are 0.082-0.104 with the push vs
   0.146-0.659 without (births 0.062-0.090 vs mostly 0.13-0.15). At hz 0, day-3 deaths are 0.093-0.102 vs 0.187-0.254.
   Longer-lived consumers, not more births, carry the retention.
3. **Producers pay for it.** g0/g2 are lower with the push at hz 0 (g2 113-123k vs 172-192k), as consult 22 already saw
   across eras. Motion helps the guilds that eat what others leak and costs the guilds that eat light.

**Most likely mechanism (my ranking):**
1. **Persistent motion beats self-depletion (search, not sensing).** Consumers eat channel food that they also deplete
   where they stand; their kin crowd the same squares. With taxis 0, "no push" is velocity decay plus noise: a
   diffusive walk that keeps revisiting the squares it already emptied (net displacement grows like sqrt(t)). A brain
   output with a constant input (row 3), recurrence and memory, and inherited weights gives each creature a push that
   is correlated over time even when its informative senses are noise: a persistent (ballistic-ish) walk that keeps
   reaching new, unemptied squares and spreads kin out. That fits (1) higher intake with equal stock and (2) lower
   death rates. For light-eaters, light is not depleted by standing still, so motion is mostly a speed^2 cost: (3).
2. **Plain speed / mixing without persistence.** A faster but uncorrelated walk also covers more ground. Less likely
   to be the whole story, but not ruled out by these columns.
3. **Something left in the brain despite scrambling** (e.g. memory carrying a creature's own past intake). Unlikely
   to matter: the scrambled donor changes every step, so memory only integrates noise; but it is the reason test 1
   below uses no brain at all.

**Cheapest test (GPU, ~50 min, after the Rattle compile; small dial, light coding):** replace the brain push, brains
still on for splitting, with:
- **(A) PERSISTENT:** a fixed random heading per creature (drawn at birth from a hash of slot and birth step), with
  the push magnitude set to the brain push's measured mean |push| at day 0.
- **(B) MATCHED NOISE:** a fresh random direction every step, same magnitude (same speed^2 cost, no persistence).
- Seeds 1 and 7, hz 0 and 1/4, gate on, 4 days = 8 runs. hz 0 is the sharper probe (54-71% vs 3-22%).
- **Registered reading:** (A) RETAINED and (B) LOST -> persistence (search) carries it. Both RETAINED -> speed/mixing.
  Neither -> something brain-specific (then test memory off).
- **Add report columns (no effect on the sim):** per-guild mean |v| and the mean number of same-guild creatures on a
  creature's square (crowd layer 35), per row. These show directly whether the push spreads consumers out.
- **No-GPU check first (optional, ~minutes, CPU on the day-0 saves):** from branch.npz, run the brain forward a few
  hundred steps on the CPU answer key with scrambled rows and measure the autocorrelation time of each creature's push
  direction. If it is far longer than the noise's (a few steps), mechanism 1 is plausible before any GPU time.

## Q3. Next step before the evolvable-size study
1. **Register the Q1 labels** (wording above) in spec-BV2 / F5-DIAG-results. Owner's OK.
2. **The add-protocol fix from consult 22 Q3b** (stock-triggered add_guild + the energy-injection assert). Needed
   before ANY new seeded spin-up, and the size study needs one. CPU/code only, can be done while the PC is busy.
3. **The persistence test above** (~50 min GPU). Reason to do it before size: size will change speed and its cost
   (V11 upkeep, and any size-speed link), so if consumer survival rides on motion, the size study cannot tell a size
   effect from a motion effect unless the motion mechanism is known.
4. **Then BV2-S, evolvable size** (consult 21, V11 built in and off).

**Science note:** this turns the F5 story around. The consumer advantage of the brain era is not "brains find food";
it is "anything that moves persistently finds patchy food". That is a real ecological effect (foraging theory:
persistent walks beat diffusion on depletable patches), and it gives brains a clear bar to clear: full senses must
beat a persistent blind walk, not just a scrambled brain. Their +7-14% intake over scrambled is the size of the
sensing gain to beat.
