# Oracle trial: do waste eaters hold when nobody else can take their food?

Oracle (github.com/teamsylas-local/Oracle) is the local team's toy world: whole-number energy, a square grid,
four kinds that each eat exactly one food (g0 -> g1 -> g2 -> g3 -> g0). It is not Kinmere and can't prove
anything about Kinmere. No mutation, no harm, no mixed eaters.

## Why this question
In Kinmere the waste eaters g1 and g3 shrink while mixed eaters take over: without harm, g3 loses 68-84% in 4 days
(PROJECTS/BP-D4-results.md). Two possible causes: the waste supply can't carry them for long, or rivals take
their food. Oracle has no rivals, so it tests the first cause alone, under the same living costs.

## Written before any run
- Paper: with e = mean energy of a creature, waste eaters should be e / (1 + 2e) of all creatures, whatever the
  sunlight. With e between 0.5 and 1.0 that is 25-33%.
- "Holds" = at step 17,200 (4 Kinmere days of 4,300 steps) and step 43,000 (10 days), g1 and g3 each still have at
  least half of their count at step 4,300. Kinmere's g3 would fail this at 4 days.
- Sunlight ladder: full, 1/2, 1/4, 1/8, 1/16, 1/32 on a 39 x 39 grid. Fewer creatures live there, so a loss could come
  from dim light or from small numbers. Control: 1/4 on 78 x 78 and 1/16 on 156 x 156, the same total sunlight as
  full light on 39 x 39. Expected: shares stay the same; losses only where few creatures live.
- Seeds 1 to 8 everywhere. Start 200 of each kind.

## Running it
    python run_trial.py PATH_TO_ORACLE_EXE OUTPUT_FOLDER

## Added after two timing checks (seed 1, one day), before the full run
Both showed waste eaters gone after one day in dim light, once in a world with 2,700 other creatures. That could be the
dim light, or a start with no waste on the ground yet. Three "late" arms separate them: g0 and g2 live alone for 2,000 steps
while waste piles up, then g1 arrives (2% of the population). If g1 then holds in dim light, the start was the problem.

## Results (25 December 2026): 76 worlds, 182 reports, every energy book balanced
Per-seed counts: `results.csv`; table: `python summary.py FOLDER_WITH_RESULTS_CSV`.

| Arm | Waste eaters, share of all creatures | Held to day 10? |
|---|---|---|
| Full light, 39 x 39 | 33-35% | 8 of 8 seeds |
| 1/2 | 31-33% | 8 of 8 |
| 1/4 | 27-33% | 8 of 8 |
| 1/4 on 78 x 78 (same total light as full) | 27-31% | 8 of 8 |
| 1/8 | 26-29% | 8 of 8 |
| 1/16 | 0-28% | both kinds on 2 of 8, one kind on 5, none on 1 |
| 1/32 | 0% | gone within day 1 on 8 of 8 |
| 1/16 on 156 x 156 (same total light as full) | 0% | gone within day 1 on 8 of 8 |
| g1 arrives at step 2,000: full, 1/4 on 78 x 78, 1/16 on 156 x 156 | 19-20%, 15-16%, 14% (g1 only) | 4 of 4 each, to 4 days after arrival |

- From full to 1/8 light, the lowest g1 or g3 count at day 4 or 10 was 81% of its day-1 count (the bar was 50%).
- The paper prediction was 25-33%. Full light came out slightly above it, dimmer light at its lower end.
- 1/16 light is enough for g1 once waste lies on the ground. Starting at the same time as the sun eaters is what killed
  the waste eaters there: no waste existed yet, and they starved before it did. g3 was not tested as a late arrival.

## What it suggests for Kinmere, and what it can't
- It fits the view that rivals, not the waste supply, shrink Kinmere's waste eaters. It can't prove that: Oracle has no
  mixed eaters to add, so the takeover itself was not run, and its movement is free and its sunlight even.
- Practical: in dim or poor areas, let waste build up before waste eaters arrive, or an early death there says nothing.

## Oracle as a tool
- Good: tiny scene files, exact books, the same scene always gives the same report.
- The light build took 65 s for one day; an -O3 build took 2.3 s and gave the identical report.
- Missing for us: two foods per creature (issue 1 on its repo), sunlight that differs by place, and counts per kind over
  time (it prints them only at the end, so each day here is a separate run).
