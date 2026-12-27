# PREFLIGHT - the ONE checklist (Owner 12/14). Run it at window start, before every GPU launch, at every checkpoint.
Rules live in TOOLS that refuse the slip; this page only says which tool and when. A line here that a tool already
enforces says "(tool)". Details: TOOLS.md (commands), COMPACT-SUMMARY sec 2 (hard rules), NK-NOTES (history).

## A. Window start
1. `python -B tools/preflight.py` -> fix every warning first (WHERE MISMATCH, QUIET track, REVIEW NOT RUN). (tool, G5)
2. Usage: ask the Owner for a usage screenshot; ><n>% of the 5-hour window = lean (files, not chat; few reads).
3. Read COMPACT-SUMMARY sec 1 NOW + TRACKS.md. Nothing else unless a step needs it.
4. Before a Claude Science consult or a council meeting: PARTNERS.md (the one place for those rules).

## B. The order of ALL work = shared runbook section 1A (<HANDOFFS>/ENVIRONMENT-RUNBOOK-V2.md)
Read 1A steps 0-8 there; this list only names the Kinmere tool for each step:
1 spec: proofwork/spec-<JOB>.txt; studies -> `python -B tools/world_check.py <spec>` (WORLD: line).
2 task + brief: briefs/task-<JOB>.txt -> CB/tools/brief_make.py.
3 spec review ONCE: `tools/run-review.ps1 -Prompt reviews/<x>-review-prompt.txt -Out reviews/<x>-review.txt`.
4 code batch: `tools/run-batch.ps1 -Batch proofwork/<batch>.batch` (JOBs name task + review once run_batch v2 is in).
5 code review: one reviews/code-<JOB>-review-prompt.txt per change, all run by one script (pattern
  proofwork/review-1214-guards-code.ps1) -> one fix batch -> Claude review -> ready.
6 proofs (sim features only): spec-only proof job, CB/tools/test_check.py, CB/tools/mutate.py.
7-8 records: LOCAL-TEAM-SCORECARD.md row, NK-NOTES line, TRACKS.md row, commit command (both trailers).

## C. Before any GPU launch
- Study runs (bp_terrain.py): bets, memory, local model, other runs, drives are checked at the start. (tool, TOOLS 2b)
- GPU-BOOKING.md free (preflight P2); book your line; ONE Qwen4 slot; suite only with the model UNLOADED.
- Never edit gpu/ or a workdir while a batch or planted-bug run uses it.

## D. Checkpoint (every ~hour or before the Owner leaves)
- TRACKS.md: every ACTIVE track has a last step < 3 h old or says what it waits on (preflight QUIET otherwise).
- NOW: replace sec 1 (WHERE = this worktree, last pushed hash). Lints: mem_lint + code_lint = 0.
