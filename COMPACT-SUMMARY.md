# Kinmere - compaction handoff (restructured 2026-12-11 at the v0.5 housekeeping pass; previous 2026-12-09)
READ ORDER after a compaction: (1) this file top to bottom, (2) KINMERE-DOCKET.md when planning, (3) the tail of
NK-NOTES.md (the detailed log). Old versions (stacked STATUS lines + history): archive/COMPACT-SUMMARY.ARCHIVE-2026-12-11.md
and archive/COMPACT-SUMMARY.ARCHIVE-2026-12-09.md - read only if an old detail is needed.
HOW TO UPDATE: REPLACE section 1 (at most 3 '- STATUS ' lines: fold older ones into the NOW text or NK-NOTES; the memory
linter flags more); durable rules -> 2-3, lessons -> 5; step-by-step history -> NK-NOTES.md log lines, not here.
TIMESTAMPS: never typed by hand -- use <CODER-BENCH>/prompts/stamp.py INSIDE the writing command (or
the placeholder NOW in double curly braces + stamp.py --fill <file>; never write that placeholder literally in rule text).

## 1. NOW (replace this whole section at every checkpoint)
Updated 12/11 ~6:1x AM (session since 12/10 evening). Usage: weekly <n>%, 5-hour <n>% (5:42 AM). Effort High.
- WHERE: WORKTREE <KINMERE>/.claude/worktrees/kinmere-fresh-session-e13eb4 (branch
  claude/kinmere-fresh-session-e13eb4). Owner commits there with Claude's paste-ready Set-Location command (+ Co-Authored-By
  line); then Claude, in the main checkout <KINMERE>: git merge --ff-only
  claude/kinmere-fresh-session-e13eb4 -> git push origin main -> curl https://github.com/JaytheEternal/K1N-M3R3 = 404.
- REPO: main == origin/main == 77f1e47 = v0.5 SHIPPED (brains ON by default; impact study runs/IMPACT-STUDY.md; timelapse
  gpu/timelapse.py + MP4; watchdog compacting=FATAL; runner kill-race fix). Suite 20/21 + known-flaky headless_gpu.
- HOUSEKEEPING PASS 12/11 (Owner OK ~6 AM): DONE = code_lint.py + mem_lint.py proven (10/10, 8/8) + INSTALLED in
  coder-bench/tools; memory restructured (this file 29.6 -> 15.5 KB, NK-NOTES 113 -> 24 KB, old parts in archive/);
  9 open items gathered in the docket. Owner OK'd the tidy table -> done (6 copies deleted, 4 items to
  archive/v0.5-tidy/; awaiting his commit + push); rules on trial -> permanent; briefs add "Rerunning an unchanged test
  is not a try..." (runbook sec 6 item 8). 004d3ad pushed (housekeeping memory + linters).
- AFTER THE COMPACT: the Owner sends a usage screenshot + a question on how effective the housekeeping was (answer
  with numbers: summary 29.6 -> 15.5 KB, NK-NOTES 113 -> 24 KB, mem_lint 0 findings, code_lint 20 -> 10 after tidy = 6 frozen tests + frozen import pair kept + 2 imports to fix).
  Next session: PONDER the briefs/ bloat (docket), the 2 unused-import fixes (small Qwen4 job), then BRAIN-SIZE STUDY.
- NEXT: BRAIN-SIZE STUDY (Owner: balance speed vs brain size, LEAN TOWARD SIZE): H16/H32/H64/H96-128 on the Owner world,
  steps/s + VRAM + do the impact-study separations hold. Brains H64 = ~85 steps/s vs ~410 without.
- CREDITS: 2 Duet full resets, expire Dec 15 11:59 PM EST: #1 at weekly <n>% (likely Fri), #2 Mon evening.
- OPEN OWNER ITEMS: M1N1 brains default (docket); briefs/ bloat idea (docket, ponder together).

## 2. HARD RULES (Owner)
- Work ONLY in <DEV-ROOT>\Documents\deepseek-harness\Kinmere (from 12/9 the session itself starts here).
  Kinmere memory = this file + NK-NOTES.md + KINMERE-DOCKET.md; NEVER the shared bot memory folder.
- The Owner decides everything and COMMITS (Claude never commits). Claude gives a paste-ready commit command at each
  passing job, then PUSHES after every Owner commit and checks the anonymous view = 404 (private repo
  github.com/JaytheEternal/K1N-M3R3, branch main, MIT 'Jay the Eternal'; gh = "/c/Program Files/GitHub CLI/gh.exe").
  Ask before irreversible repo actions (delete, make public, rename, revert a worker's change).
- Local models write ALL sizeable Python and WGSL. Claude writes specs, briefs, reviews, docs, and small run/check
  scripts; Claude may do mechanical file setup (placeholders, copies, assembling proven pieces) and add a missing
  proof check when planted bugs expose a gap in Claude's own spec.
- Retry ladder: try 1-2 whole job, try 3 = the job split into smaller pieces (local team), then Sonnet/Haiku or Claude,
  whichever costs less usage.
- PROOF RULE (Owner 12/9): claims (AI or human) count only when tested; every check must be able to fail. When Claude
  disagrees, Claude TESTS it. Picture checks must call the REAL code and compare with physics.
- Never read .env/keys/credentials; never print a key (UNSLOTH_API_KEY only into a process variable). No downloads/
  installs/GPU model loads without OK, EXCEPT the MCP free-use tools studio_status, list_models, plan_load, load_model,
  unload_model, chat, cancel. Other Studio tools (e.g. download_model): ask every time.
- Never touch ACLs/admin/blocked folders (<UNSLOTH-DIR>, Ollama, "DONT LOOK HERE"); never edit the bot repo or the
  fine-tune project. Shared files (runbook, coder-bench): change only the needed lines, back up before rewriting, tell
  the Owner. Runbook = rules EVERY window follows; Kinmere-only practice (spec review, reviewer lineup, proofs) lives
  in KINMERE-DOCKET + NK-NOTES (Owner 12/11).
- Owner is not a coder: paste-ready commands (one per powershell block) or numbered clicks. Every technical result =
  table technical | value | plain English. Explanatory style with Insight blocks. Report own slips openly. SPEAK UP
  about choices and blockers (Owner 12/11: "don't be afraid to speak up"); when blocked, ASK.
- !!! END OF DAY (Owner 12/10): before the Owner logs off, REMIND him to screenshot usage (5-hour + weekly); at session
  start ask for one too. Late sessions: one gentle bedtime reminder.
- Usage: the WEEKLY limit matters; the 5-hour one only for not stopping work. Delegate to the local team.
- Science partnership: translate the Owner's real-world ideas into accurate sim physics; correct facts gently.
- Snapshots: every milestone -> snapshots/NN_date_milestone/ + row in snapshots/PROGRESS.md + SendUserFile (file cards
  are the Owner's preferred way to watch along: timelapse MP4s, pictures, reports).
- EFFORT (Owner 12/9): assume the effort shown in the Owner's latest usage screenshot. Routine runs/logs = medium, specs
  + GPU/maths reviews = high, big architecture calls = max. Say when to switch.
- MEMORY FIRST (Owner 12/9): memory/rules/protocol work comes before project work. No 'Continue in project' (Projects Beta).
- PRODUCT (Owner 12/11): the shipped viewer has BRAINS ON by default (--brains 0 = the control group; recorder and
  timelapse keep default 0). CPU/GPU co-development ENDED at v0.5: the CPU sim is FROZEN (answer key for what it has);
  new features are GPU-only and need other proof anchors (energy ledger, bit-exact replay, brute-force tiny worlds,
  planted bugs). Public idea: CPU sim ships separately as K1N-M3R3-M1N1.
- TABLE ACCURACY is extremely important to the Owner: every run (also killed/stopped) has a runs.csv row.
RULES ON TRIAL -> PERMANENT (Owner 12/11 after the audit): stamp.py timestamps, Qwen3.8 proof writer, co-author line,
  junk-delete OK. New rules start on trial again: at each housekeeping audit report used? helped? confused?
CURRENT LOCAL-TEAM WORKFLOW (FLIP, default since 12/11; details runbook sec 5-6 + NK-NOTES):
  spec (Claude; ~10 s PROBE for anything comparing runs or testing a limit; name exact edge values) -> Qwen4 spec
  review inside its batch (spec + WHOLE functions it touches, "AT MOST 5, most serious first"; gpt-oss-64k medium as a
  2nd reviewer for BIG/high-stakes specs only, tune its prompt to cut false alarms) -> Claude fixes the spec -> Qwen4
  codes from the spec -> Qwen3.8 writes the proof FROM THE SPEC without reading the code (no file reads on 32K, write in
  parts) -> mutate.py planted bugs judge the proof (a miss = usually Claude's spec gap: add the check) -> install.
  ALL local work BATCHED BY MODEL (-KeepLoaded on every job but the last); the FULL suite (-CheckCmd) once, on the last
  job of a batch. Every brief ends with the SPEC PROBLEM line (linter enforces). The job watchdog kills doomed runs.
  The local team also writes TOOLS for Claude (linters, wrapper, watchdog) to remove variance. 'Don't suffer in
  silence': when the workflow gets bothersome, say so and brainstorm a fix. The Owner may ask 'how is the local setup
  going?': answer with an honest table.
HOUSEKEEPING (Owner 12/10): the CODE gets the same periodic care as the memory (economical to read and write, for a
  human AND for Claude, not overbuilt). One HOUSEKEEPING PASS = (a) memory audit + (b) code tidy: list old/unneeded
  tests, dead code, superseded *.CC1/*.SNAP1/*.TW copies, stray scripts, stale briefs/runs; table per item (keep /
  archive / delete + why); Owner OKs the list; deletions via the Owner's commit (frozen-test copies only after the code
  they guard is retired). WHEN: at each version boundary or when a file/folder feels hard to read; never mid-experiment.
- CO-AUTHOR (Owner 12/9: "we're a team"): EVERY commit command ends with
  -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>". Commits before 1d17f3b lack it; never rewrite history
  for it unless the Owner asks. "Sylas" = TEAM SYLAS (Owner + local team + all Claude-Project variants); no separate
  Qwen4 credit line. Cloud Council = brainstorm/research advisors, not contributors.
- JUNK (Owner 12/9): Claude may delete junk files (worker leftovers, stray scratch scripts) without asking; look first,
  say what went. Generated output folders go in .gitignore instead (gpu/snaps/, saves/, proofwork/).
- Owner setup note: start Unsloth Studio BEFORE Claude (the MCP link connects only at session start).

## 3. RECIPES
- EVERY LOCAL JOB = ONE wrapper call (lint first, busy/Studio check, book, run with the watchdog, -TestCmd, optional
  -CheckCmd, after-run, release, unload):
  & "<DEV-ROOT>\Documents\coder-bench\prompts\run-job.ps1" -Window KINMERE -PromptFile <brief> -WorkDir <folder>
    -Label <label> -Model qwen4-64k|qwen3.8-27b-32k -MaxTurns N -TestCmd "python -B <x>" -StallMinutes 14 -MaxMinutes N
    [-CheckCmd "python -B run_checks.py"] [-KeepLoaded] [-FreezeTest <test>] -Note "<..>"
  Batches = a .ps1 in proofwork/ (see proofwork/batch-1211b.ps1: booking helpers Add-BookLine/Remove-BookLine keep the
  BOM + CRLF; a review_call step between jobs books its own line). Last line per job: JOB <label> DONE exit N.
- PLANTED BUGS: python -B <CODER-BENCH>/tools/mutate.py --dir <folder> --test "python -B <test>"
  --ok "<OK line>" --mutants proofwork/mutants-<job>.txt  (format === MUTANT name (file) === / OLD: / NEW:).
- SPEC REVIEW: python -B <CODER-BENCH>/prompts/tools/review_call.py --model qwen4-64k --prompt-file
  <f> --max-tokens 12000 --timeout 1800 --out <f> (key into the process env only).
- LINT a brief by hand: python -B <CODER-BENCH>/tools/brief_lint.py <brief> --model <alias>.
- CHECK SUITE: cd gpu; python -B run_checks.py [--only a,b] (21 checks, ~4 min; headless_gpu = known flaky).
- HOUSEKEEPING LINTERS (report only, never change files): python -B <CODER-BENCH>/tools/mem_lint.py
  --root . --memory <HOME>/.claude/projects/<PROJECT-MEMORY>/memory --also
  <WORKSPACE> --also <CODER-BENCH>   (run before each checkpoint: 0 findings = good) and
  python -B <CODER-BENCH>/tools/code_lint.py --root .   (COPY / DEAD / IMPORT / PARSE).
- BRIEFS: self-contained (no "read the spec"); paste exact snippets/APIs; "edit ONLY <file>"; write in parts of <= 150
  lines (with the WHY); never { and " together; no backslashes in proof files; the ONLY command they may run.
- REVIEW PANEL (DeadLeagueBot method, for big code reviews): reviews/<job>/build_prompts.py + run-panel.ps1 (gpt-oss-64k
  medium 12000, gemma4-12b-64k 16000, ministral-3-8b-32k 4000); log claims in coder-bench\prompts\REVIEWER-FINDINGS.csv.
- GPU BOOKING: Claude-Handoffs\GPU-BOOKING.md, one line per window, UTF-8 BOM + CRLF. Own line only; never unload another
  window's model; big sim runs (impact/brain studies) need ALL LLMs unloaded and a booked line ('none (sim)').
- WGSL 64-bit: u32 -> i64 only via u64; shift amounts u32; literals li/lu; no early return before a barrier; 2-D
  dispatch index gid.y*(groups_x*256)+gid.x; explicit layouts need BufferBindingType.read_only_storage for every
  var<storage, read>; layout "auto" = each entry point uses exactly its bindings.
- SHELL TRAPS: the Bash tool eats backslashes (even in quoted heredocs) -> Edit/Write tools for text with backslashes;
  never PS 5.1 Get/Set-Content on non-ASCII files; Python edits of CRLF files: open 'rb', keep the endings; shared
  files = append own lines only; runs.csv only via run-local-agent.ps1 (or a marked BACKFILLED row).

## 4. FILES + FROZEN TESTS (cmp file vs .TW.py before trusting any result)
- Globe: gpu/globe_geom.py (G1), globe_cpu.py (G2 answer key, FROZEN feature set since v0.5), field_globe.wgsl (J1),
  particles_globe.wgsl (J2), globe_gpu.py (J4 GpuGlobe), snap_globe.py + globe_colors.py (pictures), budget_globe.py (G6),
  check_globe_wgsl.py. Spec: specs/SPEC-G1-globe.md v0.2.4 (copy gpu/SPEC-G1-globe.md must stay identical).
- v0.5: brain.py + brain.wgsl, savegame.py (format 2 keeps brains), rewind.py, baseline_run.py (recorder), timelapse.py,
  viewer.py (--brains default 1). Spec: specs/SPEC-v0.5-brains.md.
- Frozen: test_globe_geom.TW.py 5738a0ad; test_globe.TW.py 34e3b686 (T7-T12); test_field_globe.TW.py 6f8b5c38;
  test_cross_globe.TW.py 6f12a0b1; flat world: test_field.TW.py, test_world.TW.py.
- Records: LOCAL-TEAM-SCORECARD.md (row per job), runs/ (recorder years + REPORTs + IMPACT-STUDY.md), reviews/, briefs/.
- Cleanup candidates: see the housekeeping code-tidy table (12/11 pass).

## 5. LESSONS (short; details in NK-NOTES)
- Planted bugs mostly expose CLAUDE's spec gaps (c1 edge 128, D3 header, watchdog thinking reset, timelapse strip/
  equal heights/even frames): before sending a proof spec, ask "what wrong code would still pass these checks?".
- 32K proof writers die from THINKING, not reading: one turn of 16-28K thinking tokens. Guards: open no files, write in
  parts, the watchdog. MAX_THINKING_TOKENS is NOT honored by our stack (probe 12/11).
- The agent SDK compacts reactively on overflow; on our local models that always fails -> watchdog FATAL at once.
- Workers invent APIs when the brief is silent -> paste exact snippets. Workers may "fix" the wrong file -> "edit ONLY".
- Symmetric / equal-size test cases hide bugs (identity frames, equal pair heights): use asymmetric cases.
- My own checks must call the worker's real code, not my re-typed formula.
- Check our own files before answering what is planned.

## 6. POINTERS
- !!! HANDBOOK = <HANDOFFS>/ENVIRONMENT-RUNBOOK-V2.md (shared by all windows; V2 wins over
  V1). NEVER read it whole: grep '^## ' for the outline, then Read ONLY the section the moment calls for:
    new job / roles unsure -> 2 | loading models, Studio errors -> 3 | model lineup -> 4 | worker runs, wrapper,
    watchdog, batches -> 5 | brief recipe -> 6 | after-run logging, shared files -> 7 + 0
  Our section 3 is the Kinmere short form; if they disagree, the handbook's newer line wins: tell the Owner.
- KINMERE-DOCKET.md = ideas/plans/decisions (Owner decisions are dated lines in section 9).
- NK-NOTES.md = detailed log (append a dated line after each step); older log lines in archive/.
- RELEASE-IDEAS.md = forward-thinking release ideas (exe packaging, team GitHub org, M1N1); read when release work starts.
- snapshots/PROGRESS.md = picture milestones. <HANDOFFS>/THREE-WINDOW-PLAN.md = window
  coordination.
