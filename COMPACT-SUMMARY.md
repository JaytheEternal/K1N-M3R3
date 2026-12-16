# Kinmere - compaction handoff (restructured 2026-12-11 at the v0.5 housekeeping pass; previous 2026-12-09)
READ ORDER after a compaction: (1) this file top to bottom, (2) KINMERE-DOCKET.md when planning, (3) the tail of
NK-NOTES.md (the detailed log). Old versions (stacked STATUS lines + history): archive/COMPACT-SUMMARY.ARCHIVE-2026-12-11.md
and archive/COMPACT-SUMMARY.ARCHIVE-2026-12-09.md - read only if an old detail is needed.
HOW TO UPDATE: REPLACE section 1 (at most 3 '- STATUS ' lines: fold older ones into the NOW text or NK-NOTES; the memory
linter flags more); durable rules -> 2-3, lessons -> 5; step-by-step history -> NK-NOTES.md log lines, not here.
TIMESTAMPS: never typed by hand -- use <CODER-BENCH>/prompts/stamp.py INSIDE the writing command (or
the placeholder NOW in double curly braces + stamp.py --fill <file>; never write that placeholder literally in rule text).

## 1. NOW (replace this whole section at every checkpoint)
Updated 12/15 11:21 PM (after Study A); rewritten 12/15 8:23 PM (Owner awake and watching; previous NOW: archive/COMPACT-SUMMARY.before-sa-1215.md). BURN MODE until
12/15 11:59 PM (last WEEKLY reset credit; Owner presses it when the weekly bar hits <n>%; never run the 5-hour bar to <n>%);
from 12/16 LEAN until the Sun 12/20 11 PM weekly reset (memory usage-pacing-dec-2026; auto-compact 300K; check both bars).
- OWNER DIRECTION 12/15 (in force): ONE TRACK (world groundwork: chemistry -> poison -> Study A -> by-product BP-1); brain v2
  PARKED. Owner WATCHES live, plain English before/after, decisions as short tables with my pick first, he decides. Local
  team writes all code, one review per change. DETECT FIRST. Pictures early. CS reviews every spec BEFORE work begins.
  Predictions in the spec BEFORE a run; registered designs run as registered. Design value: EVOLUTIONARY FREEDOM (memory).
- START: PREFLIGHT.md + TRACKS.md. Workflow rules = runbook 1A ONLY; CS = PARTNERS.md (NEW CS CHAT 9d297766..., see there).
- WHERE: this worktree (branch claude/kinmere-memory-scripts-a21d8f). Owner WANTS to move work to the MAIN checkout/branch
  (worktree copies are hard for him to track); do it at a quiet point (e.g. while long runs go): Owner commits here, Claude
  merges ff-only into main in the main checkout, then repoint paths (tools/watch_file, PARTNERS, inbox README, NOW).
- REPO: branch = d31c7cc, NOT pushed (main = 6921bc0). Uncommitted ~200 entries (poison, ALL of Study A, BP-1 spec, tools
  fix). 12/16 ~12:10 AM: Owner ran the commit but it DID NOT LAND (HEAD still d31c7cc, nothing on any branch) - re-run the
  same paste-ready commands (Claude gave them 12/15 late; they are in the last chat turn) from THIS worktree folder.
- STUDY A (spec proofwork/spec-SA.txt v2 = THE record: Owner decisions, M1-M8, Part 2, predictions, STEP 1 RESULT):
  * CODE INSTALLED in gpu/ 12/15 8:23 PM: tox_on + tox_hz16/mk16/tc16 + chem_mut16/size/jump16 (globe_cpu, chem_world founders
    tau, particles_globe.wgsl req_of/mutate_genes/costs, globe_gpu 152-byte totals + harm_out/toxused_out/made_out/tolcost,
    savegame). Smoke gpu/sa_smoke.py (4 fingerprints = off is byte-identical); proof gpu/test_sa.py A1-A9 + A3b/A6b/A7d,
    planted 19/19; code review CODE OK; run_checks 37/38 (flaky headless_gpu) after a B-rule edit of test_globe (4 GPU-only
    keys excluded, as PZ). Backups: proofwork/sa/before-install/.
  * RUNNER proofwork/sa/sa_run.py (NOT yet in gpu/): arms, rows every 179 steps (classes M/X/R/S, class x habitat, toxin by
    habitat, D + corr(w3,tau), break-even terms), titration + pick + costs; selftest R1-R7, planted 16/16 (2 Claude spec-gap
    checks added). Class letters: M = maker AND tolerant, X = maker only, R = tolerant only, S = neither.
  * TITRATION DONE (spec STEP 1 RESULT, snapshots/sa-titration-w3-tau.png, PROGRESS #20): hz_mid 128; tc16 6287, mk16 26070.
    At the placeholder make cost toxin-making collapsed at every hz; tau not monotone in hz (hz 512 race).
  * MAIN GRID DONE (24 runs clean) + REPORT (spec-SA STEP 2 RESULT = the record): PERSIST/COEXIST/CYCLE 0/3, PRED_RPS False
    in all 8 cells; makers fall as fast in OFF/ON/SCR as in CTRL -> "toxin-making gave no detectable advantage ... fell to the
    mutation floor in all arms" (CS 30 wording, Owner OK). EXTEND fired on degenerate W (collapsed edge, ~pi steps) ->
    VOIDED by the Owner as a stated deviation. Picture snapshots/sa-main-maker-share.png (proofwork/sa_main_chart.py).
  * sa_report.py: selftest P1-P7 OK; planted 17/17 (proofwork/mutants-SAREPORT.txt; Claude added P7a-f for 6 gaps it
    predicted; P3b was Claude's spec error, corrected). CODE REVIEW NOT YET RUN: prompt reviews/code-SA-RUNREPORT-review-
    prompt.txt (sa_run + sa_report together; rebuild it first - its facts predate P7). Stopped once 12/15 ~11:15 PM because
    FINETUNE had the GPU booked (Owner caught it; NK-NOTES slip): ALWAYS preflight GPU line before a Qwen launch.
- CS 30 ANSWERED (Study A results): no maker benefit, cost-driven; harm falls on clonal KIN (made/harm 0.50-0.63); early
  tolerance / D swings = founder-lineage sorting (also CTRL); real effect: FAST OFF/ON end with more tolerance than CTRL 3/3
  (Claude checked). CYCLE rule unusable for BP-1 -> ring lead-lag test with circular-shift surrogates + degeneracy
  precondition. BP-1 lessons: equal pure-guild start, 5 seeds paired, continuous shares, cost vs mean surplus, log harm/food
  per guild + foreign share. BP-1 removes Study A's failure cause (harm lands only on OTHER guilds).
- BP-1 SPEC v1 proofwork/spec-BP1.txt (v0 kept as spec-BP1.v0.txt) after CS 31 (sun on ch0 only = a PYRAMID; draft would
  have tested a food chain). OWNER 12/15 late: build BOTH versions as switches - A food chain (world as today) and B TWO FOOD
  WEBS (ONE sun, light split 50/50 ch0 + ch2 = sun_split16; NOT a second sun - the Owner's "Tatooine" was a joke) - and let
  the detect-first INVASION check pick (rule D3). Eater-immune harm (immunity = min(1, s_c + a_c)), common-garden branching
  from a saved spin-up, UNLINKED = bp_link 0, PERMUTED dropped (channels share all physics). CS 31 predictions (version A)
  in reviews/31-bp1-predictions_claude_science.md. CS 32 ANSWERED + APPLIED = spec v1.1 (absorb-budget worry void: recipes sum to 65536; harm carries ar16; mut_sigma;
  UNLINKED gene copy at load; RNG in branch; tile 8x8 squares; g0/g2 pass; B-version P2). Predictions: CS A (31), CS B (32,
  written after reading the readings - slip admitted), CLAUDE proofwork/BP1-predictions-claude.txt (before reading CS B).
  TOOLS FIX DONE IN THIS WORKTREE (Sonnet subagent, Owner OK; Claude reviewed the diff + reran tests: BT PROOF OK, new
  tools/test_booking.py BOOKING TESTS OK): run_batch holds ONE booking for the whole batch after waiting on foreign lines
  (released in finally), review steps no longer book per step, a JOB after a REVIEW gets -AfterKeepLoaded (gap 3);
  run-review.ps1 waits (-WaitMax 120) + books + always releases; book.py = shared foreign-line rule (+ GPU_BOOKING_FILE env
  for tests). NOT YET LIVE FOR OTHER WINDOWS: FINETUNE runs the MAIN checkout's tools/ (main TOOLS.md) - reaches it only after
  the Owner commits + the merge to main. Remaining tiny gap: coder-bench run-job-priority.ps1 wipes every KINMERE line when it
  books/releases a JOB (run_batch re-adds its line before each step); proper fix = wrapper leaves '*-batch' lines alone.
- NEXT (in order): (0) AFTER COMPACT, with the Owner: commit (re-run) -> push the branch -> MOVE TO MAIN (merge ff-only into
  main in the main checkout, repoint paths: tools/watch_file, PARTNERS, inbox README, NOW) - this also makes the GPU booking
  fix live for FINETUNE. (1) spec v1.1 OWNER OK (12/15 late) -> BP-CODE task + brief (local team; split if > ~2000 words).
  (2) when the GPU is free (preflight!): run the sa_run/sa_report code review (prompt already rebuilt with P7); judge findings by recomputing.
  (3) install sa_run/sa_report (+ sa_main_chart) into gpu/. (4) BP-1 detect-first, then code tasks for the local team.
  (5) TOOLS FIX (GPU clash 12/15, NK-NOTES): run_batch.py one booking per whole batch (not per review step); tools/run-review.ps1
  waits for foreign bookings + books its own line. Local-team task + proof. Until then: preflight GPU line before every Qwen launch.
- PARKED brain v2 (spec-BV2). OPEN for the Owner: commit + push; track proofwork specs in git?; move to the main checkout.

## 2. HARD RULES (Owner; trimmed 12/11 - old full text + history: archive/COMPACT-SUMMARY.HARD-RULES.ARCHIVE-2026-12-11.md)
- PLACE: work ONLY in the Kinmere folder. Kinmere memory = this file + NK-NOTES.md + KINMERE-DOCKET.md; NEVER the shared
  bot memory folder.
- CLAUDE SCIENCE + CLOUD COUNCIL: every rule lives in PARTNERS.md (the one place, Owner 12/14). Their answers are
  advice, never Owner approval. The Owner presses usage resets, never Claude. tools/ = Claude-Project's own tools.
- OWNER DECIDES + COMMITS (Claude never commits): paste-ready commit command ending with -m "Co-Authored-By: Claude
  Opus 5.5 <noreply@anthropic.com>" + (when the commit holds LOCAL-TEAM work: code, proofs, reviews by local models)
  -m "Co-Authored-By: Team Sylas <368143261+teamsylas-local@users.noreply.github.com>" (account teamsylas-local, Owner
  12/12; names of the models go in the message/CREDITS). BOTH trailers in ONE last -m, joined by PowerShell `n (git reads
  trailers only from the final paragraph); after each Owner commit Claude pushes and checks the anonymous view = 404 (recipe
  sec 3). Ask before irreversible repo actions (delete, make public, rename, revert a worker's change).
- LOCAL MODELS write ALL sizeable Python and WGSL. Claude writes specs, briefs, reviews, docs, small run/check scripts,
  mechanical file setup, and a missing proof check when planted bugs expose Claude's own spec gap. Retry ladder (Owner 12/13 11 PM): try 1 = whole
  job; 1 fail = split it further + 1 more try; 2nd fail = Claude or a Sonnet/Haiku subagent (whichever costs less usage).
  B RULE (Owner OK 12/13 11 PM): Claude may make WIRING edits of <= 3 lines in an existing file (a call, import, flag or
  constant; NO new logic), still proven by a Qwen4 proof or run_checks.py; each one = a CLAUDE-SMALL scorecard row. Specs put
  all logic in team-written modules so the wiring stays thin.
- EXPERIMENT RULES (Owner OK 12/13 4:49 AM, from Claude Science consult 02): (1) before ANY experiment write 'if X we build ___,
  if Y we build ___' - same next step both ways = don't run it, build; (2) cost cap: at most 1/3 of the build it informs or
  one overnight GPU slot, else shrink it (small world, fewer days, CPU checks); (3) prediction + read rule + what to do if
  the read rule breaks, written first; (4) every new mechanic ships with ONE small on/off study (3 paired seeds, always-on
  instruments), bigger studies only if it surprises. Throwaway experiment hooks: smoke check + exact default rerun, NOT the
  full Sonnet-proof + planted-bug ceremony (that stays for sim features). Prototype new measures offline first (RF1 lesson).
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
  serious first"; gpt-oss-64k medium 2nd reviewer for BIG specs only) -> Claude fixes the spec -> Qwen4 codes -> a SEPARATE Qwen4
  job writes the proof FROM THE SPEC (Qwen4 for ALL jobs, Owner 12/13; HANDOFF-DEEP #models) (no file reads on 32K, write in parts) -> mutate.py planted bugs judge the proof (a miss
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
  PRIORITY (Owner 12/12 4:24 AM): KINMERE FIRST, DeadLeagueBot second (bot in end phases). Bot asked (msg 4:24 AM) to
  book only while a batch runs; a Kinmere line = bot waits. We still never touch the BOT line or unload its models.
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
- 64K Qwen4 cannot write a ~700-line tool + proof in one job: split into part-jobs and BOUND THE READING in the brief
  ('read only lines 1-80 and from # == RUNNER == on'). Exact-line fix briefs: 1.5-3 min; vague ones time out (12/12).
- Before a brief promises 'the test passes after this edit', apply the edit to a SCRATCH copy and run the proof (12/12).
- Skip-by-WORD safety rules break on this PC ('claude' in every user path, 'studio' in every -NoStudio): test the
  word appearing innocently. PowerShell 5.1: $x.Split(' | ') splits per character; @(@(a,b)) flattens (use ,@(...)).
- Times: stamp.py ONLY, also in scorecard/spec rows - hand times drifted ~2 h ahead on 12/15. Decode logs into a COPY.
- A worked example must sit ON the edge it claims to test (12/15 PZ-CAP + PZ-FRONT: 1-of-3 is not the 10 % line, a 0.02 move
  is not the 0.05 threshold). Checks must test CONTENT, not shape (a 0..1 range check passed a dead poison argument). Logic
  inside a run-only function is untestable: pull it into a small pure function.
- Before asking a partner about a pattern, check our own setup for an asymmetry (12/15: the 'B tilt' was preset 1's gains).
- A GPU pre-check must make the SAME call as the selftest (mine created its own folders and hid a missing makedirs).
- Never redirect a launcher's output to the batch's own log name (tee clash); log to runs/ instead.
- Worked examples must make WRONG rules give different answers (12/15: 3 planted bugs survived a constant population and a
  pick case where only one strength passed). A spec's "nothing else changes" must name tests that compare step-dict keys.
## 6. POINTERS
- !!! HANDOFF-DEEP.md = the COLD handoff: standing decisions + details by #tag. NEVER read whole; grep '#tag' before
  a non-obvious choice. Add a dated line whenever the Owner decides something that is not in the docket.
- !!! TOOLS.md (repo root) = the tool index: session-start checklist + one-job pipeline + project tools. Read FIRST for
  local-team work; keep it current when a command changes.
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
