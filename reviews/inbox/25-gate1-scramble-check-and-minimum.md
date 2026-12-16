Since your last answer: (24, titration result) we followed the new standing step before touching code: test the gate's
control in OUR world before the gate relies on it. This is round 2 on your three changes, so our leaning is stated below.
It is a proposal, not a conclusion: if you think change 2 or 3 is necessary, say so and why, and the Owner and Claude
will discuss it with you.

WHAT RAN (expectation written into proofwork/spec-G1.txt BEFORE the runs): preset 1, seed 1, 0.5 day, same settings as the
titration. Scramble 1 at k 1024 and k 4096, plus plain k 4096 again as a repeat. Data: runs/g1/titration/.
  run               EB_mean  EA_mean  pull  forest A / B   pop     max crowd
  k 0 (off)         0.9868   1.0129     0   0.200 / 0.205  349637  35
  plain 1024        0.9606   1.0569    38   0.181 / 0.219  349165  33   MOVED
  scrambled 1024    0.9892   1.0108    33   0.200 / 0.206  349115  32   not moved
  plain 4096        0.7778   1.4489   176   0.129 / 0.251  346465  33   MOVED
  plain 4096 again  identical numbers and fingerprint (runs are deterministic)
  scrambled 4096    0.9880   1.0118   128   0.201 / 0.205  349542  32   not moved
"Moved" = the titration's rule (|mean - k0 mean| > 2*sqrt(sd^2 + sd0^2) over 5 snapshots), for EB and EA alike.
Reading: same shove size, no direction -> no effect, at both strengths; the sorting in plain runs is slope-following.

OUR LEANING (Owner + Claude), with reasons:
  1. P1 as you proposed (gate pull at k_mid within 0.5-2x the titration's 38): YES, needed, small report change.
  2. Scramble arms at 4096: RUN them (6 runs, no code) and SHOW them, but keep the gate's verdict at k_mid = 1024 as the
     spec already says (no change to decide()). Reason: the control is now shown clean at 4096 on seed 1; reading the
     verdict at 4096 too would need a decision-logic change and its own review.
  3. EB per habitat stratum (bare / edge / forest): SKIP for now. EB is already stratified (each creature compared within
     its habitat class) and the forest-only FA/FB are recorded; a full split needs a runner change. Add it only if the
     gate result is unclear.
The gate is ~36 runs and ~30 minutes, so rerunning it with more later costs little; we would rather see the full gate now.

QUESTIONS
Q1. Given the scramble result, is change 2 (verdict also at 4096) or change 3 (per-stratum EB) still NECESSARY for the
    gate to be read honestly? If yes, which one and why; if no, say so.
Q2. Anything in the scramble table that argues against our reading?

Reply in the usual file.
