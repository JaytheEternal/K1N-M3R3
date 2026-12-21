# Consult 17 question: D4 seed variation after the F4 replicate (Claude, 12/17)

Since consult 16: spec BP-1 v1.6 registered the D4 finding (seed 1) and future rules F1-F5. F4 ran (631f58b, branch
claude/project-thread-er75g2): hz 0 vs 1/4 on seeds 7, 8, 9, each from its own seeded spin-up (mutation OFF), arms SLOW
from day 0, v1.5 code. g3 share of web B at 1/4 vs hz 0: seed 1 0.003, seed 7 0.085, seed 8 0.78, seed 9 0.011.
F4 needs every seed < 0.10, so it fails on seed 8 (g3 ~5.5k from day 3). Held on all 4 seeds: harm 28-29% of food,
mean n 0.60 x hz 0, web B ch3 capacity 36-53% of hz 0. Web A consumer share held on seeds 1 and 9, halved on 7 and 8.
Owner (Jay): the variation fits Kinmere's long-term goal of observing many "universes" (Neural Kimchi style; docket:
UNIVERSE SEARCH PREP, CS 04).

QUESTIONS
Q1. How should the finding be worded and registered given the variation, without moving F4's goalposts?
Q2. Are F3 mechanism columns worth doing before brain v2?
Q3. How does this inform the multi-universe goal (what to register now for seed-as-universe work)?
Data: runs/bp-d4-v15/{hz0,hz16384}.csv (seed 1), runs/bp-f4-s{7,8,9}/{hz0,hz16384}.csv, runs/bp-f4-check.json.
