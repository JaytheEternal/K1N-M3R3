Since your last answer: (consult 21, brain v2 task texts) the Gate 1 code was written, proven (planted bugs 10/10) and
installed. The first two real runs (forest cover trace, calibration) found a problem in the spec's dose rule. Big design
fork before the 34-run batch: please argue AGAINST the current plan first.

FACTS (all measured 12/14 on the real Gate 1 world: N 128, cap 450000, sun 6000, n0 1000, forests 1, spin-up 30 days,
smell OFF in the arms, seed 1; scripts and logs under runs/g1/):
1. Spec rule (proofwork/spec-G1.txt, V7 P1 + J2): chemistry strength k is calibrated so the median chemistry push at
   k_mid equals P = the median SMELL push a creature would get at taxis 0.5 (tg16 32768), measured on the squares of
   4000 random live creatures after 0.5 day. k_low = k_mid/4, k_high = 4*k_mid.
2. Calibration (runs/g1/calib/calib.json): P = 1.0 (velocity units), mru 31, so k_mid = 33, k_low 8, k_high 132.
   Population steady ~350 000 (285k -> 370k -> 347k over the half day). Rel-sense saturation 1.6 %.
3. Why P is ~1: creatures graze food to almost nothing where they stand. At the 0.5-day point, food on creature squares:
   median 4 (vs 5008 over all squares). Smell push on creature squares: 90 % exactly 0 (u axis), mean 44, p99 ~1150.
   Over ALL squares: median 13, p90 547, p99 1877. Smell acts only on the grazing front, not in the grazed interior.
4. Movement physics (globe_cpu.py lines 406-417): v_next = 0.9 v + push + noise, noise sigma 6554 per step. So a steady
   push p gives drift 10 p per step; noise displacement over T steps ~ sqrt(T) * 65 540. Drift equals noise at
   T = (6554 / p)^2 steps. A run is 2 days = 8600 steps: drift beats noise only for p above ~70.
5. Chemistry push at k (gate1_measures.chem_push = the shader rule): (k * sum over channels of gain * rel) >> 16, gain 64
   per channel the preset uses (A+B may sum 2 channels), |rel| <= 127, median |rel| 31. So k_mid 33 gives a
   median push ~1 (max ~4); k_high 132 gives median ~4 (max ~16). All three doses are far below ~70.
6. Gate 1 asks: does inherited chemistry (A+B, A-only, B-only presets; scrambled control) change where lineages sit and
   what they are exposed to (P2 exposure, P3 segregation, VOID guard), in a world with smell OFF?

QUESTIONS
Q1. With these numbers, what would the 34-run batch as specified actually test? Is there any reading of a FAIL that
    would be informative, or is the outcome set by the dose?
Q2. What should set the chemistry dose instead? Name the yardstick you would defend to a skeptical reviewer and how
    you would measure it on this world (one paragraph). Consider what "as strong as smell" should mean when smell itself
    is zero for most creatures most of the time.
Q3. Should the dose ladder (k/4, k, 4k) change shape (wider, more steps) given that we do not know where the effect
    starts? Budget: about 34 runs of 2 days; one run ~ a few minutes on the GPU.
Q4. Anything this finding says about the SIM (not the gate) that we should log for later, e.g. what it means that smell
    barely steers creatures in the dense interior?

Reply in the usual file. Our own view stays out of this packet on purpose (blind rule).
