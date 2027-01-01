# TOOLS.md - Kinmere tool index (read THIS first when picking up local-team work)

Pointers only: each line says which tool does a step and how to call it. The rules themselves stay where they are
(COMPACT-SUMMARY sec 2-3, the runbook). If a command here stops working, fix THIS file in the same turn.
CB = <CODER-BENCH>. KIN = this repo. Times: ALWAYS `python CB/prompts/stamp.py`.

## 0. Start of a local-team session (in this order)
1. Studio up?  MCP `studio_status` (free use); if the unsloth-studio MCP failed at session start -> Owner types /mcp, Reconnect.
2. GPU free?   read <HANDOFFS>/GPU-BOOKING.md (BOT 'IDLE since' = GO; 'ACTIVE' = wait).
   Priority order: Claude-Handoffs/GPU-PRIORITY.txt (KINMERE first, Owner 12/12).
3. Models:     qwen4-xs-64k for ALL jobs and roles (runbook 1A MODELS) (code, proofs, tests, reviews; ONE slot, never parallel). Independence = a
               separate proof job that sees the spec only (HANDOFF-DEEP #models). Load errors: runbook sec 3.
               MAIN QWEN4 = UD-IQ2_XS since 12/28/2026 4:25 AM. To switch back, write qwen4-64k (UD-IQ2_XXS) here and in the commands below.
               qwen4-s-64k (UD-IQ2_S) writes at about half the speed: only for a job where XS failed. Context full: qwen4-128k, still UD-IQ2_XXS.
4. Records:    LOCAL-TEAM-SCORECARD.md (one row per job) + an NK-NOTES line; runs.csv ONLY via the wrapper.

5. Temp files: tests call `kin_tmp.use()` (gpu/kin_tmp.py) before the first tempfile call; it uses KINMERE_TMP or the
               untracked kin-tmp.local.txt and deletes the files at exit (KINMERE_KEEP_TMP=1 keeps them). New tests do the
               same, and a workdir that copies tests or self-tests from gpu/ also needs gpu/kin_tmp.py.

## 1. One local job, step by step
In local-team mode the TEAM writes all code, tests included (Owner 12/13): Claude = spec + task text + brief + reading.
| step | tool | command / note |
|---|---|---|
| spec | proofwork/spec-<JOB>.txt | Claude writes; exact edge values; "what wrong code would still pass?" |
| spec review (big specs) | CB/prompts/tools/review_call.py | `python -B CB/prompts/tools/review_call.py --model qwen4-xs-64k --prompt-file <f> --max-tokens 12000 --timeout 1800 --out <f>` (key in the process env only) |
| task text | briefs/task-<JOB>.txt | Self-contained: paste spec excerpts + exact old/new code; "edit ONLY <file>"; never "read ../"; never `{` + `"` together; <= 2,000 words |
| brief | CB/tools/brief_make.py | `python -B CB/tools/brief_make.py --job <JOB> --kind code\|proof --files <f..> --test-cmd "<cmd>" --ok "<OK line>" --task briefs/task-<JOB>.txt --out briefs/brief-<JOB>.txt --model qwen4-xs-64k --workdir <dir>` (runs brief_fix + brief_lint) |
| lint by hand | CB/tools/brief_lint.py | `python -B CB/tools/brief_lint.py <brief> --model <alias>` |
| RUN the job | CB/prompts/run-job-priority.ps1 | `& "CB/prompts/run-job-priority.ps1" -Window KINMERE -PromptFile <brief> -WorkDir <dir> -Label <label> -Model qwen4-xs-64k -MaxTurns N -TestCmd "python -B <x>" -StallMinutes 14 -MaxMinutes N [-CheckCmd "python -B run_checks.py"] [-KeepLoaded] [-FreezeTest <t>] -Note "<..>"`  Lints, books, runs with the watchdog, after-run, releases, unloads. Last line: `JOB <label> DONE exit N` (5 = brief lint failed, nothing run) |
| killed a job | CB/prompts/stop-job.ps1 | `powershell -NoProfile -ExecutionPolicy Bypass -File CB/prompts/stop-job.ps1 -Window KINMERE -Label <label> -Reason "<why>" [-Kill]` (releases our line, BACKFILLED runs row) |
| read a worker's TEST | CB/tools/test_check.py | `python -B CB/tools/test_check.py --test <t> --spec <spec> [--old-dir <dir>]`; read ONLY its CLAUDE READ lines + FLAGs |
| skills for a job | skills/<name>/SKILL.md | Batch workers run with --bare: they never see skills imported in Unsloth. In the batch, before the JOB: `COPY <workdir> \| skills/kinmere-code-rules/SKILL.md`, and the brief starts with "Read SKILL.md first; its rules apply to this job." Unsloth chat: Import a file (one SKILL.md), then @kinmere-code-rules |
| job with sandbox tools | tools/studio_job.py, step STUDIO in a batch | `STUDIO <label>` with keys brief, task, review, workdir, outputs `a\|b` (plain names); optional files `a\|b`, web yes, tokens, minutes. The model gets Python, a terminal and an editor inside Unsloth's sandbox and sees only the uploaded files; outputs land in workdir. Put a GATE after it. No wgpu there: Kinmere GPU tests stay in JOB or GATE steps. web yes adds our own web tool; web calls come before file work, because the model forgets earlier tool calls after one. Skills: add the SKILL.md to files. Example: proofwork/batch-1225-studio-try2.batch. JOB stays the default; when to use which: PROJECTS/studio-vs-job-1225.md |
| run log (automatic) | tools/run_log.py | Every local-model run leaves one row by itself: worker jobs (JOB and STUDIO) in runs.csv, reviews in review-runs.csv, both in DSH Outputs/local-agent. Look in BOTH before saying a run was not logged. A new tool that asks a local model calls `run_log.add_row_safe(...)` once per run; run_batch.py also checks after each model step and writes a plain row when the tool left none. Both tables are shared with other projects: never change their columns. Test: `python -B tools/test_run_log.py` The main Qwen4 changed from UD-IQ2_XXS (qwen4-64k) to UD-IQ2_XS (qwen4-xs-64k) on 12/28/2026 at 4:25 AM: compare first-time passes before and after. |
| speed of each load | tools/model_speed.py | `python -B tools/model_speed.py <server log folder> [--model TEXT] [--last N]` Writing speed at the start and end, and planned card memory, from the model program's own logs |
| lessons for the team | PROJECTS/team-lessons/lessons.md | One checked list for both kinds of job. STUDIO steps get it by themselves. JOB steps: `COPY <workdir> \| PROJECTS/team-lessons/lessons.md`, brief starts with "Read lessons.md first. Write a new lesson to NEW-LESSONS.md, one line starting with a dash." Proposed lessons (STUDIO: PROJECTS/team-lessons/proposed/, not tracked) are added only after the thread that ran the job checked them against the run |
| planted bugs | CB/tools/mutate.py | `python -B CB/tools/mutate.py --dir <folder> --test "python -B <test>" --ok "<OK>" --mutants proofwork/mutants-<JOB>.txt` (format `=== MUTANT name (file) ===` / OLD: / NEW:) |
| batches | proofwork/batch-*.ps1 | several jobs in a row: -KeepLoaded on all but the last, -AfterKeepLoaded on all but the FIRST (else the wrapper treats our loaded model as someone else's); full suite (-CheckCmd) on the LAST job only; gate each next job on a real check, not the worker's word. Pattern proofwork/batch-1213-fb.ps1 |

COUNCIL + CLAUDE SCIENCE: every rule is in PARTNERS.md (Owner 12/14: the one place).
Claude may not click). Retrieval = the site's own Download button -> python -B tools/watch_file.py "<HOME>/Downloads/*.md"
CONTEXT FULL (watchdog 'WARN context 90%' then FATAL, Owner 12/14): retry the job on qwen4-128k (same alias style)
before splitting it; FC-CODE 12/14 hit it on 64k after the work was done (Claude reran its test: OK).
ORDER OF OPERATIONS: the shared runbook section 1A (THE ONE PLACE, Owner 12/14); Kinmere checklist = PREFLIGHT.md.
| review panel | RETIRED 12/14 | Qwen4 is the only reviewer (runbook 1A MODELS); old panel scripts stay as history |

## 2. Kinmere's own tools
| need | tool | command |
|---|---|---|
| pre-flight (window start, before GPU, checkpoint) | tools/preflight.py | `python -B tools/preflight.py` (where, GPU, QUIET tracks, open reviews; PREFLIGHT.md) |
| study world settings | tools/world_check.py | `python -B tools/world_check.py <spec>` (WORLD: line vs baseline_run) / `--table` (traps) |
| run ANY batch | tools/run-batch.ps1 | `powershell -NoProfile -ExecutionPolicy Bypass -File tools/run-batch.ps1 -Batch proofwork/<b>.batch` (JOBs need task + review keys) |
| ONE review | tools/run-review.ps1 | `... -File tools/run-review.ps1 -Prompt reviews/<x>-review-prompt.txt -Out reviews/<x>-review.txt` (unloads after; -KeepLoaded) |
| whole check suite | gpu/run_checks.py | `cd gpu; python -B run_checks.py [--only a,b]` (auto-finds test_*.py; headless_gpu = known flaky) |
| GPU line for plain sim runs | tools/book.py | `python -B tools/book.py add "Claude-Project: Kinmere \| <model or none (sim)> \| <stamp> \| <end> \| <why>"`, then `del "<text>"` |
| wait for a file / consult | tools/watch_file.py | `python -B tools/watch_file.py --consult NN` (background; Claude Science answers) |
| pre-change fingerprints | proofwork/cf1_reference.py, fp1s_reference.py | run on a copy of gpu/ made BEFORE the change; paste values into the test |
| planted bugs (Claude-written proofs) | proofwork/cf1_plant.py, fp1s_plant.py, fp1e_plant.py | text-replace harness with md5 restore; copy the pattern |
| headless proof of a change | gpu/test_*.py | e.g. test_fp1s.py (half_step helper = state at the senses pass) |
| long sim runs | gpu/baseline_run.py | `python -B gpu/baseline_run.py --N .. --brains .. --name <run>` (+ --brain-table, --energy-cap; --resume <save>) |
| pictures | gpu/snap_globe.py, timelapse.py | snapshots go to snapshots/NN_date_name/ + PROGRESS.md row |
| film of a run | gpu/film.py, gpu/closeup.py | bp_terrain.py makes them by itself (`--no-film`, `--closeups 1,8,16`); again from the recording: `python -B gpu/film.py make <folder> <name>`; spec PROJECTS/films/spec-FILM.md |
| body genes and their reading | gpu/bp_terrain.py `--genes SEED [--test-gene PERCENT]`, gpu/gene_report.py | ten inherited numbers per creature, a file a day `NAME-genes-dDD.npz`; `python -B gpu/gene_report.py <folder/name> [more] --gene 0 --idle 1-9`; rules PROJECTS/bonding/spec-GENES.md |
| bonds and bodies in a run | gpu/bp_terrain.py `--genes SEED --bonds free\|shut`, gpu/bond_run.py, gpu/body_stats.py | checks the bond table and the bond book at every table row and stops a broken run; writes `NAME-bodies.csv` and a film with bodies coloured by size; close-ups draw the bonds; rules PROJECTS/bonding/spec-BOND-PHYSICS.md |
| speed with bonds | proofwork/bonds_big.py | `WORLD.npz off\|on\|shut\|pair STEPS` under proofwork/guard_run.py |
| a heavy test on a busy PC | proofwork/guard_run.py | `python -B proofwork/guard_run.py [--floor 2.5] -- <command>` stops it when free memory gets low. One GPU test at a time: on 12/26 two tests started together just before the PC froze |
| two worlds at once | PROJECTS/side_by_side.py | 12/26, 3-day runs: together 219 s, one after the other 304 s = 1.39 times as many worlds per hour, both identical to their solo runs. The second world must load only after the first has (its -fam.npz exists); loading both at once ran out of graphics memory. Not three. |
| where a step's time goes | proofwork/step_profile.py, think_living_cmp.py | each pass alone on a saved world; old against new code (run from gpu/ paths, one at a time) |
| brief index | briefs/make_index.py | `python -B briefs/make_index.py` after adding or archiving briefs |
| forest prototype | proofwork/fp1_forest_proto.py | `--days 120`; SETTINGS comment = what each setting taught |

## 2b. Habits that run by themselves (12/27)
Rule: one right answer every time = a script; needs judgment = a habit. Nothing here has to be remembered, except the last row.
| habit | runs when | what it does |
|---|---|---|
| before-launch check, gpu/launch_check.py | every bp_terrain.py run, before the world loads | no start without both bets, enough memory and disk, no local model, one bond run at a time, nothing on the system drive. Needs `--study PAGE` (a page with both bets; "no bet" from Jay counts) or `--no-bets "why"`; `--start-anyway "why"` skips it |
| speed log, gpu/speed_log.py | every bp_terrain.py run | a row in runs/speed-log.csv (version, switches, ms a step) and one line: as usual, SLOWER, or what a new switch costs |
| after-run check, gpu/run_check.py | end of every bp_terrain.py run | valid, all days, files and films there, inside runs/; says what the study page still needs. Again by hand: `python -B gpu/run_check.py FOLDER/NAME`; `--unfiled` lists studies without a result |
| crowds at the cube's edges, gpu/edge_check.py | end of every bp_terrain.py run (a line in the after-run check), and gpu/test_edge_check.py in the check suite | says PILED UP when creatures gather along the edges where the faces' directions turn. Only reads the save, processor only. By hand, with numbers: `python -B gpu/edge_check.py SAVE [SAVE ...]` |
| bets first, gpu/study_page.py | gene_report.py | the numbers of a run with a study page stay closed until both bets and "What Jay saw" are written, and when a bet changed after the start; `--open-anyway "why"` is kept with the run |
| release due, change list, tidy-up, tools/push_notes.py | every push of main (git-hooks/pre-push) | notes only, never a block or a delete. By hand: `--release`, `--tidy` |
| signed release tag, tools/release_tag.py | a push of a version tag (git-hooks/pre-push), and the local guard before a release is published | refuses a tag without a good SSH signature, or one that differs on GitHub. By hand: `python -B tools/release_tag.py TAG` |
| **pointer** | a new study | start its page with `python -B gpu/study_page.py --template` |
| **pointer** | a new script that reads a run's numbers | first line: `study_page.require_open(["FOLDER/NAME"])`. The csv files themselves are not locked |
Hooks: `git config core.hooksPath git-hooks` once per checkout; then the hooks are always the repo's own, no copying.

## 2c. For other projects too (12/29): not tied to Kinmere
Copy the file, or point at one shared copy, and do what the last column says.
| tool | what it does | switch it on elsewhere |
|---|---|---|
| tools/session_tokens.py | warns Claude at 12 and 15 million tokens to write a handoff for a fresh session; sends nothing, keeps numbers only | in that project's `.claude/settings.local.json`, under hooks, UserPromptSubmit: `python -B "<FOLDER>/session_tokens.py" --hook --state "<FOLDER>/state"`. The count of one session: `python -B session_tokens.py FILE.jsonl` |
| hookify-tell-claude.local.py (only on the PC, in Kinmere's .claude folder) | passes the text of local hookify rules on to Claude, which Hookify itself does not do | copy it and the `hookify.*.local.md` rules you want into that `.claude` folder; PreToolUse entry as in Kinmere's `settings.local.json`. The rule about the failing drive fits every project |
| PROJECTS/gemini-review.ps1 | a second opinion on a commit from Gemini, free tier | keep it in a subfolder of the repo, set GEMINI_API_KEY, `-Range HEAD`. Its prompt says what Kinmere is (near line 185): change that text |
| proofwork/guard_run.py | runs a command and stops it when free memory gets low, or after a time limit | copy; `python -B guard_run.py [--floor GB] [--limit SECONDS] -- <command>` |
| tools/watch_file.py | waits until a file appears and stops growing, cheaper than asking again and again | copy; `python -B watch_file.py "<pattern>" --new-only --timeout 7200` |
| tools/release_tag.py | refuses a release whose tag is not signed with the SSH key | copy; `python -B tools/release_tag.py TAG`, or call it from a pre-push hook as git-hooks/pre-push does |
| tools/push_notes.py | says when a release is due and lists merged branches and leftovers; changes nothing | copy; needs a CHANGELOG.md laid out like ours; call it from a pre-push hook, or `--release`, `--tidy` by hand |
| git-hooks/commit-msg | blocks a commit without the Claude and Team Sylas tags | copy the folder's file, then `git config core.hooksPath git-hooks`. pre-commit and pre-push hold Kinmere's own rules: take only the parts you want |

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
