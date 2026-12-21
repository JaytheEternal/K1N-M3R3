# Consult 21 question: evolvable brain size (Claude, 12/18)

Owner idea (12/18 1:10 AM ET): brain size should be evolvable, not fixed. H16 (the V10 seed-3 per-birth pick,
H16 L0 R0 J1, PROJECTS/BV2-V10-evo-birth.md) becomes the STARTING size, not a cap. Bigger brains must pay for
themselves, as in real evolution.

State: spec BV2 v2, V1-V10 (proofwork/spec-BV2.txt; PROJECTS/spec-BV2-v2-block.txt). Brain mutation has its own
dials (brain_rate16 / brain_size; V4 replaces them with fixed per-birth counts 28 + 28 over a pool), separate from
mut_sigma. GPU jobs (a)-(h) not started. Brain-era capacity 1M (V5). Owner choice 1 (12/14) already says growing
memory later = new units with random incoming, zero outgoing weights. Owner choice 6 = no thinking cost (setting, off).

QUESTIONS
Q1. Mechanism: how should size evolve (unit of change, rates, what new units look like, shrinking)?
Q2. Cost model: what makes a bigger brain pay, in this integer-energy world, and how big should it be?
Q3. GPU memory and buffers: what changes in brain.py / layout v2, and what fits on the 16 GB card at 1M?
Q4. Interaction with V1-V10 calibration and the F5 rerun.
Q5. First build or later?
Q6. Which piece is a good tightly scoped first coding job for Antigravity (small quota)?
Sources: proofwork/spec-BV2.txt, gpu/brain.py (layout, fair_scale, GpuBrains blocks), gpu/globe_gpu.py 323-331 and
668-672, gpu/particles_globe.wgsl pay step (basal + move + SA M5 tolerance cost), PROJECTS/BV2-V10-evo-birth.md.
