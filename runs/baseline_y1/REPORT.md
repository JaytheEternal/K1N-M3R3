# Baseline year 1 (spec v0.5 D1) -- today's sim, NO brains

World: Owner world (N=128 globe, sun 6000, room for 450,000, start 5 creatures, seed 1, F=4). Run 12/10 ~3:50 AM,
51,600 steps = 1 sim year (1 day = 4,300 steps) in ~4 minutes (~230 steps/s, recorder included).
Log: log.csv (one row per 100 steps). Saves: saves/baseline_y1/ every 10,000 steps + the year end (51,600).
Pictures: snapshots/09_2026-12-10_baseline-year1/ (map + sphere at steps 0, 10k ... 50k, 51,600; zoom x8).

| | Value |
|---|---|
| Energy ledger error | 0 in every one of the 51,600 steps |
| Growth from 5 | 198,030 by step 100, full (~400k) by step ~300 |
| Population after step 10,000 | 385,265 - 395,555 (mean 389,820): steady, food-limited |
| Births per 100 steps (after step 10k) | ~28,900 (= deaths: ~290 per step turnover) |
| Crowd squares (>= 100 creatures) | 0 in the first day -> 31 by day 3 -> 50-68 for the rest of the year |
| Busiest square at year end | 209 creatures |

## Evolution WITHOUT brains (genes only)
| Gene (average over the living) | Step 100 | Step 10,000 | Year end |
|---|---|---|---|
| a0: how much FOOD a creature absorbs | 0.55 | 0.78 | 0.81 |
| a0 spread (sd) | 0.156 | 0.107 | 0.100 |
| w0: share of given-off energy put back as FOOD | 0.26 | 0.57 | 0.63 |

Reading (facts): selection is strong and fast even without brains: in ~2 days the population moved to "eat more
food" and became more alike (spread down a third); it then levelled off. The rise of w0 means most creatures now
give off their energy as FOOD on their own square, where they (or their nearby children) can absorb it again.
Hypothesis (untested): a kind of "feeding your own kin / storing food in the ground", and the cause of the
crowds. This is the control every brain run is compared against.
