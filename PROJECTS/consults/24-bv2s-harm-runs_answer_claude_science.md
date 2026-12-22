# Consult 24 answer: harm runs for the evolvable brain size study (Claude Science, 12/21)
**Read:** consults 17, 21, 23; BV2-S-design.md; bp_size.py; run-size.sh; WALK-, F5-, F5-DIAG-, BP-D4- and BP-F3-results;
the birth step in gpu/brain_v2.wgsl.
**Computed** (Claude Science kernel; script 24-size-harm-sim.py): daily counts, births and harm per guild from the F5, D4 and
walk CSVs; counts carried forward to day 16; a small birth-and-death simulation of the size gene.
**Not run:** anything on the GPU. The simulation is a planning tool, not a result.

## Short answer
**Harm 1/16. 8 runs: free and 20 % upkeep, on seeds 1, 7, 8 and 9.** About 3.3-4.5 h more GPU, after the main 20.
Drop the size-locked harm runs. Plan A is sound to launch, but fix three reading rules in the design before it starts.

## Q1. Level: 1/16
Day-16 counts if the day 2-4 trend simply goes on (a rough guide; 1/16 is interpolated by harm's share of food, 7.6 %
against 28.6 %, both pre-brain seed 1):

| guild | harm | s1 | s7 | s8 | s9 |
|---|---|---|---|---|---|
| g3 | 0 | 10,800 | 10,000 | 4,000 | 4,400 |
| g3 | 1/16 | 5,800 | 4,900 | 1,800 | 2,500 |
| g3 | 1/4 | 1,000 | 700 | 180 | 540 |
| g1 | 1/16 | 235,000 | 2,200 | 14,400 | 8,100 |
| g1 | 1/4 | 125,000 | 0 | 34 | 0 |

- 1/4: g1 is gone or nearly gone on 3 of 4 seeds and g3 is down to about 1,000 or fewer on all four. The runs would mostly
  show extinction again, with too few consumers left to read their size.
- 1/64: harm is only 2 % of food (D4), too close to no harm to be worth GPU time.
- 1/16: harm is about 8 % of food and both consumers probably last. It is below D4's own 10 % "harm matters" bar (P3), so a
  null here means "mild harm does not change it", not "harm does not matter".
- Large guilds grew on seeds where the trend is up; those figures only mean "plenty left".

## Q2. Cells and seeds: free + 20 %, four seeds
- The question the harm runs can answer is: **does the upkeep cost still push brain size the same way under harm?** That needs
  free and 20 % on the same seed. 
- Four seeds, because F6 gives no label below 3. Two seeds (4 runs, 1.7-2.3 h) would be descriptive only.
- Fixed H16 adds little. It would test whether evolving size changes survival, but near-identical F5-DIAG runs (push, gate on
  against off) already differ in day-4 g3 by -15 % to +54 % on one seed, and free sizes move by well under one step.
- 5 % is likely too weak in the slow-breeding guilds even without harm.
- Order: seed 1 free, c20; then seed 7, 8, 9. Every finished pair is usable if the queue is stopped.
- Expected size: a harm-against-no-harm change in the cost shift must be about 0.2-0.3 units to show on 4 seeds (simulation,
  2 standard errors). Smaller changes will be missed. Real runs are noisier than the simulation, which has no other
  inherited differences between creatures.

## Q3 + Q4. Plan A: no flaw that needs different runs, three reading fixes BEFORE launch
1. **The 0.5-unit "too small to matter" bar would throw away a real effect.** The design says shrink damage "largely cancels"
   in 20 % minus free. It does not fully: when a shrink costs more than the upkeep it saves, shrunken lines still lose, so
   the cost can only act by holding back growth. Simulated g3 shift (20 % minus free, no harm, 16 days):

   | damage per lost block | 0 | 5 % | 10 % | 25 % |
   |---|---|---|---|---|
   | shift, units | -0.90 | -0.40 | -0.32 | -0.28 |

   The measured damage (g1 deaths +11 %, g0 births -29 %) sits at the right-hand end. The spread between seeds is about 0.1.
   So: register **0.2 units**, same sign on 4 of 4 seeds, and expect g3, g0 and g2 shifts of about 0.3-0.4, not 1.5.
   g1 breeds about 4 times faster and should show about 1.
2. **Read on the last day that both runs still have at least 1,000 of that guild, not always day 16.** With the blind drift
   and no harm, g3 on seed 1 was halving daily by day 4; on that trend it passes below 1,000 near day 8, and seed 7 ends near
   1,600. If it is lower than 1,000 on day 4, that guild is "no test". The movement check will probably work for g0, g1 and
   g2 but not for g3 on seed 1. The rows are saved through the run, so this costs nothing. Also report generalists: pre-brain
   seed 8 was 46 % generalists by day 8 with no harm, and at 1/16 seed 1 had 23 % by day 4.
3. **More creatures above 16 in the free runs still does not prove bigger brains think better.** Every birth gets the same 56
   weight changes, spread over all active weights. A brain of 20 takes 22 % fewer hits on its original wiring than one of 16;
   a brain of 12 takes 35 % more. Bigger brains may win by being shielded from mutation. Say "bigger lines do better, cause
   open". The 20 % minus free comparison is much less affected. If free brains do grow, a follow-up with a constant rate per
   weight would separate the two.

## Registered reading for the harm runs (paste-ready)
```
BV2-S HARM (consult 24): hz 1/16, 16 days, cells free and c20, seeds 1, 7, 8, 9, from the F5 day-0 saves. Read per guild on
the last day both cells hold >= 1,000 of it; lower than that on day 4 = no test for that guild and seed.
H1 COST UNDER HARM: shift(c20) - shift(free) <= -0.2 units on 4/4 seeds -> the cost holds size down under mild harm too.
H2 HARM CHANGES IT: (c20 - free at 1/16) minus (c20 - free at 0), same seed, same day; same sign on 4/4 seeds and mean
   beyond 0.3 units -> harm changes the cost's effect. Otherwise "no change seen", not "no change". Give it per birth as
   well as per day: harm changes how fast creatures breed.
SURVIVAL is report only. SCOPE: mild harm only; no claim about 1/4.
```
Prediction (Claude Science): H1 holds for g1 (75 %); H2 shows nothing clear in g3 (75 %).

## Time
Main 20: 8.3-11.3 h at 25-34 minutes each. Harm 8: 3.3-4.5 h. **Together 11.7-15.9 h**, so the harm runs may finish the next day.

## Queue change needed
harm() in PROJECTS/run-size.sh now loops free / fixed / c20 over seeds 1 and 7. Change it to
`for s in 1 7 8 9; do for c in free c20; do one $s $c size-h$1-s$s $1; done; done` and start it with `harm 4096`.
