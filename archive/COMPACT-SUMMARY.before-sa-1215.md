# Kinmere - compaction handoff (restructured 2026-12-11 at the v0.5 housekeeping pass; previous 2026-12-09)
READ ORDER after a compaction: (1) this file top to bottom, (2) KINMERE-DOCKET.md when planning, (3) the tail of
NK-NOTES.md (the detailed log). Old versions (stacked STATUS lines + history): archive/COMPACT-SUMMARY.ARCHIVE-2026-12-11.md
and archive/COMPACT-SUMMARY.ARCHIVE-2026-12-09.md - read only if an old detail is needed.
HOW TO UPDATE: REPLACE section 1 (at most 3 '- STATUS ' lines: fold older ones into the NOW text or NK-NOTES; the memory
linter flags more); durable rules -> 2-3, lessons -> 5; step-by-step history -> NK-NOTES.md log lines, not here.
TIMESTAMPS: never typed by hand -- use <CODER-BENCH>/prompts/stamp.py INSIDE the writing command (or
the placeholder NOW in double curly braces + stamp.py --fill <file>; never write that placeholder literally in rule text).

## 1. NOW (replace this whole section at every checkpoint)
Rewritten 12/15 1:28 PM (Owner awake and watching; previous NOW: archive/COMPACT-SUMMARY.before-front-1215.md). BURN MODE until
12/15 11:59 PM; then LEAN. Brains are a REQUIREMENT - but the WORLD comes first.
- OWNER DIRECTION 12/15 (still in force): ONE TRACK (world groundwork: chemistry -> POISON -> Study A); brain v2 PARKED.
  Owner WATCHES live, plain English before and after every step, decisions as short notes with a recommendation, he decides.
  Local team writes all code, one review per change (QA, not ceremony). DETECT FIRST (runbook 1A step 1). Pictures early.
  Claude Science = partner for design forks; get REAL NUMBERS before asking him. Predictions (Owner, CS, Claude) go in the
  spec BEFORE a run; registered designs run as registered.
- START: PREFLIGHT.md (python -B tools/preflight.py) + TRACKS.md. Workflow rules = runbook section 1A ONLY; CS = PARTNERS.md.
- WHERE: worktree <KINMERE>/.claude/worktrees/kinmere-phase-c2-analysis-277842 (branch
  claude/kinmere-memory-scripts-a21d8f). Owner commits HERE; then Claude in the main checkout: git merge --ff-only
  claude/kinmere-memory-scripts-a21d8f -> git push origin main -> anonymous curl of https://github.com/JaytheEternal/K1N-M3R3
  = 404 -> hash here.
- REPO: branch = d31c7cc, NOT YET PUSHED (main/pushed = 6921bc0). Uncommitted ~112 entries: Gate 1 + G1 capture, ALL of poison
  (gpu/: globe_cpu, chem_world, particles_globe.wgsl, globe_gpu, savegame, test_globe, gate1_capture (PZ-CAP) + new pz_smoke,
  test_pz, pz_run), briefs/reviews/consults 24-27, runs/, snapshots/, docs. proofwork/ is git-ignored (open: track specs?).
- POISON (spec proofwork/spec-PZ.txt = THE record: STEP 1-3 results, predictions, CS answers):
  * Mechanic installed: GlobeParams.poison_f16 (0..65536; 0 = today bit for bit), mutual (A hurt by ch3, B by ch2), ledger
    exact (step() poison_out), births_a/births_b. Proof Z1-Z8. Runner gpu/pz_run.py (--titrate / --grid / --selftest).
  * TITRATION: F_MID 4096. OWNER DECIDED 12/15: STANDARD STRENGTH = 1/16 (4096) for now (CS 27 + Claude agreed); FULL stays a
    setting (CS: strong candidate for the brain stage: territories = "where to live / cross or not").
  * 2 x 2 DONE (runs/pz/grid, chart snapshots/pz-grid-bshare.png): CONTROL ok; PRED-CS1 NOT MET as registered (1/3; seed 2 at
    B 1.3 %) but bistability SHOWN (winner differs by seed); PRED-CS2 met 3/3 but NOT a rescue: preset 1 is ASYMMETRIC (A +64
    on ch2 = toward own trail, B -64 on ch2 = away from A, nobody on ch3; gpu/chem_world.py:69-71) so forces-on favours B.
    Any future poison x forces question needs a SYMMETRIC preset + one channel-swap run. Study A is symmetric by construction.
  * FULL PUZZLE PICTURED (PZ-CAP: gate1_capture --set pz-full; snapshots/pz-capture-full): FULL splits into two TERRITORIES
    with a sharp border (mixed ground 0.28 vs 0.71 at 1/16). CS 27: bistable domains with a STALLED FRONT, sorted by
    deaths/births (not movement - forces were off).
- DONE 12/15 afternoon: DAY-8 FRONT CHECK (spec-PZ STEP 3 RESULT; chart snapshots/pz-front-day8-bshare.png, PROGRESS #19).
  Honesty PASS; ALL 6 ARMS FIXED; PRED-STALL FAILS (0/3), PRED-CS1-8 HOLDS (3/3); Owner's registered reading N/A (all
  fixed). FULL seed 2 shows a DAILY TIDE (B 0.26 <-> 0.97 inside a day) that wears B down -> A wins day 5.6. Same winner per
  seed at both strengths. PZ-FRONT+FIX1 installed in gpu/ (planted 10/10, CODE OK). Chart tool: proofwork/pz_front_chart.py.
- Owner 12/15: day-8 = a BASELINE ("no preinstilled preferences once brains exist"; memory fixed-gene-results-are-baselines).
  Owner OK'd decisions 1-3: RANDOM FOUNDERS, TOXIN CHANNEL (ch3; make costs maker, contact harm, tolerance gene costs
  running energy), RPS as the registered prediction (Owner: likely, but sun + forests may change it in unseen ways).
- CS 28 ANSWERED (reviews/28-..._answer_claude_science.md): tide = daily RECOLONISATION RATCHET; 5 Study A fixes adopted.
  OWNER DECIDED 12/15 2:59 PM: toxin USED UP as it harms; run BOTH speeds (SLOW + FAST, each equal for recipes and genes); ADD the
  scrambled arm. spec-SA v2 written (proofwork/spec-SA.txt: tox_on switch, M2 harm via the food fair-share rule, break-even
  costs, 4 arms x 2 speeds x 3 seeds x 16 days = 24 runs ~2.5 h).
- spec-SA v2 FINAL: Qwen4 spec review 5 findings, 4 applied (M2 order, A7, gain3 name, SPEEDS arithmetic), 1 rejected (ledger).
- IN FLIGHT AT COMPACTION (12/15 3:35 PM): SA-CODE local BATCH (background b7yva87c2; proofwork/batch-1215-sa-code.batch,
  workdir proofwork/sa = full copy of gpu/; wrapper log runs/wrap-sa-code.log, batch log proofwork/batch-1215-sa-code.log).
  Its task review had 2 findings: 1 NOT real (step() clears the WHOLE ptot buffer), 1 applied (sa_smoke imports chem_world);
  review-note in the batch file. Gate = python -B sa_smoke.py -> "SA SMOKE OK" (fingerprints: plain 13dad5.., chem1 d3c583..,
  chem_k 1024 ebcb31.. - measured by Claude on today's code; plain/chem1 equal PZ's).
- NEXT (in order): (1) read the batch log; rerun sa_smoke.py + chem_world.py --selftest in proofwork/sa myself.
  (2) SA-PROOF task review: prompt READY reviews/task-SA-PROOF-review-prompt.txt (task briefs/task-SA-PROOF.txt: test_sa.py
  A1-A9 with a partial-step helper stage() = field step + chosen kernels, like test_fp1e.eat_step; genome reset each step for
  A7). Use the chain pattern runs/chain-sa-code.ps1 (review -> exact "TASKS OK" -> batch); write the batch file
  proofwork/batch-1215-sa-proof.batch (kind proof, file test_sa.py, ok "SA PROOF OK", workdir proofwork/sa) + brief via
  brief_make --kind proof. (3) planted bugs proofwork/mutants-SA.txt (>= 10, against test_sa.py; header "(file.py)" only -
  mutate.py reads the brackets as the FILE NAME). (4) ONE code review of SA-CODE + SA-PROOF (diff gpu -> proofwork/sa).
  (5) install into gpu/ (back up the 5 files), run_checks.py suite with the model unloaded. (6) SA-RUN task (sa_run.py:
  rows, classes M/X/R/S, habitat + time-of-day, titration pick rule + break-even costs, main 24 runs, CYCLE winding number
  + shuffle null, readings) -> SA-CAP capture. Titration first, then main (~2.5 h GPU).
- AFTER: Study A runs -> CS consult on results -> more channels only if needed -> VIEWER PASS 1 -> brains -> viewer pass 2. Owner idea: revisit k 4096
  as the standard chemistry strength after poison (docket).
- PARKED brain v2 (spec-BV2): keep jumps ON, mutation per BIRTH; calibrate brain senses in the chemistry world.
- OPEN QUESTIONS for the Owner: commit + push (d31c7cc + today); track proofwork specs in git?; why the family cycle is ~1 day.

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
