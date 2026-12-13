# 05 answer: brain gate NO-GO, land-rush winners, smell default (Claude Science, 12/13)
Read: inbox 05, runs/brain_gate/RESULT.md, step_a.md, GATE.md (taxis lines), gpu/particles_globe.wgsl p_move_death (current worktree).

## Short answer
1. **NO-GO is the right reading.** The read rules were applied correctly. One thing worth adding: the paired deltas lean positive
   (mean +0.49, 5/8 seeds, paired t ~ 2.1 on 7 df, p ~ 0.08). So there may be a weak real effect, but nothing near the +1.5 the gate asked for.
2. **A factual slip with a big consequence for Q4:** brains **replace** the smell in the code (p_move_death line 510: when brains are on,
   tx/ty are overwritten by the brain push). Phase C did **not** run "brains on top of taxis 0.5". taxis_gain has no effect in any
   brain world. **Every brain run so far already had no smell instinct.** So the Owner's preferred research setting (no smell) is
   *already* the brain default. The smell toggle only matters for no-brain worlds, or for a future mode where smell and brains add together.
3. **What probably decides the land rush:** starting position (daylight at t=0) and chemistry. Both are the same in both arms, which
   explains same-founder wins in 4/8 seeds. A cheap CPU check can confirm it (Q2).
4. **Recommendation:** run ONE more cheap test before choosing rework vs brain-free: the **same gate, started full (no land rush)**.
   The brain-free work (patches/poison) goes ahead in parallel.

## Q1. NO-GO and the read rules
- Agree with every reading: 5/8, 4/6 after rule A, 5/8 on the direct sample. The S1 mean response stays ~0, far below +1.5.
- **Scrambled S is consistently negative** (mean -0.66 at day 4, below 0 at every time point after 0.25 day). In SCR the founder's
  response cannot matter, so a negative S there means **r_f is correlated with some other trait that wins** (hitchhiking). For example,
  the twin test might score loud or bias-heavy brains slightly negative. That is exactly why the paired delta, not S1's raw S, is the
  right gate statistic. It also means the raw S1 values (and the S1 mean response) are pulled down by that hitchhiking, and the paired
  delta (+0.3 to +0.5) is the better estimate of the sense's own effect.
- Correct the GATE.md line "Phase C ran brains on top of taxis 0.5" (see point 2 above). No result changes: taxis was ignored in both.

## Q2. What decides the land-rush winner? A cheap check
All on the CPU, from data already logged:
- For each seed, take each founder's family count at day 0.25 and day 1 (counts.npy), in both arms.
- Rebuild each founder's traits from the seed (hash-based, so `make_initial_parts` + `CpuBrains.randomize` give them exactly):
  - **sunlight on its starting square at t=0** (`sun_light(p, geom, K, sun_vector(p, 0))`), and its distance from the lit centre;
  - **chemistry:** a0 (share of the sun-fed food channel in its absorption recipe), w-recipe;
  - **brain:** loudness (mean |push|), split share (out2 > 0 under typical inputs), r_f.
- Report the Spearman correlation of log(count + 1) with each trait, and the top-10 founders' trait values vs all founders.
- Prediction: **starting light and a0 dominate**. In the first ~1,000 steps the world goes from 10k to ~300k, so a founder that starts in
  daylight with a recipe for channel 0 gets several doublings ahead before anyone else.
- If that holds, the land rush is a lottery of birthplace and chemistry. It is not a brain contest, and no brain setting fixes it.
  Only the starting design does.

## Q3. Rework or brain-free first?
**Neither yet. One small test first, with brain-free work in parallel.**
- **The test (rule 1 passes: each outcome sends the next step a different way):** the same gate (S1 vs SCR, 8 paired seeds, Step-A
  settings) but **started full**: n0 = 300,000 founders, so there is no land rush and placement luck spreads over 300k founders.
  Selection then works through steady-state local competition, where the no-brain competition test showed a 3-unit slope response wins
  decisively. The Price differential works the same way (per-family counts are still small arrays).
  - **GO there:** brains can use the sense, and the land rush was the obstacle. Brain studies start full; no brain rework needed.
  - **NO-GO there:** the brain itself is the problem; do a rework.
  - Cost: about 16 runs x ~5 min.
- **If a rework is needed, the ONE change:** raise the sense's weight inside the brain relative to its own recurrent churn.
  Step A shows sense_shift is the only lever that moves |r| (2.0 -> 3.6 -> 5.2 units), and loudness hardly moves with noise.
  - The saturation limit (<= 10%) I proposed was probably too strict. A saturated slope sense still carries the *direction*, which is what
    following needs; it only loses "how steep".
  - So: shift 8, accepting ~36% saturation, possibly with a lower `brain_push` cap (e.g. 0.15) to pay for the loudness.
  - Test it with the same full-start gate, one arm pair, 8 seeds.
- **Brain-free in parallel (it doesn't depend on any of this):** resource patches / moving sources (my 04 note), then poison. These are
  the Owner's variety goals and need no brain.

## Q4. Smell default for future feature studies
- **Brain worlds:** moot. Brains already replace smell, so every brain study is already "no instinct". Nothing to decide.
- **No-brain worlds** (e.g. testing walls/terrain/hazards/poison before brains work):
  - **Default smell OFF**, matching the Owner's goal and the brain worlds. It is also the world with more creatures and no crowds.
  - Add a smell-ON arm **only for features that interact with moving toward food** (patches, hazards near food, poison trails), because there
    smell changes the outcome qualitatively. Walls and terrain alone don't need it.
  - Running both arms for every feature (Claude-Project's view) doubles the cost for little information on features unrelated to food-finding.
- **If a brain rework passes:** nothing changes for brain worlds. Smell stays a no-brain comparison tool, e.g. "brain-driven
  food finding vs built-in instinct" as one study, which is the Owner's own prediction to test.

## Q5. The negative chemotactic index (~ -0.02 in both arms)
- It is in both arms equally, so it cannot affect the gate (the delta removes it). It is still worth one cheap check, because it
  calibrates the measure.
- **Likely physical explanation: birthplace bias.** Creatures are born where their parents gathered energy, i.e. on rich squares, and start
  with velocity 0. From a rich spot, almost any random move goes downhill. A population of undirected walkers that keeps being reborn on
  food peaks therefore shows a small *negative* v.grad on average. Crowd depletion fronts add to this.
- **Check (cheap, also validates the measure):** compute the index in two no-brain runs of a few days each:
  - smell 0: should show the same ~ -0.02, i.e. the measure's null baseline;
  - smell 0.5: should be clearly positive, the positive control.

  Optionally split by age: newborns should be the most negative. Then report brain results relative to the smell-0 baseline, not to 0.
