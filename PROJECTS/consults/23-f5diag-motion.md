# Consult 23 question: F5 diagnostic says motion carries g3. Which label, why, and what next? (Claude, 12/21)

Since consult 22: the Owner approved its plan. Code 6a22303 added two dials (brain_pull = drop the brain push and use
the world's own motion rule; brain_nogate = split at split_q whatever output 2 says). The Q2 step-1 diagnostic ran on
seeds 1, 7, 8, 9 (seeds 8 and 9 because seed 1 was ambiguous), from the F5 day-0 saves, scrambled senses ON, 4 days.
Nothing else in the spec, code or saves changed. Advice only; picks that change the science are the Owner's.
No GPU runs for this consult (the Owner's PC is busy).

## Data
- PROJECTS/F5-DIAG-results.md (table + reading). Script PROJECTS/run-f5diag.sh, gpu/bp_f5diag.py.
- runs/f5diag-s{1,7,8,9}/{pull_gate, push_nogate, pull_nogate, pull_nogate_hz0}.csv, f5diag.json;
  F5's scrambled arm runs/f5-s*/scr16384.csv (= push, gate) and brain-era hz 0 runs/f5-s*/hz0.csv.
- Rule F6 (spec-BP1 v1.7): ROBUST = all seeds, N >= 3; TYPICAL needs N >= 8 with classes fixed before the runs;
  CONTINGENT = seen on some seeds, descriptive only. Consult 22's thresholds: RETAINED >= 12%, LOST <= 5%, written
  for 2 seeds ("both seeds").

## Result (g3 at day 4 as % of day 0, hz 1/4, scrambled)
| cell (motion, split) | s1 | s7 | s8 | s9 |
|---|---|---|---|---|
| push, gate | 17.3 | 15.0 | 21.1 | 14.2 |
| push, split_q | 16.5 | 12.7 | 21.2 | 21.9 |
| no push, gate | 9.5 | 0.0 | 1.2 | 0.2 |
| no push, split_q (pre-brain rules) | 2.7 | 17.6 | 2.4 | 0.0 |
| no push, split_q, hz 0 | 16.9 | 22.2 | 3.1 | 18.3 (brain era hz 0: ~54-71) |

Key fact: the bp world has taxis_gain 0, so "no push" means no steering at all (velocity decay + noise only), not
the food-slope pull consult 22 assumed. Consult 22's "lost sun-tracking" mechanism does not apply.

## Questions
1. Label: should "motion carries g3" be ROBUST or CONTINGENT under F6? The consult-22 rule said "both seeds"; we now
   have 4.
2. Mechanism: why does the push rescue consumers even with scrambled senses (own energy scrambled too; rows 0 noise
   and 3 constant, memory and recurrence untouched)? What is likely, and what is the cheapest test?
3. Next step before the evolvable-size study (consult 21 / spec V11)?
