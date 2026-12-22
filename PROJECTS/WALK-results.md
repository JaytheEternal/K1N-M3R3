# Persistence test (consult 23 Q2): fixed heading vs fresh heading, Claude 12/21
Code: gpu/bp_walk.py, dial GpuGlobe.set_brain_walk, tests gpu/test_walk.py. Data: runs/walk-s{1,7}. Day-0 worlds: the F5
saves, senses scrambled, split gate on, 4 days. Written BEFORE the runs, except the push measurement.

## Day-0 brain push (first 179 steps, hz 0, scrambled)
| seed | mean push q | steady part | direction autocorrelation, lag 1 / 5 / 50 / 150 |
|---|---|---|---|
| 1 | 3496 (0.053 square/step) | 661 (0.19 q) | -0.10 / 0.025 / 0.025 / 0.025 |
| 7 | 3501 (0.053 square/step) | 696 (0.20 q) | -0.05 / 0.025 / 0.028 / 0.027 |

The scrambled brain push is NOT mostly persistent: its direction is almost fresh every step. What persists is a weak
constant drift, about a fifth of the push, that does not fade over 150 steps.

## Arms
| arm | heading | push size | status |
|---|---|---|---|
| persist | fixed per creature | q | registered arm A |
| noise | fresh every step | q | registered arm B |
| noisec | fresh every step | 4.359 q | ADDED control: same mean speed^2 (movement cost) as persist |
| drift | fixed per creature | steady part | ADDED control: only the part of the brain push that never turns |

Why noisec: consult 23 calls A and B equal in speed^2 cost, but they are not. With damping 0.9 a push that never turns
builds up 10 x its size in speed, a fresh one 2.294 x (rms), so A pays far more for moving than B at the same push size.

## Registered reading (consult 23; g3 at day 4 as % of day 0; RETAINED >= 12, LOST <= 5)
A RETAINED and B LOST -> persistence carries it. Both RETAINED -> speed / mixing. Neither -> something brain-specific.
hz 0 is read as a direction against F5 (push 54-71%, no push 3-22%), since no push can pass 12% there.

## Reading of the added controls (written before the runs; exploratory)
persist beats noisec at equal cost -> persistence, not speed. drift alone near the brain push -> the weak constant drift
is enough. persist LOST but drift RETAINED -> persistence helps only when cheap.

# RESULTS (12 runs, all valid; run 12/21 5:23-7:04 PM; PROJECTS/run-walk.sh, tables PROJECTS/walk_cells.py)
g3 at day 4 as % of day 0:

| arm | speed^2, day 1 | hz 0, s1 / s7 | hz 1/4, s1 / s7 |
|---|---|---|---|
| brain push (F5; 1/4 = scrambled arm) | 0.144 (day-0 save) | 69.1 / 70.7 | 17.3 / 15.0 |
| no push (F5-DIAG; hz 0 cell also has no gate) | not recorded | 16.9 / 22.2 | 9.5 / 0.0 |
| A persist (registered) | 0.36 | 0.0 / 0.0 | 0.0 / 0.0 |
| B noise (registered) | 0.12 | 1.2 / 8.1 | 0.5 / 0.0 |
| noisec (added) | 0.34 | 0.0 / 0.0 | not run |
| drift (added) | 0.12 | 26.0 / 55.6 | not run |

- Registered reading: neither A nor B keeps g3, so by the consult's rule "something brain-specific" is left.
- BUT A is not a fair test of persistence: at the brain's mean push size a heading that never turns costs about 2.5 x the
  brain creatures' speed^2. It kills consumers whatever the heading does (noisec, similar cost and no persistence, also 0).
- The equal-cost comparison is drift vs noise (0.115 vs 0.119): 26 vs 1.2 and 56 vs 8.1. A slow, steady heading helps
  consumers on both seeds. Drift also brings g1 to the brain world's level (141 / 145 % vs 145 / 143 %).
- Drift does not reach the brain push for g3 (26 / 56 vs 69 / 71), so persistence explains part of it, not all.
- How it helps: fewer deaths, not more food. Day-4 deaths per g3 per row: drift 0.107, noise 0.21-0.26, brain push
  0.09-0.10. Food per g3 is about the same (5.1-5.3 M). Consult 23's 'higher intake' step is not supported here.
- Extra random motion does not help: noise is no better than no push.

Limits: 2 seeds, so no F6 label. drift and noisec were added by Claude after the push measurement and before any run.
drift has no harm run. The hz 0 'no push' cell also lacks the split gate. The brain push is measured in each creature's
face axes (not turned at cube edges), so the steady part is slightly underestimated.

What the brain push has that drift lacks (guesses, not tested): its drift is INHERITED, so kin share it and selection acts on
it; its size differs between creatures; its outputs may go together with the split gate.

Cheapest next step: drift at hz 1/4, seeds 1 and 7 (cell drift_hz4 is already in bp_walk.py, ~17 min GPU).

```
arm               s  inv   g0%   g1%   g2%   g3% | g3 k at row 1, day 1..4      | food/g3 d1 d4 (M) | deaths/g3 d1 d4 | births/g3 d1 d4 | spd2 d1 | own d1
hz0 push+gate     1   0  88.0 144.8  96.1  69.1 |  44.8  43.4  38.6  34.1  32.2 |   5.30   5.18 | 0.106 0.093 | 0.103 0.090 | nan | nan
hz0 push+gate     7   0  89.0 143.0 103.6  70.7 |  47.1  44.4  41.0  37.0  33.5 |   5.36   5.20 | 0.112 0.099 | 0.110 0.095 | nan | nan
hz0 none+split_q  1   0 108.9  60.0 146.0  16.9 |  51.9  43.5  36.9  17.4   7.9 |   4.99   5.07 | 0.151 0.193 | 0.148 0.159 | nan | nan
hz0 none+split_q  7   0 132.2  44.0 158.9  22.2 |  53.6  43.4  30.7  19.3  10.5 |   5.00   5.12 | 0.154 0.187 | 0.149 0.162 | nan | nan
hz0 persist       1   0  72.1   0.0  79.0   0.0 |  13.2  17.8   3.6   0.0   0.0 |   7.81    nan | 0.647 nan | 0.547 nan | 0.358 | 1.42
hz0 persist       7   0  74.9   0.0  74.9   0.0 |  13.9  15.6   0.8   0.0   0.0 |   7.84    nan | 0.648 nan | 0.547 nan | 0.359 | 1.41
hz0 noise         1   0  93.3 109.0 138.8   1.2 |  49.5  40.2  24.8   7.3   0.5 |   5.13   5.24 | 0.152 0.261 | 0.145 0.148 | 0.119 | 2.38
hz0 noise         7   0 123.1  61.1 113.7   8.1 |  51.1  39.3  24.4  17.4   3.8 |   5.13   5.23 | 0.156 0.208 | 0.148 0.143 | 0.119 | 2.41
hz0 noisec        1   0  60.7   7.5  87.6   0.0 |  14.5  17.7   8.1   0.5   0.0 |   7.22   7.55 | 0.245 0.565 | 0.158 0.037 | 0.337 | 1.59
hz0 noisec        7   0  73.7   0.1  74.2   0.0 |  15.3  15.0   7.5   0.9   0.0 |   7.24   7.82 | 0.252 0.478 | 0.161 0.023 | 0.337 | 1.58
hz0 drift         1   0  93.3 141.1 115.8  26.0 |  50.2  47.2  39.0  25.7  12.1 |   5.16   5.09 | 0.114 0.107 | 0.114 0.076 | 0.115 | 2.37
hz0 drift         7   0  92.1 145.4 129.9  55.6 |  51.6  49.6  42.2  36.0  26.4 |   5.16   5.08 | 0.115 0.107 | 0.117 0.094 | 0.116 | 2.38
1/4 push scr      1   0  84.2  43.1  69.1  17.3 |  16.6  17.3  13.5  10.8   8.1 |   7.51   6.70 | 0.249 0.094 | 0.171 0.082 | nan | nan
1/4 push scr      7   0  83.9  46.9  72.6  15.0 |  18.0  18.3  15.9  11.8   7.1 |   7.49   6.79 | 0.242 0.100 | 0.169 0.079 | nan | nan
1/4 none+gate     1   0  57.5  74.6  88.9   9.5 |  20.2  18.2  13.5  10.7   4.4 |   6.98   6.50 | 0.229 0.169 | 0.167 0.133 | nan | nan
1/4 none+gate     7   0  94.1  37.3  88.8   0.0 |  21.9  18.3  10.8   4.7   0.0 |   7.02   6.85 | 0.227 0.673 | 0.165 0.054 | nan | nan
1/4 persist       1   0  48.9   3.7  60.3   0.0 |   5.6   4.8   0.0   0.0   0.0 |  10.66    nan | 0.894 nan | 0.575 nan | 0.356 | 1.18
1/4 persist       7   0  50.0   1.6  59.0   0.0 |   5.4   5.1   0.0   0.0   0.0 |  10.75    nan | 0.909 nan | 0.573 nan | 0.358 | 1.19
1/4 noise         1   0  75.9  51.7  92.5   0.5 |  17.9  16.4  12.9   5.8   0.2 |   7.23   6.61 | 0.242 0.251 | 0.168 0.110 | 0.119 | 1.52
1/4 noise         7   0  84.5  58.4  75.4   0.0 |  19.2  15.6   3.8   0.0   0.0 |   7.23   6.99 | 0.239 0.433 | 0.164 0.000 | 0.119 | 1.53
```

## Follow-up: drift at hz 1/4 (Owner OK 12/21; written before the runs; PROJECTS/run-walk-drift.sh)
Same rule: g3 at day 4 RETAINED >= 12 %, LOST <= 5 %. Compare with noise (0.5 / 0.0 %), no push (9.5 / 0.0 %) and the
scrambled brain push (17.3 / 15.0 %). RETAINED on both seeds -> a slow steady drift is enough under harm; LOST on both ->
drift helps only without harm; anything else -> ambiguous on 2 seeds.

### Result (2 runs, valid, 12/21 8:26-8:42 PM)
| hz 1/4 arm | s1 | s7 | read |
|---|---|---|---|
| scrambled brain push | 17.3 | 15.0 | retained |
| drift | 8.8 | 8.0 | AMBIGUOUS on both (between 5 and 12) |
| no push (gate on) | 9.5 | 0.0 | s1 ambiguous, s7 lost |
| noise | 0.5 | 0.0 | lost |

- By the rule written before the runs: ambiguous on 2 seeds. Under harm a slow steady drift is not enough to retain g3.
- Same order as at hz 0 on both seeds: brain push > drift > equal-cost noise. Drift keeps about half of what the brain push
  keeps (8.8 vs 17.3, 8.0 vs 15.0). It is not clearly better than no push at all on seed 1 (8.8 vs 9.5).
- Day-4 deaths per g3 match the brain push (0.099-0.103 vs 0.094-0.100); births are lower (0.064-0.070 vs 0.079-0.082).
- For BV2-S: movement alone moves g3, so read any size effect next to the spd_, spd2_ and own_ columns (now in every
  bp_ladder run).
