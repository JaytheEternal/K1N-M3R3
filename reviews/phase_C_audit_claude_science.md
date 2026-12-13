# Phase C: independent audit (Claude Science)

Recomputed from `brain_runs_log.csv`, `food_eaten.csv` and `nobrain_baseline_log.csv`. Unit of evidence = one seed (one run), not one row.
Per-run numbers: `phase_C_recomputed_per_run.csv`. Food eaten per run: `phase_C_food_eaten_per_run.csv`.

## 1. Do your P2/P3 tables match? Yes.
- Births per creature per day (mean of births/n_alive x 43 over rows after step 10,000) matches every run to 3-4 decimals.
  Arm means: S1-H64 2.873, S1-H96 3.021, S0-H64 2.959. Seed spreads: 0.769, 0.588, 0.392. All match.
- Ledger error is 0 in every row of every run (all 12 brain runs and 3 baseline runs). P3 holds.
- No die-off: the lowest population after step 10,000 is 312,726 (S1-H96 seed 3), far above half of any mean.
- Small note: "after step 10,000" means t >= 10,000 in your min-alive column but t > 10,000 elsewhere. It changes nothing.
- The food re-runs match the original runs: n_alive is identical in all 3,096 matching rows.

## 2. Food eaten per creature per day (food units, after step 10,000). Seed 3 is missing in every arm.
| arm | seed 1 | seed 2 | mean | spread |
|---|---|---|---|---|
| S0-H64 (blind) | 123.8 | 123.5 | 123.7 | 0.4 |
| S1-H64 | 117.1 | 120.7 | 118.9 | 3.6 |
| S1-H96 | 120.5 | 127.8 | 124.2 | 7.3 |

- **S1-H96 vs S1-H64:** +5.2 on average, and H96 is ahead in both seeds, but the gap is smaller than the H96 seed spread (7.3). **P2 fails on food too**, by your own rule.
- **S1 vs blind S0:** no. S1-H64 eats *less* than blind (118.9 vs 123.7), and S1-H96 ties it (124.2). Sensing the slope does not raise food intake here.
- With two seeds per arm, this is a preview, not a result.

## 3. Something the reports should flag: "births per creature per day" does not measure food won
After step 10,000 the population is in steady state: births and deaths per creature per day are almost equal in every run (e.g. 3.153 vs 3.153, 2.384 vs 2.381).
So this number is the **turnover rate**, roughly 1 / average lifespan, not foraging success. A world where creatures die young and
replace themselves fast scores *higher*. It is still a fair harm check (P3), but it is a weak stand-in for P2. Use food eaten, and also total
population (how many creatures the same sunlight supports), which is the standard measure of how well a population uses a fixed resource.

By that measure: the no-brain baseline holds about 389,800 creatures in all 3 seeds. **Every brain run holds fewer** (289k-380k).
So in this world, a brain is still a net cost.

## 4. Your founder-effect reading (judged on logic only)
The pattern you describe (each S1 seed settles on its own lasting bias by day 4, while blind controls sit near 49%) fits a founder effect:
5 founders, a huge population at once, and drift becomes weak after the expansion, so whatever lineage won early stays. Two facts support it:
the bias never moves between day 4 and day 12, and some seeds sit *below* 50% (H96 seed 1 at 41.6-42.8% on v), which means they
consistently push the *wrong* way. That last point matters: if following the slope paid off, selection should have removed an anti-slope bias over 8 days.
It did not, so **selection on slope-following looks weak or absent**. That is a finding in itself.

Explanations you have not yet ruled out:
- **A fixed push, not a response.** If a lineage always pushes +v (whatever it senses), and food slopes on that face are more often + than -,
  sign agreement moves away from 50% with no use of the sense at all. Sign agreement cannot separate "responds to the slope" from
  "always pushes one way". The blind S0 control does not rule this out, because S0 brains could have a different constant push.
- **Cube-face axes.** u and v point different ways on each of the 6 faces. Pooling agreement over faces can hide a real response (cancelling)
  or create a fake one if creatures are not spread evenly over faces.
- **Zero outputs.** "Output 0 counts as not agreeing" pulls every score a bit below 50%. That probably explains S0 sitting at 49.0-49.8%
  rather than 50%. The drift is harmless but should be stated.
- **Seeds share a world.** S1-H64 and S1-H96 rank their seeds the same way (correlation 1.00 across seeds; seed 2 is worst in both).
  Some of what looks like a lineage effect may be a world effect, from the food map or the starting spots.

A better measure: for each creature, compare push when the sense is + with push when it is - (the difference of means, or a regression slope of
output on input, per face). A constant push cancels out of this; only a real response remains.

## 5. The confound: "size-fair wiring made pushes too weak to pay"
**Not well supported by these data. It is a hypothesis, not a finding.**
- The only gain-0 runs (`impact_b1`) are *blind* (S0). They show what strong pushes do without a sense, and nothing about whether a
  sensing brain would profit from them.
- In the blind arm, stronger pushes did *not* help. Gain 0 (push ~0.21) vs gain 90 (push 0.05-0.13): births 2.89 vs 2.96, and population
  was *lower* at gain 0 (289k-339k vs 350k-380k). Across all 12 brain runs, push correlates -0.62 with population.
- Push varies a lot even at gain 90 (S0-H64 seed 2: 0.127, about the same as gain 0).
- Turning size-fair wiring off is a reasonable owner decision, but Phase D is what tests this claim. The Phase C data do not.

Side note: across the 12 brain runs, mean speed and population correlate at -0.999 (-1.000 within the 9 gain-90 runs). That is too
perfect to be biology. Speed is probably tied to crowding by how it is computed or by the movement rules. Check how `speed_mean` is defined
before reading anything into speed.

## 6. Statistics with n = 3 seeds
What can honestly be said: P3 passed in all runs; no arm differed from another by more than the run-to-run noise; P1 (>55% at day 12)
failed in 5 of 6 S1 seed-axis cells (only H96 seed 3 on v passed, at 60.1%, and the paired H96 seed 1 on v went the other way).
What cannot: any claim that the sense or the bigger brain helps or hurts.

Numbers (births per creature per day, per-seed means):
| comparison | difference | Hedges g | Welch p | paired-by-seed p |
|---|---|---|---|---|
| S1-H96 - S1-H64 | +0.148 | +0.32 | 0.66 | 0.15 |
| S1-H64 - S0-H64 | -0.086 | -0.20 | 0.78 | 0.70 |
| S1-H96 - S0-H64 | +0.062 | +0.18 | 0.80 | 0.70 |

- 95% CI for H96-H64 (Welch): -0.73 to +1.03. It is very wide.
- With 3 seeds per arm, the smallest difference you could reliably detect (80% power) is about 1.0 birth per creature per day, larger than
  any arm gap you have seen.
- **Report:** each seed's value, the mean difference with its 95% CI, and the effect size. Leave out a bare yes/no p-value.
- **Pair by seed.** H96 beat H64 in all 3 seeds (+0.09, +0.27, +0.08). The paired differences vary far less (sd 0.11) than the runs do (sd ~0.33).
  To detect a 0.15 gap: about 76 seeds per arm unpaired, about 6 seeds paired. A paired t-test or sign test on per-seed differences is the right tool.

## 7. Phase D design suggestions
1. **Seeds: at least 8 per arm, paired.** Same seed = same world and food map in every arm (you already do this; analyse it that way).
2. **Primary measure decided in advance:** food eaten per creature per day, plus population size. Births per creature-day only as a harm check.
3. **Response measure, not sign agreement:** the push difference between sense + and sense - (above), computed per face, with S0 scored the same way.
4. **More founders (e.g. 50-100) or a few founder sets per seed.** This separates "the sense helps" from "which 5 founders got lucky". It also directly tests the founder-effect reading: with many founders, per-seed biases should shrink toward a shared value if selection is acting.
5. **Add a no-brain arm to Phase D**, since it is the strongest bar today.
6. **Longer runs (2-3 years) for at least a few seeds**, to see whether biases ever move.
7. Finish all seeds of the food re-runs before reading P2.

## 8. Links to real science
- **Chemotaxis / klinotaxis.** E. coli does not feel a slope directly. It compares food now vs a moment ago and runs longer when things improve
  (run-and-tumble). Your S1 is closer to sensing a gradient across the body (tropotaxis). A biologist would measure the **chemotactic index**:
  the average drift up the gradient divided by speed. That is your "response" measure, and it is the field's standard.
- **Founder effect and genetic drift vs selection.** A tiny founding group fixes traits by chance. Selection can only override them when
  the advantage s is larger than about 1/(effective population size). Here the census population is huge, but effective size after a
  5-founder bottleneck is much smaller. Researchers would measure lineage diversity over time: how many founder lineages survive, and how fast one takes over.
- **Cost of a nervous system / expensive tissue.** Brains that cost energy and give no benefit lose to brainless ones. Your baseline result shows this.
- **Carrying capacity and resource use.** In a closed world with fixed sunlight, a better forager shows up as a larger or more stable population, or as fewer leftover resources, more than as higher per-capita intake.
- Next, a researcher would: measure the chemotactic index per lineage; track lineage frequencies; and run "common-garden" tests. A common-garden test drops evolved brains from each seed into one standard world, so the brain and the world are separated.
