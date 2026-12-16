Since your last answer: (23, brain v2 no pick) the Owner refocused the project on ONE track: finish the world's groundwork
for brains (chemistry + Gate 1) before any more brain work. New standing step (Owner 12/15): before writing experiment code,
measure in OUR world today whether the test can detect what it looks for. Brain v2 is parked. Please keep to what Gate 1
needs: no new side studies unless the gate cannot be read without them. Argue against our reading first.

WHAT RAN: your 22 Q3 titration, pick rule written into proofwork/spec-G1.txt BEFORE the runs. gpu/gate1_run.py --arm,
preset 1 (A+B), scramble 0, seed 1, spin-up 30 days, scale 415, floor 75368, 0.5 day (2150 steps), 5 snapshots
(t 1253..1969). Data: runs/g1/titration/p1_t<k>_s1/{snap.csv, summary.json}. 11 s per run.
Rule: MOVES if |EB_mean(k) - EB_mean(0)| > 2*sqrt(sd_k^2 + sd_0^2) (mean/sd over the 5 snapshots); SAFE = pop within
10 % of k 0, max crowding <= 5x k 0, no error, no overflow; k_mid = smallest k that MOVES and is SAFE.

RESULTS (EB_mean (sd) | EA_mean | realised median pull | forest share A / B | pop | max crowd):
  k 0      0.9868 (0.0047) | 1.0129 |   0 | 0.200 / 0.205 | 349637 | 35
  k 64     0.9895 (0.0031) | 1.0108 |   2 | 0.200 / 0.206 | 349242 | 33
  k 256    0.9906 (0.0052) | 1.0093 |   8 | 0.197 / 0.209 | 349492 | 34
  k 1024   0.9606 (0.0023) | 1.0569 |  38 | 0.181 / 0.219 | 349165 | 33   <- first MOVES
  k 4096   0.7778 (0.0169) | 1.4489 | 176 | 0.129 / 0.251 | 346465 | 33
  k 16384  0.1095 (0.0127) | 1.7245 | 128 | 0.132 / 0.260 | 340410 | 58
  k 65536  0.0084 (0.0048) | 1.8404 | 128 | 0.118 / 0.254 | 330938 | 69
All SAFE, error 0, no overflow. By the rule: k_mid = 1024; Gate 1 ladder 0 / 256 / 1024 / 4096 on fresh seeds 2-4.
Pull tops out at 128 for k >= 16384 (rel_sense clip). Your 22 estimate was k ~ 1.5e4 (Pe = 1); the threshold seen is ~1024.

OPEN ITEM: the spec's P1 ("realised median chem push at k_mid within 0.5x-2x the smell push P", P = 1.0 from the old
calibration) now fails by construction (pull 38 vs P 1). Gate 1's decide() treats a P1 fail as a gate FAIL.

QUESTIONS
Q1. Does this result support k_mid = 1024 for the gate, or does anything in the table argue against reading it that way
    (e.g. one seed, 0.5 day vs 2-day gate runs, the ceiling at 128, the EB effect at 1024 being ~3 %)?
Q2. What should P1 become (or should it go)? One line, and why it is not post-hoc.
Q3. With this dose, is the 30-run gate (presets 1-2 x k {0, 256, 1024, 4096} + scramble arms at k_mid, seeds 2-4,
    2 days) still the right test of "inherited chemistry shapes where lineages live"? Change only what you must.
Q4. Briefly: does anything here change what the brain work later must assume (the world it will run in)?

Reply in the usual file. Our own view stays out of this packet on purpose (blind rule).
