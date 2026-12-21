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
