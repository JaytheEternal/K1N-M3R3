# F5 attribution diagnostic (consult 22 Q2 step 1 + seeds 8, 9), Claude 12/21
Code 6a22303 (brain_pull / brain_nogate dials), gpu/bp_f5diag.py, script PROJECTS/run-f5diag.sh, logs
PROJECTS/f5diag-s{1,7,8,9}-run.log, data runs/f5diag-s{1,7,8,9}. Day-0 saves runs/f5-s*/branch.npz, scrambled ON, 4 days.
g3 at day 4 as % of day 0 (RETAINED >= 12, LOST <= 5):

| cell (motion, split) | hz | s1 | s7 | s8 | s9 | read |
|---|---|---|---|---|---|---|
| push, gate (F5 scrambled) | 1/4 | 17.3 | 15.0 | 21.1 | 14.2 | retained 4/4 |
| push, split_q | 1/4 | 16.5 | 12.7 | 21.2 | 21.9 | retained 4/4 |
| no push, gate | 1/4 | 9.5 | 0.0 | 1.2 | 0.2 | lost 3/4 (s1 ambiguous) |
| no push, split_q (pre-brain rules) | 1/4 | 2.7 | 17.6 | 2.4 | 0.0 | lost 3/4 (s7 retained) |
| no push, split_q | 0 | 16.9 | 22.2 | 3.1 | 18.3 | brain era at hz 0: ~69-71% |

- Reading (registered rules): removing the brain push loses g3 on 3/4 seeds; removing the split gate alone does not
  (4/4 retained). So the brain-era survival is carried by MOTION (C1), not the gate (C2), and not by the world (C4/C5):
  pre-brain rules on the brain-era world lose g3 on 3/4. Seed 7 is the exception in the pre-brain-rules cell. Under
  the registered thresholds this counts as ROBUST for motion (3/4 lost with no push; 4/4 kept with push), with s7 noted.
- At hz 0, pre-brain rules bring the consumer collapse back on all 4 seeds (3-22% vs ~70%).
- Mechanism note: the bp world has taxis_gain 0 (asserted in bp_ladder.brain_params), so "no push" = no steering at all
  (noise only), not a food-slope pull. Consult 22's "lost sun-tracking" story does not apply; the brain push itself
  (even with scrambled senses) is what helps consumers. A Claude Science follow-up should explain why.

## Registered labels (Owner OK 12/21, CS consult 23; supersedes "ROBUST for motion" above)
- With the brain push, g3 kept >= 12% of its day-0 count at harm 1/4 on all 4 seeds, with or without the split gate
  (ROBUST). Without the push it was lost on 3 of 4 seeds in each split rule (CONTINGENT: seed 1 ambiguous with the gate,
  seed 7 retained under pre-brain rules). The split gate alone carries none of it (ROBUST). Senses scrambled throughout.
- Mechanism and next test: PROJECTS/consults/23-f5diag-motion_answer_claude_science.md (persistence test, Owner OK).
