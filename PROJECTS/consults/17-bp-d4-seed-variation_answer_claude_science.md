# Consult 17 answer: D4 seed variation, F4 replicate (Claude Science, 12/17)

Computed on Jay's PC (Claude Science, device kernel) from runs/bp-d4-v15/{hz0,hz16384}.csv and
runs/bp-f4-s{7,8,9}/{hz0,hz16384}.csv (98 rows each, ~24.5 rows/day), plus runs/bp-f4-check.json. Nothing rerun,
nothing changed. "Day d" = row round(d x 24.5). 1/4 = hz16 16384.

## Short answer
1. F4 failed as registered, so the D4 finding stays "seed 1". Do not reword the rule after seeing data. What CAN be
   registered is a separate "F4 replicate result" that splits what is ROBUST (every seed) from what is CONTINGENT
   (seed-dependent). The data support that split cleanly: all 4 seeds follow the same g3 path for 2 days, then
   diverge.
2. Seed 8 is not noise around the same outcome; it is a different day-3/4 outcome (g3 bottoms at ~4.6k near day 3,
   recovers to ~6.5k, ends 5.4k). But it is censored at day 4: "persisting at day 4" is not "stable".
3. F3 is worth doing before brain v2, but only a small version: it is the only way to say why seed 8 differs, and its
   columns double as the per-universe metrics the universe search needs (CS 04: labels are the bottleneck).
4. For the multi-universe goal, the lesson is that a seed is a universe, and claims about universes are about
   DISTRIBUTIONS of outcomes. Register now how such claims are stated (proposed F6), before more seeds run.

## Q1. What the data say, per seed (hz 0 / 1/4)
g3 count by day 0, 1, 2, 3, 4:
| seed | hz 0 | 1/4 | g3 day 4, 1/4 vs hz 0 (count) | g3 day 4 vs day 0 (hz 0 / 1/4) |
|---|---|---|---|---|
| 1 | 52.5k, 41.4k, 30.3k, 14.4k, 11.4k | 52.5k, 16.2k, 7.0k, 129, 0      | 0.000 | 22% / 0% |
| 7 | 53.3k, 42.8k, 34.1k, 24.5k, 13.7k | 53.3k, 17.9k, 11.3k, 2.7k, 67   | 0.005 | 26% / 0.13% |
| 8 | 56.9k, 45.6k, 29.5k, 19.6k, 9.2k  | 56.9k, 17.4k, 13.2k, 4.6k, 5.4k | 0.587 | 16% / 9.5% |
| 9 | 54.2k, 43.7k, 35.5k, 24.7k, 17.4k | 54.2k, 17.2k, 10.4k, 575, 0     | 0.000 | 32% / 0% |

- SHARED (deterministic-looking) part: on every seed 1/4 cuts g3 by 67-69% on day 1 (to 16-18k) and to 7-13k by day 2,
  while n drops to 211-223k on day 1 and then sits near 0.60 x hz 0. This first-two-days response is the most
  reproducible thing in BP-1 so far.
- CONTINGENT part: day 2 -> 4. Seeds 1, 7, 9 collapse (log-change of g3 per day -2.9 to -6.4 in day 3-4); seed 8 turns
  around (+0.16 in day 3-4). The last day of seed 8 runs 4.6k -> 6.6k -> 5.4k: a plateau, not a slow fade.
- Seed 8 also has the weakest baseline: its hz 0 arm loses 84% of g3 in 4 days (others 68-78%), so its F4 ratio
  (0.78) is partly a small denominator. Judged against its own day 0, seed 8 at 1/4 still kept only 9.5% of g3.
- What differs in seed 8 at 1/4 (from the columns we have): web A's consumer g1 crashes (9.0k at day 4 vs 19.5k,
  30.0k, 36.4k on seeds 7, 1, 9) and web B's g2 is smallest (94.6k last-day mean vs 103.6-111.7k). Mean absorb weight
  on ch3 in web B is the same as seeds 1 and 7 (0.126 vs 0.127; seed 9 0.098). So the diet weights do not explain it.
  A candidate (UNTESTED): with fewer g1 and g2 sharing the place, g3's per-capita food or harm exposure changes. Only
  F3 (harm and food received per guild, ch1/ch3 field stock) can test this.
- Web A's consumer share: held on seeds 1 and 9 (0.22->0.23, 0.24->0.26), halved on 7 and 8. Contingent; say so.
- Exact 95% interval for "g3 extinct by day 4 at 1/4" with 3 of 4 seeds: 0.19 to 0.99. Four seeds cannot give a
  probability; they can only show the outcome is not fixed.

Suggested wording (paste-ready; for spec BP-1 v1.7 and BP-D4-results.md, only if Jay picks it):
```
F4 REPLICATE RESULT (v1.7, after CS consult 17). hz 0 vs 1/4 on seeds 1, 7, 8, 9 (seed 1 = registered run), BP-1 v1.5
code, each seed from its own seeded spin-up, 4 days. F4 as registered FAILS (seed 8: g3 share of web B at 1/4 is
0.78 x hz 0), so the D4 finding stays "seed 1"; it is not reworded.
ROBUST (every seed): at 1/4 harm is 28-29% of food (d4.json harm ratio); mean n is 0.60 x hz 0 (0.596-0.607), lost mostly on day 1;
web B's ch3 capacity is 36-53% of hz 0; g3 falls 67-69% on day 1 and to 13-23% of day 0 by day 2.
CONTINGENT (seed-dependent, day 2-4): g3 goes extinct or near-extinct on seeds 1, 9 (0), 7 (67 left); on seed 8 it
turns around near day 3 and holds ~5-6.5k (9.5% of day 0, 0.59 x seed 8's hz 0 count). Seed 8 is censored at day 4:
persistence, not stability. Web A's consumer share holds on seeds 1 and 9 and halves on 7 and 8.
BASELINE: hz 0 loses 68-84% of g3 in 4 days on every seed (F2 guard not hit: lowest g3 share 4.3-6.7%).
WHY seed 8 differs is not measured (F3). Seed 8 also has the lowest g1 (9.0k vs 19.5-36.4k) and g2 at 1/4.
SCOPE: 4 seeds, 4 days, version B, pre-brain. 3 of 4 extinct gives an exact 95% CI of 0.19-0.99 for the extinction rate.
```

## Q2. F3 before brain v2?
Yes, in a small form, for three reasons:
- Brain v2 changes the creatures, so whatever made seed 8 different pre-brain can only be measured now. F5 will compare
  brain-era runs to this ladder; without mechanism columns, a brain-era change cannot be told apart from "a seed-8-like
  outcome happened". The pre-brain mechanism is F5's baseline.
- F3's columns (harm and food received per guild, ch1 / ch3 field stock) are exactly the per-universe metrics the
  universe search needs (docket, CS 04: "the bottleneck is labels, not the model"). Built once, they serve both.
- Runs are deterministic replays from saved branches, so report-only columns that only READ state should reproduce the
  F4 rows byte-for-byte. That is a free correctness check (as the seed-1 check did for --seed).
F3-LITE (Claude Science's pick): columns as registered in F3, plus per-guild births and deaths. Rerun only seed 8 and
one collapsing seed (9) at hz 0 and 1/4 from their saves, and extend seed 8's 1/4 arm (and its hz 0) to day 8, so
"persists" vs "slow extinction" is settled. Register before running: seed 8 "persists" if g3 >= 1,000 on every row of
day 7-8. That is 4 arms of 4 days + 2 arms of 4 more days; the code is report-only. Then brain v2.
Not worth it: F3 on all four seeds, or more ladder rungs, before brain v2. The mechanism question is one comparison
(seed 8 vs a collapsing seed).
If Jay prefers straight to brain v2: acceptable, since F3 is report-only and the saves are kept; the cost is that the
pre-brain mechanism is then measured later from the same saves, which still works as long as branch.npz files and the
v1.5 code stay reproducible. Keep them.

## Q3. What this means for the multi-universe goal
- Seed 8 is the first observed case of "same rules, same harm, different history" in Kinmere: the replay-the-tape
  situation the universe goal is about. Treat it as a result, not a nuisance.
- The useful split is LAW vs HISTORY: what every seed does (day 0-2 here) vs where seeds branch (day 2-4). Report both
  for every future study; the branching time is itself a metric (here ~day 2-3, about 8-12 generations).
- Claims about universes are claims about distributions. A rule like F4 ("every seed") tests determinism, which is the
  right test for a single-world finding but too strict as the only form once seeds are universes. Precision costs
  seeds: at a 75% outcome rate the exact 95% CI is 0.35-0.97 with 8 seeds, 0.43-0.95 with 12, 0.51-0.91 with 20,
  0.59-0.87 with 40. So outcome rates need small, cheap worlds and many seeds, which fits CS 04's plan (small worlds,
  one settings+metrics table, predict over seeds).
- Proposed rule to register NOW, before more seeds (Owner's pick):
  F6 SEEDS AS UNIVERSES: every cross-seed claim is labelled ROBUST (all seeds, N >= 3), TYPICAL (outcome rate with
  its exact 95% CI, N >= 8, outcome classes and cut-offs fixed before the runs), or CONTINGENT (seen on some seeds;
  descriptive only). Each study reports the shared phase, the branching time and the outcome classes per seed. Seeds
  for TYPICAL claims are drawn fresh (gate seeds 2-6 stay unused), and every run's settings + seed + metrics row goes
  into the one universe table (docket, CS 04).
- Do NOT reinterpret F4 as TYPICAL now: 4 seeds is below N >= 8, and the classes were not fixed before the data.

## Choices for the Owner (science; nothing changed)
A. Register the F4 replicate result block above as spec v1.7 (D4 finding stays "seed 1").
B. Next step: F3-lite (seed 8 + seed 9, seed 8 to day 8, persistence cut-off registered first), then brain v2
   [Claude Science's pick]; or straight to brain v2 (F3 later from the kept saves).
C. Register F6 (seeds as universes) now, before any more seeds run [Claude Science's pick].
