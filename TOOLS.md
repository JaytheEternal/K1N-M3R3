# TOOLS.md - Kinmere tool index (read THIS first when picking up local-team work)

Pointers only: each line says which tool does a step and how to call it. The rules themselves stay where they are
(COMPACT-SUMMARY sec 2-3, the runbook). If a command here stops working, fix THIS file in the same turn.
CB = <CODER-BENCH>. KIN = this repo. Times: ALWAYS `python CB/prompts/stamp.py`.

## 0. Start of a local-team session (in this order)
1. Studio up?  MCP `studio_status` (free use); if the unsloth-studio MCP failed at session start -> Owner types /mcp, Reconnect.
2. GPU free?   read <HANDOFFS>/GPU-BOOKING.md (BOT 'IDLE since' = GO; 'ACTIVE' = wait).
   Priority order: Claude-Handoffs/GPU-PRIORITY.txt (KINMERE first, Owner 12/12).
3. Models:     qwen4-64k for ALL jobs (code, proofs, tests, reviews; ONE slot, never parallel). Independence = a
               separate proof job that sees the spec only (HANDOFF-DEEP #models). Load errors: runbook sec 3.
4. Records:    LOCAL-TEAM-SCORECARD.md (one row per job) + an NK-NOTES line; runs.csv ONLY via the wrapper.

## 1. One local job, step by step
In local-team mode the TEAM writes all code, tests included (Owner 12/13): Claude = spec + task text + brief + reading.
| step | tool | command / note |
|---|---|---|
| spec | proofwork/spec-<JOB>.txt | Claude writes; exact edge values; "what wrong code would still pass?" |
| spec review (big specs) | CB/prompts/tools/review_call.py | `python -B CB/prompts/tools/review_call.py --model qwen4-64k --prompt-file <f> --max-tokens 12000 --timeout 1800 --out <f>` (key in the process env only) |
| task text | briefs/task-<JOB>.txt | Self-contained: paste spec excerpts + exact old/new code; "edit ONLY <file>"; never "read ../"; never `{` + `"` together; <= 2,000 words |
| brief | CB/tools/brief_make.py | `python -B CB/tools/brief_make.py --job <JOB> --kind code\|proof --files <f..> --test-cmd "<cmd>" --ok "<OK line>" --task briefs/task-<JOB>.txt --out briefs/brief-<JOB>.txt --model qwen4-64k --workdir <dir>` (runs brief_fix + brief_lint) |
| lint by hand | CB/tools/brief_lint.py | `python -B CB/tools/brief_lint.py <brief> --model <alias>` |
| RUN the job | CB/prompts/run-job-priority.ps1 | `& "CB/prompts/run-job-priority.ps1" -Window KINMERE -PromptFile <brief> -WorkDir <dir> -Label <label> -Model qwen4-64k -MaxTurns N -TestCmd "python -B <x>" -StallMinutes 14 -MaxMinutes N [-CheckCmd "python -B run_checks.py"] [-KeepLoaded] [-FreezeTest <t>] -Note "<..>"`  Lints, books, runs with the watchdog, after-run, releases, unloads. Last line: `JOB <label> DONE exit N` (5 = brief lint failed, nothing run) |
| killed a job | CB/prompts/stop-job.ps1 | `powershell -NoProfile -ExecutionPolicy Bypass -File CB/prompts/stop-job.ps1 -Window KINMERE -Label <label> -Reason "<why>" [-Kill]` (releases our line, BACKFILLED runs row) |
| read a worker's TEST | CB/tools/test_check.py | `python -B CB/tools/test_check.py --test <t> --spec <spec> [--old-dir <dir>]`; read ONLY its CLAUDE READ lines + FLAGs |
| planted bugs | CB/tools/mutate.py | `python -B CB/tools/mutate.py --dir <folder> --test "python -B <test>" --ok "<OK>" --mutants proofwork/mutants-<JOB>.txt` (format `=== MUTANT name (file) ===` / OLD: / NEW:) |
| batches | proofwork/batch-*.ps1 | several jobs in a row: -KeepLoaded on all but the last, -AfterKeepLoaded on all but the FIRST (else the wrapper treats our loaded model as someone else's); full suite (-CheckCmd) on the LAST job only; gate each next job on a real check, not the worker's word. Pattern proofwork/batch-1213-fb.ps1 |

COUNCIL (Owner 12/14 4:20 AM): run council tabs in CLAUDE IN CHROME (silent downloads; the built-in pane opens a Save dialog that
Claude may not click). Retrieval = the site's own Download button -> python -B tools/watch_file.py "<HOME>/Downloads/*.md"
--new-only --stable 5 --move-to reviews/council/<NN-topic>. CS answers: watch_file --consult NN.
Owner 12/14 4:30 AM: council seats live ONLY in Chrome (built-in council tabs closed); the built-in pane keeps just the Claude Science seed tab. Sign-in hiccup on a council site: click Sign in, let 1PASSWORD fill (Claude never sees or types the details), press the site's Sign in button (Owner's standing OK). Master password / 2FA code = Owner.
COUNCIL ATTACHMENTS (Owner 12/14 4:46 AM): every packet uploads KINMERE-DOCKET.md + specs/IDEA-bonds-eating.md (whole plan) to each seat.
CONTEXT FULL (watchdog 'WARN context 90%' then FATAL, Owner 12/14): retry the job on qwen4-128k (same alias style)
before splitting it; FC-CODE 12/14 hit it on 64k after the work was done (Claude reran its test: OK).
ORDER OF OPERATIONS for one Qwen4 batch (runbook sec 5 BATCHES + SPEC REVIEW FIRST; Owner 12/11, recalled 12/13):
1 Claude writes ALL the batch's specs -> 2 ONE review_call per spec (first step of the batch, model already loaded; prompt
= spec + WHOLE functions it touches + "at most 5 ... else SPEC OK") -> 3 Claude fixes specs, writes task texts, brief_make
-> 4 code jobs (own -TestCmd) and spec-only proof jobs (separate jobs; proof may come first = flip-the-order) ->
5 last job: -CheckCmd full suite, unload -> 6 Claude: test_check on each proof, mutate.py with Claude's planted bugs,
scorecard row + NK-NOTES line.
| review panel (big code) | reviews/<job>/build_prompts.py + run-panel.ps1 | gpt-oss-64k / gemma4-12b-64k / ministral-3-8b-32k; log claims in CB/prompts/REVIEWER-FINDINGS.csv |

## 2. Kinmere's own tools
| need | tool | command |
|---|---|---|
| whole check suite | gpu/run_checks.py | `cd gpu; python -B run_checks.py [--only a,b]` (auto-finds test_*.py; headless_gpu = known flaky) |
| GPU line for plain sim runs | tools/book.py | `python -B tools/book.py add "Claude-Project: Kinmere \| <model or none (sim)> \| <stamp> \| <end> \| <why>"`, then `del "<text>"` |
| wait for a file / consult | tools/watch_file.py | `python -B tools/watch_file.py --consult NN` (background; Claude Science answers) |
| pre-change fingerprints | proofwork/cf1_reference.py, fp1s_reference.py | run on a copy of gpu/ made BEFORE the change; paste values into the test |
| planted bugs (Claude-written proofs) | proofwork/cf1_plant.py, fp1s_plant.py, fp1e_plant.py | text-replace harness with md5 restore; copy the pattern |
| headless proof of a change | gpu/test_*.py | e.g. test_fp1s.py (half_step helper = state at the senses pass) |
| long sim runs | gpu/baseline_run.py | `python -B gpu/baseline_run.py --N .. --brains .. --name <run>` (+ --brain-table, --energy-cap; --resume <save>) |
| pictures | gpu/snap_globe.py, timelapse.py | snapshots go to snapshots/NN_date_name/ + PROGRESS.md row |
| brief index | briefs/make_index.py | `python -B briefs/make_index.py` after adding or archiving briefs |
| forest prototype | proofwork/fp1_forest_proto.py | `--days 120`; SETTINGS comment = what each setting taught |

## 3. Lints (0 findings = good; run before every checkpoint)
- `python -B CB/tools/mem_lint.py --root . --memory <HOME>/.claude/projects/<PROJECT-MEMORY>/memory --also <WORKSPACE> --also CB`
- `python -B CB/tools/code_lint.py --root .`  (code_lint_keep.txt = kept on purpose, each with a reason)

## 4. Runbook map (<HANDOFFS>/ENVIRONMENT-RUNBOOK-V2.md; read by SECTION only)
0 shared files | 2 who does what | 3 Studio basics + load errors | 4 model lineup | 5 running a worker, watchdog |
6 brief recipe | 7 after EVERY run (same turn) | 8 side windows | 9 transfer status

## 5. Traps (each cost a slip once)
- Edit CRLF files with Python ('rb', keep endings) or the Edit tool; NOT `sed -i` (Git Bash turns CRLF into LF).
- The Bash tool eats backslashes, even in quoted heredocs: use Write/Edit for text with backslashes.
- NEVER edit gpu/ while a batch or planted-bug run is going.
- A brief that points outside the WorkDir fails (the worker's Read is blocked there).
- WorkDir must be under <WORKSPACE> (wrapper exit 99 otherwise): use proofwork/<job>/, never the temp scratchpad.
- Job 'success' / exit 0 = the worker FINISHED, not that its test passed: rerun the test yourself or GATE on its OK line.
COUNCIL GPT CHAT: 12/14 7:24 AM GPT-council chat MOVED (Owner): new window https://chatgpt.com/c/<ID> 'Workflow Feasibility Review (53)' replaces (52) for council sessions.
