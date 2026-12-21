# Kinmere Phase C: independent audit pack

Kinmere is an artificial-life simulation. Creatures live on a globe of 6 x 128 x 128 squares, harvest a
food field, pay energy to live, split when they have gathered enough, and die at 0. Each creature has a small
random recurrent "brain" (H memory neurons). Brains are copied and mutated at birth; there is no learning
inside a lifetime, only selection. Every run is exactly deterministic: same seed, same result, byte for byte.

## The experiment
- Sense S0 = blind (old). **Sense S1 = the brain feels the food slope.** Input slot 1 is the food difference
  along the u axis, slot 2 the same along v (sign kept, size capped). Brain outputs 0 and 1 are a push along u and v.
- Arms (3 seeds each, one sim year = 12 days = 51,600 steps, start = 5 creatures, room for 450,000):
  S1-H64, S1-H96 (bigger brain), S0-H64 (blind control). All three ran with **size-fair wiring ON (brain_gain 90)**.
  This option scales down new random brains so every brain size starts with memory-loop gain 0.95. Without it,
  loop gain grows with size (H64 ~1.15, H96 ~1.41).
- The predictions were written BEFORE any run: `predictions_written_before_runs.txt`. That includes the amendments,
  also written before the runs.
- Our results and reading: `phase_C_results_claude.md`.

## Files
| file | what |
|---|---|
| `brain_runs_log.csv` | One row per 100 steps for 12 brain runs: the 9 Phase C runs + `impact_b1_s1..3` (S0-H64 with size-fair wiring OFF, brain_gain 0, from an earlier study; same world otherwise) |
| `nobrain_baseline_log.csv` | The same world with no brains (food-smell movement), 3 seeds |
| `food_eaten.csv` | Phase C re-runs (identical worlds, same seeds; re-run log.csv was byte-identical to the first run): food eaten per 100 steps. Only finished runs are included (6 of 9 at packing time) |

Column meanings:
- `t` = step. `births` / `deaths` = counts in the last 100 steps. `max_abs_error` = energy-ledger error (must be 0).
- `a0..a3_mean` / `_sd` = mean share of each of the 4 field channels in a creature's store (channel 0 = food).
  `w0..w3_mean` = mean inherited per-channel weights.
- `split_share` = share of alive creatures whose split output is on. `push_mean` = mean push size.
  `speed_mean` = mean speed.
- `eaten_q` = food absorbed in the row's `steps`, in quanta (**2^20 quanta = 1 food unit**).
- A day = 4,300 steps = 43 rows. Our convention: averages over rows after step 10,000 (the world has settled by then).

## What we would like from you
1. **Recompute P2 and P3 from the raw CSVs.** Births per creature per day for each run and arm mean, seed spread,
   die-off, ledger error. Do our tables match?
2. **P2 directly: food eaten per creature per day** (food units). Use `food_eaten.csv` with `n_alive`, after step
   10,000, by arm. Does S1-H96 beat S1-H64 by more than the seed spread? Does S1 beat blind S0 at all?
3. **Check our reading.** We say the sense reaches behaviour but its direction is a founder effect (5 founders).
   The basis is per-seed slope-agreement biases (41.6%..60.2%) frozen from day 4 to day 12, while the S0 control
   stays 49.0..49.8%. The agreement table comes from save files not included here, so judge the logic, not the numbers.
   Are there other explanations we missed?
4. **The confound.** Push is 0.05-0.13 at gain 90 vs about 0.21 at gain 0 (`impact_b1`). Is "size-fair wiring made
   pushes too weak for slope-following to pay" well supported by these data? The Owner has since decided to turn
   size-fair wiring off for good.
5. **Statistics with n = 3 seeds:** what can and cannot honestly be claimed, and which test or effect size you would report.
6. **Next study (Phase D: the same 3 arms at gain 0, with food eaten):** any design changes before we run it?
   For example more seeds, more founders, longer runs, or a better measure than sign agreement.
7. **Real science:** which known ideas in ecology, evolution or taxis (chemotaxis, founder effects, drift vs
   selection) does this resemble? What would a researcher in that field measure next?

Please flag anything in our reports that the data do not support. Plain language, please: the project owner is
not a coder.
