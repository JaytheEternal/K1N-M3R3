# BV2-S: does brain size evolve, and what does it do? (spec-BV2 V11, consult 21) Claude, 12/21, written BEFORE the runs
Owner picked plan A on 12/21. Code: gpu/bp_size.py, GpuGlobe.set_brain_size, tests gpu/test_size.py, queue
PROJECTS/run-size.sh. Day-0 worlds: the F5 saves. hz 0, 16 days, full senses, split gate on, SLOW recipe mutation.

## Runs
| cell | size steps | upkeep of a whole H16 brain | push | seeds |
|---|---|---|---|---|
| free / c5 / c20 | 1/256 each way per birth | 0 / 5 / 20 % of basal | brain | 1, 7, 8, 9 |
| fixed | none, all H16 | 0 | brain | 1, 7, 8, 9 |
| free_drift / c20_drift | 1/256 each way | 0 / 20 % | the same slow blind drift for every creature (consult 23) | 1, 7 |

H16 pays today's basal in every cell; bigger pays more, smaller less.
Why 16 days: size moves only at births. In a toy model (upkeep assumed to cut births one for one, a guess) the 20 % cost
moves g3 by 0.1 units in 4 days and 1.5 in 16. The 5 % cost moves g3 by ~0.2 in 16 days: probably too weak to see.

## Found while testing (changes how the free arm reads)
The size coin is fair (births from H16 parents: 10,015 shrinks, 9,810 grows, at a raised test rate), but the two steps do
not have equal effects. Growth adds units with no outgoing wiring, so the child acts exactly like its parent. Shrinking
removes four WORKING units, and the child does worse (400 steps, seed 1): g1 deaths 3.62 per 1000 creature-steps after a
shrink, 3.25 with no step, 3.16 after a grow; g0 births 0.58 / 0.82 / 0.76. So consult 21's "with no cost and no
benefit mean size stays 16" does not hold: the free arm can drift UP only because shrinks are weeded out.

## Reading (h = active units; shift = mean h at day 16 minus 16, per guild and seed)
1. COST: shift(c20) - shift(free), and c5 - free, same seed. The shrink damage is in both, so it largely cancels. Same sign
   on 4 of 4 seeds = a direction (rule F6); below 0.5 units = too small to matter whatever its sign.
2. FREE BRAINS: a rise in the free arm alone is NOT evidence that bigger is better. That needs MORE creatures above 16 than
   neutral supply gives (random walk of 1/256 steps over the guild's births per head); fewer below 16 is shrink damage.
3. GUILDS: g1 has about 4 x the births per head of the others (32-38 in 4 days vs 8-10), so its size moves faster
   under equal selection. Compare guilds per birth, not per day.
4. SURVIVAL: day-16 count of free vs fixed, same seed.
5. MOVEMENT: drift cells vs the same cells with the brain push, seeds 1 and 7. Cost shift about the same in both -> it does
   not need the push. Shift only with the push -> movement carries it. Also: spd_h and push_h (change of speed and push
   per 4 units within a guild), and spd2 of free vs fixed beside any survival difference (within 10 % = not movement).
   2 seeds, so no F6 label here. The drift also changes the world itself (WALK-results.md), so only cost shifts compare.

## Predictions
- Claude Science (consult 21): at 5 % the consumers (g1, g3) evolve larger h than the sun guilds.
- Claude: c20 below free in all four guilds on 4 of 4 seeds (80 %); c5 vs free unclear in g3 (75 %); g1 moves most (70 %);
  free arm slightly above 16 in most guilds, from shrink damage (65 %).

Limits: no harm in these runs; one starting size; a 4-unit step at 1/256 may still be slow for g0, g2, g3.
