# BRAIN GATE: written 12/13 5:04 AM, BEFORE any Step-A or GPU run
Sources: Owner OK 12/13 4:49 AM (consult 02 order); Owner asked for a Claude Science check before running (consult 03);
this file adopts the answer reviews/03-brain-gate-plan_answer_claude_science.md. Experiment rules 1-3 apply.

## Question
Can evolving brains with the S1 food-slope sense be SELECTED toward following food, with the LS1 settings?
- Arm S1 = real slope sense.
- Arm SCR = scrambled sense (brain_senses 2): the slope SIZE is kept, but the sign is random per creature, per step,
  per axis. So the scramble carries no direction and nothing about it is inherited (a proper null).
- Both arms use identical settings otherwise. Same seed = same world and same founders.
- World (added 12/13 5:06 AM, before any GPU run; a fact, not a threshold change):
  - Owner world N128 F4 sun 6000 capacity 450,000, 10,000 founders, H64.
  - brain_gain 0 (size-fair wiring off for good).
  - CORRECTION 12/13 6:34 AM (Claude Science 05, checked by Claude in particles_globe.wgsl p_move_death + globe_cpu.py):
    the line below is WRONG. With brains on, the brain push REPLACES the smell pull (spec v0.5 D4), so taxis_gain has no
    effect in any brain world. Phase C had no smell either. No gate result changes: smell was ignored in both arms.
  - **taxis_gain 0**: the built-in smell is OFF. Phase C ran brains on top of taxis 0.5, so every creature already
    followed food and a brain could add little. Here, any following must come from the brain.
  - CAVEAT: the felt-slope sample comes from Phase C (taxis 0.5). Creatures that don't follow food may feel other slopes.
    The runner logs the in-run felt-slope percentiles at day 4 to show whether the sample was representative.

## Rule 1 - the decision each result leads to
| result (8 paired seeds, day 4) | next build |
|---|---|
| GO: delta > 0 in >= 7/8 seeds AND S1 mean response >= +1.5 units | brains work: brain-output features (field writes, bond messages, fighting, sharing, pushing) may later be built ON brains |
| REWORK-CHECK: delta > 0 in >= 7/8 seeds, S1 mean < +1.5 | gain ladder (followers at taxis 0.1 / 0.25 vs wanderers, ~10 min) to see whether a response that small pays; if not, rework the brain design |
| BORDERLINE: delta > 0 in exactly 6/8 | 4 more paired seeds (~40 min), re-read with 12 seeds; still borderline -> treat as REWORK-CHECK |
| NO-GO: delta > 0 in <= 5/8 | brain-output features would inherit the problem: Owner chooses a brain rework (inputs, output noise, push cap, mutation) or the brain-free route (chemistry, poison, environments) for now |

Each row leads to a different next build, so the run passes rule 1. In every row the next build after the gate is
still colour-by-family + the overflow guard, then poison: those do not depend on brains.

## Measures (definitions fixed now)
- **Founder response r_f** (CPU twin test, the chosen settings).
  - Copy a founder brain into a twin. Give both the same input except the slope on one axis: +s for the
    original, -s for the twin. r = (out(+s) - out(-s)) / 2 on that axis's push output.
  - 24 trials, 12 on u and 12 on v. Each trial draws a TRUE slope |d| from the felt-slope sample (below); the brain
    reads s = min(127, |d| >> sense_shift).
  - Slot 0 = the world's noise: trunc(r * noise / 127), r in -127..127. Slot 3 = const. The other axis = a random signed
    sample.
  - The brain runs 16 warm steps first.
  - Units: output units, where 127 = full push = 0.25 squares/step. Drawing the true slope makes r comparable across
    sense_shift values.
- **Felt-slope sample**: |du|, |dv| of the living creatures in the Phase C S1-H64 saves at day 4 (step 17,200), seeds 1-3.
  This is the same world, at the day the gate reads.
- **Family share** share_f(t) = living creatures of family f / all living, every quarter day (1,075 steps), days 0-4.
- **Selection differential** S(t) = sum_f share_f(t) * r_f - mean_f(r_f).
  - **S1 mean response** = sum_f share_f(4) * r_f in arm S1.
  - **delta** = S_S1(4) - S_SCR(4), per seed.
  - Also reported: the standardised S = S / sd_f(r_f).
- Supporting (not gate criteria):
  - chemotactic index = mean of v.grad / (|v| |grad|) over living creatures that are moving, on non-flat ground;
  - mean speed;
  - population;
  - families alive;
  - the share of founders >= +5 / <= -5.
- **Drift check**: 2,000 living brains per run sampled at day 4, twin-tested directly. Mean (r - r_founder of their
  family), and mean |output| (loudness).

## Step A - settings pick (CPU, before the GPU run)
- **Grid**:
  - brain_noise {127, 64, 32, 16, 0}
  - brain_const {0, 64}
  - sense_shift {10, 9, 8}
  - brain_round fixed at 1 (fixes a known defect)
  - 30 combinations; 10,000 founders of seed 1; H64; gain 0.
- **Score**: the share of founders with |r_f| >= 3 units (3 = the built-in taxis at gain 0.5 at the typical slope).
- **Limits**:
  - loudness (mean |push output| with the sense ON) <= that of today's defaults (noise 127, const 0, shift 10, round 0);
  - saturation (share of felt slopes reading 127) <= 10 %.
- **Pick**: the highest score within the limits. If two are within 1 point, prefer const 64 (usable biases for later features).
  Keep the runner-up.

## Predictions (written before running)
- **Step A**:
  - Lower noise raises the score the most. noise 0 or 16 wins.
  - shift 8 breaks the saturation limit, because the felt median ~24k is close to the cap 127<<8 = 32,512. Shift 9
    passes if fewer than 10 % of slopes are above 65k.
  - Today's settings score ~5-10 % at |r| >= 3; the winner scores >= 30 %.
- **Run**:
  - delta > 0 in 8/8 seeds;
  - S1 mean response at day 4 ~ +2 units (plausible range +0.5 to +4);
  - SCR within +-0.5;
  - chemotactic index S1 > SCR in most seeds.
  - Claude-Project's guess: GO, narrowly.

- **Owner's prediction** (12/13 5:56 AM; the runs were in progress, but no S / delta / verdict had been seen by anyone):
  "Brain-driven food finding will be the more interesting result, and will likely be the winner for our default
  research." Goal stated with it: find emergent behaviours in the brains, then the further behaviours that arise as
  world conditions are added. (A prediction about the RESEARCH DEFAULT, scored together with the gate verdict.)

## Read rule breaks
- One family holds > 50 % of a run by day 1: the share-weighted mean is then mostly one founder. Still read S, but
  report that founder's r_f, and count the seed only if the run's top family is not the same founder in both arms.
- (Clarified 12/13 5:46 AM, after 6/16 runs finished but BEFORE any S / delta / verdict was read: only the per-run drift lines
  were seen.) The drift test uses the SIGNED mean drift, mean(r - r_founder). The mean of |r - r_founder| also contains
  the twin test's own trial noise: about 1 unit even with no drift (smoke run at a quarter day: |drift| 1.05, signed
  +0.12). So it cannot test for drift. Both are reported.
- Drift check signed mean(r - r_founder) beyond +-0.5 units in S1: the founder-based S misses in-run change. Gate on the
  direct day-4 sample mean instead (S1 vs SCR, same thresholds).
- A run dies out or the ledger error is nonzero: stop and report; that seed is rerun once with the next seed number.
- Step A: nothing passes both limits. Relax loudness to +10 % and say so; never relax saturation.

## Cost (rule 2)
- Step A: minutes of CPU.
- Run: 16 runs x ~5 min = ~80 min of GPU (one overnight slot would be ~8 h), plus the CPU founder tests per seed.
- Within the cap.
