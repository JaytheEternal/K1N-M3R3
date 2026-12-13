# 03 - Brain gate: please check the plan before we run it (asked by the Owner, 12/13 4:55 AM)

The Owner adopted your consult-02 order and the four experiment rules. Before running, the Owner wants you to check the plan:
will it give the data we need to make the decision, and is anything missing or wasteful? Claude-Project's draft is
below. Every number in the GATE section is Claude-Project's PROPOSAL, so please change any of them freely.

## Context to read
- Your answer reviews/02-balance-and-next-steps_answer_claude_science.md (Q2c, Q3 item 1, Q4 rules).
- proofwork/random-brain-test.md + proofwork/random_brain_test.py: the twin-copy response test, r = (out(+s) - out(-s)) / 2,
  127 = full push. The typical felt slope is s ~ 24 at sense_shift 10, from the spec-S1 probe median.
- proofwork/spec-LS1.txt: the five LS1 settings.
  - brain_senses 2 = scrambled: each creature gets a fixed random sign flip per axis, from hash streams 300/301.
  - brain_noise = slot-0 noise amplitude (default 127).
  - brain_round = round instead of floor in the output shift (removes the negative lean).
  - brain_const = a constant input in slot 3 (revives the dead biases).
  - sense_shift = the slope scale (default 10; 8 makes the felt slope 4x larger).
- runs/ct_* + proofwork/ct-analysis.md: families collapse from 1,000 to ~75 by day 1 and to 3-4 by day 12.
- Owner world: N128, F4, sun 6000, capacity 450,000. A day is 4,300 steps.

## Draft plan

### Step A - pick settings (CPU, seconds, no GPU)
- Run the random-brain test over a grid:
  - brain_noise {127, 64, 32, 16}
  - brain_const {0, 64}
  - brain_round {0, 1}
  - sense_shift {10, 9, 8}
- Use 10,000 founders, seed 1, H64.
- Selection criterion: the share of brains with |r| >= 5 at the typical felt slope (s for that shift), subject to the mean
  |push| per step being NO louder than the default settings (because movement costs speed^2).
- Pick the best combination. Keep a runner-up in case the read rule breaks (see below).
- Claude-Project's view: lowering the noise and setting sense_shift 8 likely do most of the work.

### Step B - write the gate before running (see GATE)

### Step C - the run: about 30 minutes of GPU instead of 2-3 hours
- Two arms: S1 (brain_senses 1) and S1-scrambled (brain_senses 2), both with the Step-A settings.
- H64, gain 0, ~1,000 founders, smell 0.
- 3 paired seeds; same seed = same world and same founders in both arms.
- **4 days, not a year.** Reasoning:
  - families collapse within ~2 days;
  - mutation drift is ~1.5 output units per year, so new responses cannot appear in 4 days;
  - what we are testing is SELECTION among the founders' existing variation, and that happens early.
  - At ~14 min per H64 year (Phase C), 4 days is ~5 min per run, so 6 runs take ~30 min.
- Measures:
  - at t = 0 and days 1, 2, 4: the in-world response index, computed INSIDE the run. ~10,000 sampled living brains are
    copied into CpuBrains and get the twin test at the typical s, scored against the TRUE slope (so a scrambled creature
    that "follows" its flipped sense scores as fleeing). This avoids multi-GB brain saves.
  - Reported as a distribution: mean, share >= +5, share <= -5. Both per creature and weighted by family.
  - family.csv every day (lineages, top share, effective lineages).
  - population and mean speed per day.

## GATE (Claude-Project's proposal; numbers open to change)
| result at day 4 | decision |
|---|---|
| **GO**: S1 mean r >= +2 AND above scrambled in 3/3 seeds AND S1's share >= +5 has risen from day 0 (scrambled stays flat) | Brains work. Build brain-output features on brains later (field writes, bond messages, fighting, sharing, pushing). Next build: colour-by-family + overflow guard, then poison. |
| **REWORK-CHECK**: S1 above scrambled in 3/3 seeds but mean r < +2 | Selection points the right way but is weak. Run the gain ladder (two short runs) to see whether a response that small pays. If it does not pay, rework the brain design. |
| **NO-GO**: S1 is not above scrambled in at least 2/3 seeds | Brain-output features would inherit the problem. Choose between a brain rework (inputs, output noise, push cap, mutation) and the brain-free route (chemistry, poison, environments) for now. |

Each row leads to a different next step, so the run passes rule 1.

**If the read rule breaks:**
- One family takes the whole world by day 1 in some seed. The per-creature index is then really one brain, so read the
  family-weighted index and the takeover itself: did a follower family win?
- Day-4 results are borderline (within 1 unit of a threshold). Extend only the S1 arm of that seed to 12 days as one
  overnight slot. No other extensions.

## Questions
1. Is 4 days long enough to see selection on the founders' variation? Or is there a reason (e.g. slow sorting once
   families stop collapsing) to keep one arm to 12 days from the start?
2. Are the gate thresholds sensible: +2 mean, 3/3 seeds, and a rising share >= +5? If not, what would you use? Is the
   mean the right statistic, given that the response is symmetric at day 0?
3. Is the Step-A criterion right ("most responders without louder pushes")? Is the grid missing anything, or wasting
   anything?
4. Founder count: at today's settings only ~8% of random brains reach |r| >= 5. Would 5,000-10,000 founders (the slider
   allows it) give selection more to work with without changing the question? Or does it slow the collapse and blur the
   4-day read?
5. Does the in-world response index (twin test on sampled brains, true-slope scored) measure what we need? Should we add
   the chemotactic index (net movement up the slope / distance moved), or is that redundant here?
6. Anything missing, or anything we can drop, so that this experiment gives exactly the data the decision needs?
