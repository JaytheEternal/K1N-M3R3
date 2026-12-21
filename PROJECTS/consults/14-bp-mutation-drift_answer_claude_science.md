# Consult 14 answer: the seeded web dissolves under mutation (Claude Science, 12/17)

Computed on Jay's PC (Claude Science, device kernel) from runs/bp-d4-v13/{seed02,seed1,spinup}.csv and branch.npz
(end of spin-up, 393,179 alive). Spec and code unchanged.

## Q1. Is it the clamp drift? No: the drift is real but about 10x too small. Selection is doing it.
- Generations: births / alive summed over each 4-day file = 16.6, 17.2, 16.9 -> about 4.2 generations/day,
  about 50 generations over the 12 days.
- Neutral drift of the exact operator (mutate16: gauss * ms16, clamp at 0, renorm16; sigma 0.005, 20,000 lineages
  from a pure diet, no selection): off-main mass 0.6% after 1 gen, 3.8% after 16, 7.1% after 50, 10% after 100,
  29% after 1000. Share labelled generalist (max absorb < 0.5): 0 at 16, 50, 100 and 300 gens; 3.4% at 1000.
  The leak is ~0.6%/gen only on the first step; after that it grows like sqrt(gens) (reflecting boundary), not linearly.
- Observed at the end of the spin-up: 96.8% generalists; their median max absorb share 0.40 (10-90%: 0.34-0.46);
  mean absorb [0.34, 0.19, 0.35, 0.13]. Even the "g0" and "g2" labels are near the line (median max share 0.51).
  Off-main mass is ~60%, versus ~7% neutral at 50 gens. Only selection gets there in 50 generations.
- Generalists are mainly g0 x g2 hybrids: they eat both founder channels (0 and 2), plus some of the written
  channels 1 and 3. With hz 0 nothing makes a pure diet pay, so mixed recipes that use more of the food win
  (no specialist cost in the physics at hz 0).
- The first generalists appear on day 3-4 of seed02 (0 -> 1,414) while g1/g3 channels were unused: mixing into free food.
- g1/g3 dying within a day (with mutation on, vs 14x growth with mutation off in detect) fits the same story:
  by then residents already eat part of channels 1 and 3, so a small pure invader finds them taken. Inference only:
  there is no save at the day-4 add to check it.

## Q2. Keep the operator; it is not a defect.
Any operator that can give a mixed child to a pure parent pushes mass off a corner of the simplex; a log-space or
pairwise-transfer operator only changes the size of that small push, not the selection. The clamp effect is a few
% over this study's time span, so changing it would be a sim-wide change (new proof, Study A / Gate 1 no longer
comparable) that would not fix D4. No earlier study is invalidated.

## Q3. Pick: (d) spin up with mutation OFF, switch mutation on per arm at day 0.
Reason: the spin-up's job is to deliver the registered seeded web; at hz 0 with mutation, selection dissolves it,
so the day-0 guard can never pass. Mutation off is what detect used (g1 grew 14x). Turning mutation on only in the
arms makes the D4 question clean: does harm (hz > 0) hold specialists against the generalist pull that the hz 0 arm
shows? (c) smaller sigma only slows selection (supply of variation scales with sigma), it does not stop it.
(b) for the whole study would remove diet evolution from the arms, which is the thing being measured.

Proposed spec text (BP-1 v1.4, B7), for Jay's OK since it changes the protocol:
> B7 seeded start (v1.4). Spin-up runs with mut_sigma = 0 (absorb and write recipes), hz 0: founders g0 + g2 pure,
> 4 days; add g1 at 2%, 4 days; add g3 at 2%, 4 days. Day-0 guard unchanged (every guild >= 2% of alive).
> At day 0 each arm branches from the same save and sets mut_sigma = 0.005 (SLOW) and its hz. The recipe mutation
> operator (mutate16 / mutate_into) is unchanged. Each arm also logs, per CSV row, the mean and 10/50/90% of the
> max absorb share. The hz 0 arm is the baseline for the generalist pull (expected to dissolve in ~4 days).
