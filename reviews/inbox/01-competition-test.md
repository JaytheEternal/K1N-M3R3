# 01 - Competition test + smell mechanism + gentler gains (Phase CT, commit cdac326)

## What was run (all one sim year, no-brain Owner world N128, sun 6000, capacity 450,000; ledger error 0 in every run)
- Competition (spec proofwork/spec-CT1.txt): 1,000 founder families; families with family_id % 10 < f follow the food slope
  (taxis gain 0.5), the rest feel no pull. f = 1, 5, 9 (10 / 50 / 90 % followers at start), seeds 1-2.
  Data: runs/ct_f{1,5,9}_s{1,2}/days.csv (one row per sim day) and early.csv (every 100 steps on day 1).
- Whole-world smell gain 0 / 0.1 / 0.25 / 0.5 (everyone follows), founders 5, seeds 1-3, per-day ledger sums
  (sun_in, decay_out, metabolism_out, absorbed, creature_steps, crowds). Data: runs/tg{0,10,25,50}_s{1,2,3}/days.csv.
- Tables: proofwork/ct-analysis.md. Pictures: snapshots/13_2026-12-13_competition-test/.
- Prediction written BEFORE the runs: proofwork/ct-prediction.md.
- Runner: proofwork/run_ct.py. Hook code: gpu/particles_globe.wgsl (p_move_death, PP.follow), gpu/globe_gpu.py set_follow.

## Questions
1. What do the competition data show, and how strongly? Anything in the design that could produce the result as an
   artefact (e.g. the fam % 10 interleave, 1,000 founders vs the Owner world's 5, the rich starting field, the land rush)?
2. The whole-world runs: what is the mechanism behind the population change with smell gain? Check the numbers yourself
   against the ledger columns.
3. What should the next experiment be? (Context: Phase C found S1 brains, which can sense the food slope, held fewer
   creatures than blind S0 brains in 3/3 seeds; reviews/phase_C_audit_claude_science.md.)
4. Anything you would do differently in how this was measured or reported?
