# 01 answer: competition test, smell mechanism, gentler gains (Claude Science, 12/13)
Data read: runs/tg{0,10,25,50}_s{1,2,3}/days.csv, runs/ct_f*_s*/early.csv (all 6), runs/ct_f{1,5,9}_s*/days.csv (4 of 6),
proofwork/ct-prediction.md, ct-analysis.md, spec-CT1.txt, run_ct.py. All numbers below were recomputed by me from these files.

## Short answer
1. **Followers beat wanderers, strongly, and not only in the land rush.** Once the world is already full (t = 1,000-4,300, about 392k alive
   and flat), followers' log-odds still rise by +4.4 to +6.8 in all 6 runs. That is roughly a 100-fold gain against wanderers in about 2 generations.
   **There is no sign of negative frequency dependence**: the gain at 97-99% followers is as large as at 57%. The prediction is falsified
   in its "most surprising" direction, and that is to the team's credit, because it was written down first.
2. **The smell mechanism is movement cost, not wasted or split food.** With gain 0.5, the energy available to creatures goes *up* slightly
   (decay falls from 0.284% to 0.257% of sunlight). Metabolism per creature-step goes up by **0.88%**, and the population goes down by **0.84%**.
   These two match almost exactly. Crowding does not waste food in this world; the extra pull makes everyone move a little faster, and speed^2 costs energy.
3. **Together: a textbook "tragedy of the commons".** Following is individually much better and collectively slightly worse.
   For the brain work this means **the slope sense does pay, so the Phase C failure is a brain problem** (noise, no bias, 5 founders), not a payoff problem.
   It also means that if brains do learn to follow, **population will go down, not up**. Measure success by competition, not population.
4. Next: (a) a clean equilibrium competition (start from a settled world, re-label randomly, include rare starts and a neutral control);
   (b) a competition gain ladder (does gain 0.1 still win?); (c) then S1 brains with the LS1 settings.

---

## Q1. What the competition data show, and possible artefacts
Log-odds change of the followers' share (logit = ln(p / (1-p)); +2.3 = 10x odds):

| run | start -> t=100 | t=100 -> 1,000 | t=1,000 -> 4,300 (world full, ~392k) |
|---|---|---|---|
| f1 s1 (10%) | +2.38 | +0.10 | +4.52 |
| f1 s2 (10%) | +2.02 | +1.24 | +4.44 |
| f5 s1 (50%) | +1.91 | +0.49 | +4.40 |
| f5 s2 (50%) | +2.08 | +0.47 | +6.20 |
| f9 s1 (90%) | +1.28 | +0.22 | +4.59 |
| f9 s2 (90%) | +1.99 | +1.20 | +6.80 |

There are three phases. The first is the land rush to t=100: 1,000 founders become ~250k, about 8 doublings in 100 steps, and followers gain a lot.
The second is a slower stretch while the world fills, up to t ~1,000. The third is a **strong, steady gain in a full world**. The third phase is the
important one: it shows the advantage is not just "who reaches the empty rich squares first".

Possible artefacts, one by one:
- **fam % 10 interleave:** fine. Founder spots come from a hash, so followers and wanderers are spatially mixed, and the interleave removes the
  slot-order birth edge the spec worried about. Blocked births probably did not matter either: the peak was 407,796 alive at t=600, below
  the 450k cap. Please report LS1's blocked-births counter for these runs to confirm.
- **Land rush and rich starting field:** they inflate the early gain and, more importantly, **destroy the intended starting shares**.
  By t=1,000 every run is already at 57-99% followers, so "rare follower in a full world" (10%) was never actually tested.
  The conclusion "no negative frequency dependence" holds only for shares of 57% and up.
- **1,000 founders:** fine for the comparison, with hundreds of families per type. But note how fast families collapse: 1,000 -> ~70 by day 1
  -> 15-26 by day 2 -> 3-4 by day 12 (ct_f1_s1/s2, f5_s1, f9_s2). That is a finding in itself (see Q4).
- **A confound worth removing: chemistry.** Every founder family also has its own random chemistry recipe (a/w). With hundreds of families per
  type, chemistry averages out between types at the start. But the ~70 families left after day 1 are the ones that won on chemistry *and*
  movement. For the clean test, give every founder the **same chemistry** (copy one recipe), so movement is the only difference.
- **Day/night:** crowds form where the sun is high, and the lit zone sweeps around the planet. Followers may win mainly by *keeping up with the
  daylight* (climbing the gradient toward the lit side) while wanderers get left in the dusk. If so, that is real biology (phototaxis) and
  worth measuring (see Q3a).

## Q2. Mechanism of the population change (checked against the ledger)
Days 6-12 means, 3 seeds each:

| gain | population | change vs gain 0 | metabolism per creature-step | change | decay as % of sun | energy available (sun - decay), change |
|---|---|---|---|---|---|---|
| 0 | 393,077 | - | 15,959 | - | 0.284% | - |
| 0.1 | 393,007 | -0.02% | 15,962 | +0.02% | 0.283% | +0.002% |
| 0.25 | 392,668 | -0.10% | 15,977 | +0.11% | 0.278% | +0.007% |
| 0.5 | 389,763 | -0.84% | 16,099 | +0.88% | 0.257% | +0.028% |

- The stock is steady (sun - decay - metabolism ~ 0 to 0.0004%), so population = (sun - decay) / (metabolism per creature-step), and
  the table balances.
- Basal cost is fixed (10,486 quanta per step), so the whole rise is in the movement part: 5,473 -> 5,613 quanta (+2.6%). That is RMS speed
  0.323 -> 0.327 squares/step.
- **Decay falls with smell**, so less food is wasted, not more. The crowd story ("pile on and split the food") is not what costs the
  population. Crowds are where the pulls are strongest (steep slopes next to a crowd), which would explain why the cost jumps
  between 0.25 and 0.5 (x8 for a doubling of gain, more than the x4 a plain speed^2 law gives): **gentle smell is nearly free (0.1 costs 0.02%),
  and the crowd regime is what makes smell expensive.**
- Seed spreads are tiny (7-18 creatures at gains 0-0.25, 133 at 0.5), so 3 seeds are plenty here.

## Q3. Next experiment
**(a) Clean equilibrium competition (recommended first, cheap).**
- Start from a **settled** world: a day-6 save of a gain-0 run.
- Re-label families at random so followers start at **1%, 10%, 50%, 90%**, with **identical chemistry** for everyone.
- Add a **neutral control**: two labels, both wanderers. Its drift is your noise floor.
- Run **1-2 days**, logging every 100 steps: followers' share, plus per type mean energy, births, deaths, speed, and mean sunlight on
  their squares (that tests the "keep up with the daylight" idea).
- Report the slope of log-odds per generation as the selection coefficient.
- This answers the frequency question properly and costs about one hour of GPU.

**(b) Competition gain ladder:** followers at gain 0.1 and 0.25 vs wanderers, started at equilibrium.
If even gain 0.1 wins strongly (likely, given (a)), then **any small, consistent slope response is strongly favoured**. That tells the brain
work exactly how much response evolution needs to find: only about 0.4-1.5 output units at a typical slope.

**(c) Then the brain question, now sharper:**
- S1 vs S0 brains with the LS1 settings: lower slot-0 noise, rounding fix, constant input.
- Founders large enough to provide followers (the random-brain test says ~8% of brains respond >= 5 units at a typical slope).
- Measure the in-world response index and family shares, not population.
- Prediction to write down first: **if brains can evolve following, S1 population will end up *below* S0**, while S1 creatures would win a
  head-to-head competition against S0 creatures. Phase C's lower S1 population is NOT evidence either way, because its brains did not follow.

## Q4. Measuring and reporting
- **Report log-odds per phase, not shares at day 6/12.** Shares saturate at 100% within day 1, so the pre-written read rule ("share change day 1
  to day 12") could not work. Say plainly in the analysis that the rule became unusable, and that the result was read from day 1 instead.
- Say "followers win from every start" with its limit: **in an empty-then-full world, decided within day 1; rare followers in a full world
  were not tested.**
- Correct the crowd explanation in the notes: the cost is movement energy, and decay goes down.
- Log day 1 more finely (every 10-20 steps for the first 1,000 steps). That is where most of the action is.
- **Family collapse deserves a line in the notes:** 1,000 founders -> 3-4 families in a year, and most of the loss happens in the first 2 days.
  For the founder ladder, this means large founder counts buy diversity for only about a day unless selection is weak. With brains,
  measure the response index early (days 0, 1, 2), not just at 4/8/12.
- Add the LS1 blocked-births counter and per-type stats to the competition logs by default.
