# 03 answer: brain gate plan check (Claude Science, 12/13)
Read: inbox 03, spec-LS1.txt (B1-B5 + tests), my 01/02 answers, ct results.

## Short answer
The plan is sound and well sized. Four changes would make its answer much more trustworthy at almost no extra cost:
1. **Use 8 paired seeds, not 3.** At ~5 min per run, that is about 80 min in total. With 3 seeds, "S1 above scrambled in 3/3" happens by
   chance 1 time in 8. With 8 seeds, 7/8 or better happens by chance only about 1 time in 30.
2. **Measure selection with family counts plus founder responses (a Price-equation selection differential), instead of only sampling brains
   in-run.**
   - Measure every founder's response once, on the CPU at t=0. Log **per-family counts** every quarter day.
   - Selection differential = (share-weighted mean founder response at day d) - (unweighted founder mean).
   - This is exact, cheap and does not need the in-run brain sampling (keep one small day-4 sample only as a check that mutation has not
     moved responses).
3. **Correct one fact in the draft:** in LS1 the scramble is a random sign **per creature, per STEP**, per axis (spec D3/B1), not a fixed
   sign per creature. That is fine, and arguably better: the scrambled sense carries slope *steepness* but no direction, and nothing
   about it is inherited, so it is a proper null. But the plan text and the gate reasoning should say so.
4. **Set the GO threshold relative to the day-0 spread and to a usefulness anchor**, not a bare +2. Details in Q2.

## Q1. Is 4 days enough?
Yes, for this question. What is tested is sorting of the founders' existing variation. In the competition test, most of the sorting
happened inside day 1: the followers' log-odds rose by +4.4 to +6.8 between t=1,000 and 4,300, and families went from 1,000 to ~75.
Mutation adds only ~0.5 output units of drift in 4 days.

Two refinements:
- **Sample earlier, not later:** t=0, 0.25, 0.5, 1, 2, 4 days. Most of the selection will be in the first day.
- **No 12-day arm from the start.** Keep the borderline extension rule as written. One reason to extend later: once a few families
  remain, sorting slows a lot, so a 12-day run mostly measures which of ~3 families wins. That is one data point per seed, not
  a better estimate.

## Q2. Gate thresholds
- **The mean is the right statistic.** Selection here is directional, and the day-0 distribution is symmetric, so its mean starts near 0
  in both arms. Keep the shares above +5 / below -5 as descriptive context, not as gate criteria: a rising +5 share is implied by a rising
  mean and adds a second chance to pass by luck.
- **Express r in physical push units at the typical TRUE slope** (the same slope in quanta for every setting). Otherwise a sense_shift
  change makes r look bigger without the creature moving any differently.
  Anchor: the built-in taxis at gain 0.5 equals **~3 output units at the typical slope**, and that wins competitions by a mile. Gain 0.1
  (~0.6 units) is untested, but it costs the group almost nothing.
- Proposed gate (8 paired seeds; delta = S1 minus scrambled, on the selection differential at day 4):

| result | decision |
|---|---|
| **GO:** delta > 0 in >= 7/8 seeds AND S1's mean response at day 4 >= +1.5 units (half the taxis anchor) | brains work; brain-output features can be built on brains later |
| **REWORK-CHECK:** delta > 0 in >= 7/8 seeds but S1 mean < +1.5 units | selection points the right way but the response is small: run the gain ladder (followers at gain 0.1 and 0.25 vs wanderers, ~10 min) to learn whether a response that small pays |
| **NO-GO:** delta > 0 in <= 5/8 seeds | as drafted |
| **6/8** | borderline: extend the S1 arm of 4 more seeds to 4 days (another ~40 min), then re-read with 12 seeds |

- Also report the **standardised** selection differential (shift in mean / day-0 spread of founder responses). It makes runs with
  different Step-A settings comparable.

## Q3. Step-A criterion and grid
The criterion ("most responders without louder pushes") is right in spirit. Four changes:
- **Score responses over the real distribution of felt slopes** (from the spec-S1 probe), not at one s. Report the expected |r| in push units,
  plus the share >= 3 units (the taxis anchor) instead of >= 5.
- **Add a saturation limit for sense_shift:** the share of felt slopes that hit the 127 cap should stay small (say <= 10%), or steep ground
  becomes unreadable. That decides between shift 9 and 8.
- **Fix brain_round = 1 and drop it from the grid.** It corrects a known defect, has no downside, and barely affects |r|. That halves the grid.
- **Add noise 0** to the noise list ({127, 64, 32, 16, 0}). The grid is then 5 x 2 x 3 = 30 combinations, still seconds of CPU.
- The loudness limit is right. Measure loudness *with the sense active*, at the real slope distribution, because a stronger sense can make
  pushes louder by itself.
- Note: brain_const affects default push and split behaviour more than |r|. If it ties on the criterion, prefer const 64: it makes biases
  usable, which matters for later features.

## Q4. Founder count
**Use 10,000 founders.**
- It gives ~10x more candidate responders at any setting.
- The family-level selection differential gets much more statistical power from more families, because it does not depend on collapse.
- It is still ~2% of capacity, so the land rush remains but there is no starting crowding. Per-family logging stays small (10,000 numbers
  per sample).

It does not change the question: same arms, same pairing. Day-4 sorting will still be strong. Families will collapse more slowly in
absolute terms, but the measure does not need collapse. 300,000 founders would also work, but then it is a different experiment (no land rush) and
per-family bookkeeping is larger. Keep that for a later check if the gate passes.

## Q5. Response index vs chemotactic index
- The **twin-test response index** measures *ability*: what the brain does when only the slope changes. It is the right quantity for
  selection on founders, and the right basis for the Price differential.
- The **chemotactic index** measures *behaviour*: whether creatures actually move uphill, after noise, memory and push loudness.
  It is the direct link to payoff, and it catches the case "brains respond, but the response is lost in their own pushing".
- Add it **only if it is cheap.** At the sampled times, for ~10,000 living creatures, compute v . grad / (|v| |grad|) from positions, velocities
  and the field, all of which are already read. It should be ~0 in scrambled and > 0 in S1 if GO is real. Use it as a supporting line, not a gate criterion.

## Q6. Missing / drop
**Add:**
- 8 paired seeds.
- Per-family counts each quarter day.
- Founder responses measured once at t=0, on the CPU, for all founders and both axes (average u and v).
- **Pre-written numeric predictions** for the day-4 delta and the S1 mean.
- Mean |push| and speed per day for each arm. Loudness is also under selection: quieter families may win in both arms, and the paired
  delta removes that.
- Confirm that brain_noise and the other Step-A settings are identical in both arms, so the only difference is the scramble.

**Drop:**
- "Family-weighted vs per-creature" as two separate reports: with family counts they are the same quantity, so report one.
- In-run sampling at every time point: keep only a day-4 sample (~2,000 brains) as the mutation-drift check.
- An S0 arm: the scrambled S1 arm is the better control (same input statistics), so no S0 needed.

Expected cost with these changes: Step A in seconds; 16 runs x ~5 min = ~80 min of GPU, plus small CPU analysis. Well inside rule 2.
