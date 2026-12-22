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

Harm runs (Owner 12/21, consult 24), after the 20 above: hz 1/16, free and c20, seeds 1, 7, 8, 9, 16 days.

## Found while testing (changes how the free arm reads)
The size coin is fair (births from H16 parents: 10,015 shrinks, 9,810 grows, at a raised test rate), but the two steps do
not have equal effects. Growth adds units with no outgoing wiring, so the child acts exactly like its parent. Shrinking
removes four WORKING units, and the child does worse (400 steps, seed 1): g1 deaths 3.62 per 1000 creature-steps after a
shrink, 3.25 with no step, 3.16 after a grow; g0 births 0.58 / 0.82 / 0.76. So consult 21's "with no cost and no
benefit mean size stays 16" does not hold: the free arm can drift UP only because shrinks are weeded out.

## Reading (h = active units; shift = mean h minus 16, per guild and seed)
Changed before launch (consult 24, Owner OK 12/21): the 0.2 bar (was 0.5), the read day, and the wording of 2.
READ DAY: per guild and seed, the last day both compared cells hold >= 1,000 of it. Below 1,000 on day 4 = no test.
Report the generalist share too.
1. COST: shift(c20) - shift(free), and c5 - free, same seed. The shrink damage is in both but does not fully cancel: it
   already weeds out shrunken lines, so the cost mostly acts by holding back growth. Same sign on 4 of 4 seeds and at
   least 0.2 units = a direction (rule F6). Expected size: about 0.3-0.4 in g0, g2, g3 and 1 in g1 (consult 24).
2. FREE BRAINS: a rise in the free arm alone is NOT evidence that bigger is better. That needs MORE creatures above 16 than
   neutral supply gives (random walk of 1/256 steps over the guild's births per head); fewer below 16 is shrink damage.
   Even then say 'bigger lines do better, cause open': each birth makes the same 56 weight changes, so a bigger brain's old
   wiring takes fewer hits (22 % fewer at 20) and may win by being shielded, not by thinking better.
3. GUILDS: g1 has about 4 x the births per head of the others (32-38 in 4 days vs 8-10), so its size moves faster
   under equal selection. Compare guilds per birth, not per day.
4. SURVIVAL: count of free vs fixed, same seed, day 16 (report only: near-identical runs differ by up to 54 %).
5. MOVEMENT: drift cells vs the same cells with the brain push, seeds 1 and 7. Cost shift about the same in both -> it does
   not need the push. Shift only with the push -> movement carries it. Also: spd_h and push_h (change of speed and push
   per 4 units within a guild), and spd2 of free vs fixed beside any survival difference (within 10 % = not movement).
   2 seeds, so no F6 label here. The drift also changes the world itself (WALK-results.md), so only cost shifts compare.

6. DID GETTING BIGGER PAY? (Owner's question; report only) Births and deaths per head by size inside a guild (columns b, c, n),
   20 and up against 16, same run. Higher births minus deaths on 4 of 4 seeds = bigger lines do better, cause open (see 2).
   New sizes are rare and young at first, so read it from day 4 on. The end worlds are saved, so a run can go on for longer.

## Harm runs, registered reading (consult 24)
H1 COST UNDER HARM: shift(c20) - shift(free) <= -0.2 units on 4/4 seeds -> the cost holds size down under mild harm too.
H2 HARM CHANGES IT: (c20 - free at 1/16) minus (c20 - free at 0), same seed, same day; same sign on 4/4 seeds and mean
beyond 0.3 units -> harm changes the cost's effect. Otherwise 'no change seen', not 'no change'. Per birth as well as per
day. SURVIVAL is report only. SCOPE: mild harm only; no claim about 1/4.
Prediction (Claude Science): H1 holds for g1 (75 %); H2 shows nothing clear in g3 (75 %).

## Predictions (main runs)
- Owner (Jay, 12/21 9:21 PM ET, before the launch, own words): "gut call is that brain growth wont be chosen by evolution
  naturally except in rare cases, in regards to their impact during this study, I think it may have a serious observable
  impact towards the end of the runs, when the brains have had a chance to become properly wired."
  How it is judged (rules by Claude, also before the launch; main runs, seeds 1, 7, 8, 9):
  - NOT CHOSEN, EXCEPT RARELY: a case = one guild in one paid cell (c5, c20), 8 cases. Chosen = mean h at least 0.2 units
    above 16 on 4 of 4 seeds on the read day (h_ columns). HELD at 0-2 cases, FAILED at 3 or more. The free arm is reported
    beside it but does not decide, since shrink damage alone can lift it.
  - IMPACT LATE: per head, births minus deaths of sizes 20 and up minus that of size 16, same guild, free arm (b, c, n
    columns), days 13-16 against days 4-7. HELD if in at least one guild the late difference is above 0 and above the early
    one on 4 of 4 seeds; otherwise not shown. A guild and seed counts only with 100 or more creatures of 20 and up, on
    average, in both windows. Free against fixed counts at day 16 are reported beside it.
- Claude Science (consult 21): at 5 % the consumers (g1, g3) evolve larger h than the sun guilds.
- Claude: c20 below free in all four guilds on 4 of 4 seeds (80 %); c5 vs free unclear in g3 (75 %); g1 moves most (70 %);
  free arm slightly above 16 in most guilds, from shrink damage (65 %).

Limits: no harm in the main runs; one starting size; a 4-unit step at 1/256 may still be slow for g0, g2, g3.
