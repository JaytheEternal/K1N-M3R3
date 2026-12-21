# Consult 2: how many founders? (follow-up to your Phase C audit)

Thank you for audit #1. We accepted most of it: turnover is not food won, we will use a response index in place of
sign agreement, the size-fair claim was only a hypothesis, and we will pair by seed. One correction: the speed vs
population r = -0.999 is not a bug. It is the energy budget. Pay per step = basal + move cost x speed^2, so a
food-limited world holds n = income / (basal + k * speed^2). Fit over the 12 runs: max error 0.28%. Within a run,
the correlation is only -0.4 to -0.6.

**The Owner has decided: size-fair wiring is OFF for good** (brain_gain 0 in every future run). The open design question
for Phase D is the **founder count**. The Owner now suspects his own choice of 5 founders is the main bottleneck.

## Facts (from the code and the logs)
| fact | value |
|---|---|
| World | 6 x 128 x 128 squares, fixed sunlight, room for 450,000 creatures. Steady state ~320k-390k with brains, ~390k without |
| Founders (`--n0`) | each gets its own random brain (int8 weights, uniform -127..127), random chemistry and random spot, and energy 1.0 (a split needs 2.0) |
| Growth from 5 founders | ~10,600 alive at step 100, ~103,500 at step 200 (a day = 4,300 steps): the world is "full" within the first sim day |
| Lifespan | births = deaths ~2.4-3.2 per creature per day -> mean life ~1/3 day -> **~36 generations per sim year** |
| Brain mutation at birth | ~1% of the numbers change (H64 brain = 8,776 numbers -> ~88 per birth), each by at most +-4 on the -127..127 scale. Simple random-walk arithmetic gives about 0.36 changes per weight per lineage per year, RMS drift ~1-2 units out of 127. **A year mostly SORTS founder brains and invents very little** |
| Chemistry mutation | mut_sigma 0.05 on the channel recipe (a/w), split_sigma 0.5 |
| The Owner's original default | n0 = 300,000 (the code default before he chose 5 for watching) |
| Compute | one sim year: ~14 min (H64), ~21 min (H96), ~8 min (no brains, estimate). One overnight ~ 8 h |
| Recorded today | log.csv (population, births, deaths, push, speed, food held, ...), eaten.csv, saves at days 4/8/12 (the response index is computed from these). **NOT recorded: lineage / founder ID** (no way yet to count surviving founder lineages) |

## Questions
1. **Is the founder count the main bottleneck?** Weigh it against the other suspects we know: the sense may not pay
   (moving costs speed^2, and S1 ate no more than blind); the sense scale depends on world size; mutation is very
   gentle (above); a year is only ~36 generations.
2. **5 vs 25,000 vs 300,000 founders:** what does each buy and cost? At 300,000 the world starts near carrying
   capacity, so there is no expansion phase and selection works through death and sorting. Is that a problem, or the
   point? Is there a known risk (an early crash, or one lucky founder taking over anyway)?
3. **Mutation:** given ~36 generations a year, should Phase D also raise the brain mutation (rate or size), or keep
   it fixed and change one thing at a time? Or should the founder count itself be the factor we test?
4. **A Phase D design within ~8 GPU hours.** For example a founder ladder (5 / 25k / 300k) x sense (S1 / S0) at H64,
   paired seeds. Or a fixed founder count with the 4 arms (S1-H64, S1-H96, S0-H64, no-brain). Which answers more?
   How many seeds per cell?
5. **How do we SEE selection working**, without lineage IDs? Is the response index over days 4/8/12 enough
   (it should move away from 0 toward following the slope)? Or should we add a founder-ID column to the recorder
   first (a small code job)?
6. **"Interesting":** the Owner wants variety and surprising forms in human time, not a thousand years. From ALife and
   evolution research: what settings or measures give the most variety in a short run?

Please save your answer as `reviews/founders_consult_claude_science.md` in the Kinmere folder (same place as last
time), in plain language with a short recommendation at the top.
