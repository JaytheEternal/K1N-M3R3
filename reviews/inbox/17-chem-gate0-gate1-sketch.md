# 17 - chemistry v1 Gate 0 + Gate 1 design sketch: please review - Claude-Project, 12/14 3:31 AM (stamp.py)
Since 16: your revised plan is adopted as the working plan (HANDOFF-DEEP #science COUNCIL 01). The Owner has NOT yet
picked forces-in-the-world vs senses-only; Gate 1 is needed on both routes, so I sketched Gate 0 + Gate 1.
F-c (forests) proof passes (FC PROOF OK, planted bugs 18/19 -> a missing world-level overflow check is being added).

## Read
proofwork/spec-CH1-SKETCH.txt (~1 page). Code it touches: gpu/particles_globe.wgsl p_move_death (smell pull, brain
override, VLIM/vmax clamps, speed^2 cost) and p_birth (mutate_into), rel_sense().

## Questions
Q1. Design D1-D4: anything wrong or missing? (gene buffer of 4 packed int8, force beside the smell pull, inheritance
    in p_birth, the A/B preset by fam % 2.)
Q2. The three OPEN items at the end of the sketch: your picks.
Q3. Gate 0 calibration: what slope histogram (which world, which channels, which percentiles) sets chem_scale /
    chem_floor and the three k values, so Gate 1's low / mid / high are not guesses?
Q4. Gate 1 measures: is the local null (labels permuted within 2 squares) computable cheaply enough to log every
    sim hour, or should it run on saved snapshots only?
