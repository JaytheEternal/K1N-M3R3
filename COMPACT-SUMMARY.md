# Kinmere - compaction handoff (restructured 2026-12-11 at the v0.5 housekeeping pass; previous 2026-12-09)
READ ORDER after a compaction: (1) this file top to bottom, (2) KINMERE-DOCKET.md when planning, (3) the tail of
NK-NOTES.md (the detailed log). Old versions (stacked STATUS lines + history): archive/COMPACT-SUMMARY.ARCHIVE-2026-12-11.md
and archive/COMPACT-SUMMARY.ARCHIVE-2026-12-09.md - read only if an old detail is needed.
HOW TO UPDATE: REPLACE section 1 (at most 3 '- STATUS ' lines: fold older ones into the NOW text or NK-NOTES; the memory
linter flags more); durable rules -> 2-3, lessons -> 5; step-by-step history -> NK-NOTES.md log lines, not here.
TIMESTAMPS: never typed by hand -- use <CODER-BENCH>/prompts/stamp.py INSIDE the writing command (or
the placeholder NOW in double curly braces + stamp.py --fill <file>; never write that placeholder literally in rule text).

## 1. NOW (replace this whole section at every checkpoint)
Updated 12/12 2:3x AM. Usage: weekly <n>%+, 5-hour window from 12:30 AM. Effort HIGH (Owner: Max burned the
5-hour limit while AFK -> Max only for short named design bursts; memory effort-pacing.md). Ultracode stays OFF.
- WHERE: WORKTREE <KINMERE>/.claude/worktrees/kinmere-fresh-session-e13eb4 (branch
  claude/kinmere-fresh-session-e13eb4). Owner commits there with Claude's paste-ready Set-Location command (+ Co-Authored-By
  line); then Claude, in the main checkout <KINMERE>: git merge --ff-only
  claude/kinmere-fresh-session-e13eb4 -> git push origin main -> curl https://github.com/JaytheEternal/K1N-M3R3 = 404.
  AFTER EACH PUSH: write the pushed hash into this section (the pre-commit hook warns at the next commit otherwise).
- REPO: last pushed 406f9e3 (brain-size study Phase A + Phase B cap H128), anon 404. UNCOMMITTED: FAIR (CLOSED, below) + notes -> Owner commit.
- WEEKEND 12/11-12/13 (bot window status via Owner, 8:15 PM): DeadLeagueBot v1.1 launches Sun 12/13 -> BOT has the
  GPU booked through Sunday night (GPU-BOOKING.md line "BOT"; released between batches when idle): NO model loads
  here unless the Owner says. Burn weekend (reset 3 of 3 left, expires 12/15): Claude SUBAGENTS allowed this weekend
  (Owner OK, lifts the no-subagents rule for now); stop starting NEW ones once the 5-hour bar passes ~<n>% (get_usage);
  aim ~60-70% of each 5-hour window incl. overnight AFK. Local-team FLIP jobs wait for the GPU (or a subagent does them).
- BRAIN-SIZE STUDY (runs/BRAIN-SIZE-STUDY.md = design, probe, Phase A results): bigger S0 brains are LOUDER, not
  smarter (memory-loop gain ~73.6*sqrt(H)/512 crosses 1 at H~49; tested proofwork/gain_probe.py). Year time law =
  51,600 x (4.4 ms + 0.83 ms per KB of brain). H96 = biggest the Owner world fits (4 x 2 GiB buffers).
- PHASE B (raise cap to H128) CODED + PROVEN FIRST TRY (batch g, 12/11 7:42 PM): Qwen4 91 s 15 t (brain.py assert,
  brain.wgsl think workgroup __WG__ = max(64, H), xi/hi/hni sized I/H, guarded sense load; selftest + 96/128),
  Qwen3.8 proof gpu/test_brain_big.py BRAIN BIG OK 276 s 5 t. CLOSED 12/11 7:58 PM: planted bugs 7/7 first try,
  endings LF unchanged, suite 21/22 + flaky (test_brain_big auto-discovered), scorecard row. Pushed 406f9e3.
- OWNER DECISION 12/11 7:43 PM: OPTION B = SIZE-FAIR WIRING as a WORLD OPTION, off by default (today's worlds and
  saves unchanged): new brains start with memory (W_hh) and output (W_out) weights scaled by size so every H starts
  at the same loop gain (proposal 0.9; i8 caps H16 at 0.57). Changes randomize() on GPU + CPU (bit-exact proof).
  SPEC WRITTEN 12/11 PM: proofwork/spec-FAIR.txt (probe fair_probe.py: brain_gain 90 -> H48..H128 all gain 0.95,
  push 18-21; H16/H32 capped = today). Owner OK: globe_cpu.py pass-through allowed. ROUTE (Owner 8:5x PM): Claude
  SUBAGENTS this weekend (Sonnet codes from spec-FAIR.txt; a separate subagent writes the proof from the spec only;
  planted bugs; GPU proof check only in a BOT "idle until" gap).
  FAIR CPU HALF DONE 12/12 12:3x AM: Sonnet coder (6 files ~40 lines, smoke OK, diff = spec), Sonnet proof
  gpu/test_brain_fair.py from spec only (BRAIN FAIR CPU PART OK first run; gain90 H64/96/128 = 0.95/0.95/0.94),
  CPU planted bugs 13/13 (proofwork/mutants-FAIR-CPU.txt). GPU HALF DONE 12/12 2:26 AM in a BOT idle gap: BRAIN
  FAIR OK (GPU==CPU gain 90/57/200 x H16-128, GpuGlobe), selftest OK, GPU planted bugs 6/6; one test fix = MY brief
  error (check4 per 40 -> 5 blocks > 4; now 50). Suite 22/23 + flaky headless_gpu. FAIR CLOSED -> Owner commit.
  S1 SCALE DONE (slope_probe.py): sense = clamp(d >> 10, -127, 127), slots 1-2. Then PHASE C = S1 food-slope sense (GPU-only feature -> brute-force proof:
  read field + creatures back, compute the sense in numpy), random brains, H64 vs H96 with size-fair wiring ON.
  Future speed job: think only living slots (~25%).
- M1N1: branch cpu-sim (= dea7f25) + private repo github.com/JaytheEternal/K1N-M3R3-M1N1 (anon 404). NO action until
  the Owner says (5-step plan in the docket).
- OPEN: KINMERE-DOCKET.md mixed line endings (next housekeeping); someday: local orchestrator = run TRIAGE (docket).

## 2. HARD RULES (Owner; trimmed 12/11 - old full text + history: archive/COMPACT-SUMMARY.HARD-RULES.ARCHIVE-2026-12-11.md)
- PLACE: work ONLY in the Kinmere folder. Kinmere memory = this file + NK-NOTES.md + KINMERE-DOCKET.md; NEVER the shared
  bot memory folder.
- OWNER DECIDES + COMMITS (Claude never commits): paste-ready commit command ending with -m "Co-Authored-By: Claude
  Opus 5.5 <noreply@anthropic.com>" + (when the commit holds LOCAL-TEAM work: code, proofs, reviews by local models)
  -m "Co-Authored-By: Team Sylas <368143261+teamsylas-local@users.noreply.github.com>" (account teamsylas-local, Owner
  12/12; names of the models go in the message/CREDITS). BOTH trailers in ONE last -m, joined by PowerShell `n (git reads
  trailers only from the final paragraph); after each Owner commit Claude pushes and checks the anonymous view = 404 (recipe
  sec 3). Ask before irreversible repo actions (delete, make public, rename, revert a worker's change).
- LOCAL MODELS write ALL sizeable Python and WGSL. Claude writes specs, briefs, reviews, docs, small run/check scripts,
  mechanical file setup, and a missing proof check when planted bugs expose Claude's own spec gap. Retry ladder: tries
  1-2 whole job, try 3 = split into pieces, then Sonnet/Haiku or Claude (whichever costs less usage).
- PROOF RULE: claims (AI or human) count only when tested; every check must be able to fail; when Claude disagrees,
  Claude TESTS it; picture checks call the REAL code and compare with physics.
- SECRETS + INSTALLS: never read .env/keys/credentials; never print a key (UNSLOTH_API_KEY only into a process
  variable). No downloads/installs/GPU model loads without OK, EXCEPT the MCP free-use tools studio_status, list_models,
  plan_load, load_model, unload_model, chat, cancel. Other Studio tools: ask every time.
- OFF LIMITS: ACLs/admin/blocked folders (<UNSLOTH-DIR>, Ollama, "DONT LOOK HERE"); the bot repo; the fine-tune project.
  Shared files (runbook, coder-bench): change only the needed lines, back up before rewriting, tell the Owner.
  Runbook = rules EVERY window follows; Kinmere-only practice lives in KINMERE-DOCKET + NK-NOTES.
- TALKING TO THE OWNER (not a coder): paste-ready commands (one per powershell block) or numbered clicks; every
  technical result = table technical | value | plain English; Explanatory style; report own slips openly; SPEAK UP
  about choices and blockers; when blocked, ASK.
- USAGE: the WEEKLY limit matters (5-hour only for not stopping work). Session start: ask for a usage screenshot;
  before he logs off: remind him to screenshot; late sessions: one gentle bedtime reminder. Effort = what his latest
  screenshot shows (routine = medium, specs + GPU maths = high, big architecture = max; say when to switch).
- TABLE ACCURACY is extremely important: every run (also killed/stopped) gets a runs.csv row.
- MEMORY FIRST: memory/rules/protocol work before project work. Housekeeping pass at each version boundary (sec 3).
  We never ignore our own tools: a tool people ignore = re-evaluate / repurpose it (Owner 12/11).
- CPU sim FROZEN since v0.5 (answer key for what it has); new features are GPU-only and need other proof anchors
  (energy ledger, bit-exact replay, brute-force tiny worlds, planted bugs).
- JUNK: Claude may delete junk (worker leftovers, stray scratch scripts) without asking; look first, say what went.
  Generated output folders go in .gitignore.
- New rules start ON TRIAL: at each housekeeping pass report used? helped? confused?
- Science partnership: turn the Owner's real-world ideas into accurate sim physics; correct facts gently.

## 3. RECIPES
- LOCAL-TEAM WORKFLOW (FLIP; details runbook sec 5-6): spec (Claude; ~10 s PROBE for anything comparing runs or testing
  a limit; exact edge values) -> Qwen4 spec review inside its batch (spec + WHOLE functions it touches, "AT MOST 5, most
  serious first"; gpt-oss-64k medium 2nd reviewer for BIG specs only) -> Claude fixes the spec -> Qwen4 codes -> Qwen3.8
  writes the proof FROM THE SPEC (no file reads on 32K, write in parts) -> mutate.py planted bugs judge the proof (a miss
  = usually Claude's spec gap) -> install. Batch by model (-KeepLoaded on all jobs but the last); full suite once at the
  end. Every brief ends with the SPEC PROBLEM line. Workflow bothersome -> say so. "How is the local setup going?" ->
  honest table.
- HOUSEKEEPING PASS (version boundary or a file feels hard to read; never mid-experiment): (a) memory audit + mem_lint,
  (b) code tidy + code_lint -> table keep/archive/delete + why -> Owner OKs -> deletions via his commit (frozen-test
  copies only after the code they guard is retired). Useful-but-outdated text goes to archive/, not deleted.
  Also: move the shipped version's briefs to archive/briefs/<version>/ and rerun python -B briefs/make_index.py.
- SNAPSHOTS: each milestone -> snapshots/NN_date_milestone/ + row in snapshots/PROGRESS.md + SendUserFile.
- REPO: private github.com/JaytheEternal/K1N-M3R3 (main); gh = "/c/Program Files/GitHub CLI/gh.exe". Owner setup: start
  Unsloth Studio BEFORE Claude (the MCP link connects only at session start).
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
  python -B <CODER-BENCH>/tools/code_lint.py --root .   (COPY / DEAD / IMPORT / PARSE; code_lint_keep.txt = kept on purpose,
  every line needs a reason). mem_lint --now-check = section 1 names the last non-memory commit (the hook runs it).
- BRIEFS: self-contained (no "read the spec"); paste exact snippets/APIs; "edit ONLY <file>"; write in parts of <= 150
  lines (with the WHY); never { and " together; no backslashes in proof files; the ONLY command they may run.
- REVIEW PANEL (DeadLeagueBot method, for big code reviews): reviews/<job>/build_prompts.py + run-panel.ps1 (gpt-oss-64k
  medium 12000, gemma4-12b-64k 16000, ministral-3-8b-32k 4000); log claims in coder-bench\prompts\REVIEWER-FINDINGS.csv.
- GPU BOOKING: Claude-Handoffs\GPU-BOOKING.md, one line per window, UTF-8 BOM + CRLF. Own line only; never unload another
  window's model; big sim runs (impact/brain studies) need ALL LLMs unloaded and a booked line ('none (sim)').
  BOT line saying 'IDLE since' / 'idle until' = GO (Owner 12/12 2:3x AM, agreed with the bot window): short Kinmere
  sim runs (no model, ~1-2 GB, <=5 min) start AT ONCE: studio_status nothing loaded -> book own line -> run -> release.
  Do NOT wait for the BOT line to vanish. 'ACTIVE' or a model loaded = wait (watcher: grep -E 'IDLE since|idle until').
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
- Records: LOCAL-TEAM-SCORECARD.md (row per job), runs/ (recorder years + REPORTs + IMPACT-STUDY.md), reviews/, briefs/ (current
  work only; briefs/INDEX.md lists ALL briefs, old ones in archive/briefs/<version>/; rebuild: python -B briefs/make_index.py).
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
- A proof writer killed by the watchdog may still have written a COMPLETE file: run it before retrying (12/11).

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
