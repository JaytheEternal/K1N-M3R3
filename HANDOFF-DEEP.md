# HANDOFF-DEEP.md - the COLD handoff (Owner idea 12/13): details and standing decisions that must survive compaction
# but are too many to load every time. NEVER read whole: grep by #tag (or a word), read the hits.
#   grep -n "#models" HANDOFF-DEEP.md        tags: #models #workflow #usage #owner #sim #tools #science
# One line per item: date | #tags | the decision or detail | source. Newest at the bottom. A replaced item gets a later
# line saying REPLACES <date>; old lines stay. Hot file = COMPACT-SUMMARY.md (read every time); tool index = TOOLS.md.
# Older history: the session transcripts (*.jsonl under <HOME>/.claude/projects/<PROJECT-MEMORY>
# deepseek-harness-Kinmere--claude-worktrees-kinmere-fresh-session-e13eb4/) can be searched with grep -o.

12/12 | #models #workflow | Qwen4 = primary local model, ONE slot, batch through it to avoid model swaps | memory rules-into-scripts
12/12 | #models #workflow | Qwen4 writes proofs too: RF1 proof test_recorder_eaten.py by Qwen4, test_check 7/7 | LOCAL-TEAM-SCORECARD RF1 row
12/13 (stated again 12/13 4:44 PM) | #models #workflow | QWEN4 FOR ALL LOCAL JOBS (code, proofs, smoke tests, reviews); other models were mostly noise generators. REPLACES 12/10 'Qwen3.8 proof writer'. Independence is kept by SEPARATE jobs: the test-writing Qwen4 job gets the spec only, never the code job's output | Owner chat 12/13 ~4:5x PM
12/13 | #workflow | In local-team mode the team writes ALL code incl. tests; Claude = spec + brief + reading results. Claude coding again is fine when usage is not tight | Owner 12/13 ~4:4x PM; memory local-team-writes-all-code
12/13 | #usage #owner | The '<n>% weekly stop' was only for while the Owner slept; awake he decides (not a standing limit) | Owner 12/13 4:44 PM
12/13 | #owner #workflow | After the 11 PM weekly reset: discuss Claude doing the PRIMARY coding again | Owner 12/13 4:21 PM
12/13 | #tools | Times only via stamp.py (Owner reminder 12/13: it frees attention for the task) | Owner 12/13 ~1 PM
12/13 | #owner | Brain v2 design: Owner has a voice; v2 spec co-written with Claude Science, choices brought to the Owner | memory kinmere-mission
12/13 | #owner #sim | Viewer: tree + cloud OPACITY sliders are a must; looks checked on Black AND White backgrounds | KINMERE-DOCKET sec 4
12/13 | #workflow #tools | BATCHING: keep the model loaded as long as it will do work (Owner ~6:45 PM). run-job-priority has the SWITCHES (-KeepLoaded all but last, -AfterKeepLoaded all but first) but no sequencer; Owner OK for the team to build one -> tools/run_batch.py (spec proofwork/spec-BT.txt). Order: specs -> one Qwen4 spec review each -> fix -> code + separate spec-only proofs -> suite on last job -> test_check + planted bugs (TOOLS.md sec 1) | Owner 12/13 ~6:4x PM; runbook sec 5
