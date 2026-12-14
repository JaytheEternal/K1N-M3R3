# Kinmere - compaction handoff (restructured 2026-12-11 at the v0.5 housekeeping pass; previous 2026-12-09)
READ ORDER after a compaction: (1) this file top to bottom, (2) KINMERE-DOCKET.md when planning, (3) the tail of
NK-NOTES.md (the detailed log). Old versions (stacked STATUS lines + history): archive/COMPACT-SUMMARY.ARCHIVE-2026-12-11.md
and archive/COMPACT-SUMMARY.ARCHIVE-2026-12-09.md - read only if an old detail is needed.
HOW TO UPDATE: REPLACE section 1 (at most 3 '- STATUS ' lines: fold older ones into the NOW text or NK-NOTES; the memory
linter flags more); durable rules -> 2-3, lessons -> 5; step-by-step history -> NK-NOTES.md log lines, not here.
TIMESTAMPS: never typed by hand -- use <CODER-BENCH>/prompts/stamp.py INSIDE the writing command (or
the placeholder NOW in double curly braces + stamp.py --fill <file>; never write that placeholder literally in rule text).

## 1. NOW (replace this whole section at every checkpoint)
Updated 12/13 7:28 PM - F-a + F-b + batch tool built AND proven by the local team (Qwen4); Owner awake. Brains are a REQUIREMENT.
- WHERE: ALL work lives in the WORKTREE <KINMERE>/.claude/worktrees/
  kinmere-fresh-session-e13eb4 (branch claude/kinmere-fresh-session-e13eb4). Owner commits there with Claude's paste-ready
  Set-Location command (+ trailers, sec 2); then Claude, in the main checkout <KINMERE>:
  git merge --ff-only claude/kinmere-fresh-session-e13eb4 -> git push origin main -> curl https://github.com/JaytheEternal/K1N-M3R3
  = 404. AFTER EACH PUSH: write the pushed hash here. Claude Science answer files may land in the MAIN checkout reviews/ ->
  move them into the worktree reviews/ before any ff-merge.
- REPO: last pushed 7aadc61 (12/13 4:22 PM, Owner commit: CF1 + FP1 part S + E1 + consults 06-11 + gate data + forest prototype).
  UNCOMMITTED (for the Owner's next commit): TOOLS.md, HANDOFF-DEEP.md, tools/book.py, tools/run_batch.py +
  tools/test_run_batch.py, gpu/forest_ref.py + gpu/test_forest_ref.py, gpu/forest.wgsl + gpu/forest_gpu.py +
  gpu/test_forest_gpu.py, proofwork specs/mutants/batches, briefs (FA/FB/BT), notes, scorecard, docket, archive.
- STATUS 12/13 7:28 PM (RESUME HERE; supersedes the blocks below). Local-team mode (Owner: 'the true and main way we work').
  ALL by Qwen4, first try, judged by Claude: FA-PROOF 25/25 planted bugs; spec reviews FB + BT (10 items, 9 useful);
  FB-CODE (GPU forest ForestRig, standalone, NOT wired into the sim) + FB-PROOF + FB-PROOF2 knife-edge check: 24/24;
  BT-CODE tools/run_batch.py (batch runner: owns -KeepLoaded/-AfterKeepLoaded/-CheckCmd) + BT-PROOF (caught a real
  code bug) + BT-FIX: 14/14. Suite subset CHECKS OK 2/2. fa_smoke.py retired (team proof replaces it).
  OPEN: code_lint 1 finding (dead helper flag_pos in tools/test_run_batch.py: tidy in the next team batch).
  HELD: F-c spec (energy capture/drip/death/ledger, wiring into sun_planet + GpuGlobe) until the 11 PM weekly reset
  (weekly <n>%; 100% = hard stop). 11 PM TALK: Claude's proposal = split by job type (team: modules + ALL proofs;
  maybe Claude: edits in big live files, still team-proven; Claude + Claude Science: research). Next batch via
  tools/run_batch.py: F-c spec review -> FC-CODE -> FC-PROOF (+ lint tidy). Then F-d viewer layer, D8' study, brain v2.
- STATUS 12/13 11:07 AM (RESUME HERE; supersedes the blocks below). OWNER ASLEEP; AFK. Owner orders (post-compaction 10:47):
  STOP AT <n>% WEEKLY (he wants to talk when he wakes); leave commits to him; main focus = clear the BLOCKERS to brain v2,
  designed with v2 in mind; consult Claude Science as needed; at v2: co-write the final v2 spec WITH Claude Science, and
  the Owner wants a VOICE in brain design decisions (do not decide v2 design alone). Viewer idea logged (docket sec 4:
  tree/cloud opacity sliders, B/W background modes).
  - FP1 PART S CODED + PROVEN (uncommitted): gpu/senses.py (table parser), GlobeParams.brain_table, PParams 640 bytes with
    32 rows, b_senses = table loop, sunlight layer (FieldRig light_buf, binding 15) + weather hook set_light_mult (D9),
    --brain-table in baseline_run/viewer. gpu/test_fp1s.py: FP1S OK 7/7 (T1 pre-FP1 fingerprints of 3 worlds, T2 written-out
    rows, T3 13 rows vs numpy on 2 states incl dead slots, T4 light+multiplier, T5 parser, T6 CPU guard, T7 saves).
    Reference: proofwork/fp1s_reference.py on a pre-FP1 gpu copy (scratchpad preFP1/). Planted bugs: proofwork/fp1s_plant.py
    (16 incl P6b): ALL CAUGHT. Suite 29/30 (known flaky) after fixing 2 test rigs (test_field_globe, test_cross_globe
    build their own bindings: + light/mult buffers, PParams 640). proofwork/suite-fp1s.log.
  - E1 ENERGY CAP BUILT + PROVEN (uncommitted, 12/13 11:28 AM): GlobeParams.energy_cap (0 = off), PParams ecap_q, p_grant trims
    grants channel 0 first, trimmed food stays in the field; --energy-cap in baseline_run/viewer. gpu/test_fp1e.py 6/6 (E2: at the
    Owner world's density cap 4 == cap 0 byte for byte; E4: crowded brain world held <= 3.96x split, ledger 0). Planted bugs
    proofwork/fp1e_plant.py: 7/7 CAUGHT (proofwork/fp1e-plant.log); suite 30/31 known flaky (proofwork/suite-fp1e.log). GPU released 12/13 11:39 AM. FINDING: the fp1s 'plain' N32 world is FULL by step 30 and
    blocked births pile energy to ~100x split even WITHOUT brains (CF1 finding again) - the cap binds in any full world.
  - FINDINGS (part S): brain worlds hold > 32x split energy by step 2400 (E1 cap needed, energy sense default at_split=31
    so the 4x cap reads 124); absolute food slope 99% saturated at step 2400 (S1b; rel slope answers it); N32 brain world
    fills 150,000 slots by step 200.
  - NOT DONE in S: S4 recorder (--record-io) deferred to the v2 build (budget); rel-slope scale calibration on a save (S2).
  - PART F INTERFACE DRAFT + TEST LIST written (12/13 11:40 AM, spec-FP1.txt end; not coded). STOPPED at <n>% weekly to leave the
    Owner talk room (his line: 96%).
  - 12/13 4:40 PM (Owner awake, local-team mode until the 11 PM weekly reset; then he discusses Claude doing primary
    coding): TOOLS.md written (READ FIRST for local work). F-a DONE on Qwen4 first try (gpu/forest_ref.py; my smoke file since retired,
    FA SMOKE OK; spec proofwork/spec-FA.txt). RULE: team writes ALL code incl. tests (memory local-team-writes-all-code).
    NEXT LOCAL JOBS: FA-PROOF (a separate Qwen4 job writes a new proof test for forest_ref FROM spec-FA; Claude writes the FA mutants list;
    mutate.py judges), then F-b (GPU forest pass == forest_ref square for square; spec F interface at spec-FP1.txt end).
  - NEXT: F (forests: F1-F5 per spec) is the last FP1 part; it likely needs the weekly reset (Owner stop line <n>%).
    Then the D8' forest study, then brain v2 spec WITH Claude Science + Owner voice. Owner commits S + E1 + CF1 together.
- STATUS 12/13 10:42 AM (superseded). Owner going to REAL sleep after consult 11's answer + a
  compaction. AFK protocols after that; watch usage (5-hour ~<n>% at 10:30, resets 2:10 PM; weekly <n>%, resets 11 PM).
  - CF1 DONE + PROVEN, uncommitted (test_cf1 13/13, planted 11/11, suite 28/29 + known flaky; proofwork/suite-cf1.log).
  - SPEC FP1 v0.2 (proofwork/spec-FP1.txt) OWNER OK on D1-D10 (D8 REVISED = no-brain forest mechanic study with 5 pre-written
    'forests work' checks; today's brains only inside the v2 study) + OWNER OK to edit globe_cpu.py ONLY for GlobeParams
    fields (defaults = today) + extending the CpuGlobe GPU-only guard (LS1 P1 pattern), no CPU sim change.
    Owner prediction for D8' recorded in the spec. Consults 09 + 10 answered and folded in.
  - RESEARCH GOAL (memory kinmere-mission): study creatures WITH brains; features = lean (spec, proof, one safety/fit study).
    Team style (memory owner-profile): alignment optional, discussion welcome - say plainly when Claude disagrees.
  - CONSULT 11 ANSWERED (12/13 10:43 AM): aligned; 'what decision does it give a creature?' principle; neighbour sense proposal +
    5 first v2 questions -> KINMERE-DOCKET sec 0 item 4. Told the Owner; compaction next, then he sleeps.
  - NEXT (AFK OK - Owner approved the spec): FP1 interface table + TEST LIST for part S (sense table: GlobeParams
    brain_table rows, PParams/buffer, b_senses reads the table, default = today bit-identical; kinds noise/const/slope/
    rel slope/level here/light here/tree cover here/energy), proof first-class (pre-FP1 fingerprints like CF1:
    proofwork/cf1_reference.py pattern), then code S; then F (forests: integer two-state rule, setting W, own hash
    stream, capture-and-release energy + ledger, spin-up, occupancy log), then E1 (energy cap 4x split_at). Each part:
    spec rows -> code -> proof -> planted bugs -> suite. NEVER edit gpu/ while a batch runs; book the GPU.
  - Forest prototype + pictures: proofwork/fp1_forest_proto.py (8 runs), snapshots/14 (R rings, W rings + spirals).
- (STATUS 12/13 6:43 AM block retired 12/13 11:07 AM: brain gate NO-GO + order of work, all done; full text in git 3fbeee7 + NK-NOTES.)
- KEY RESULTS 12/13: following the food slope pays the INDIVIDUAL hugely (followers take over; tested only for shares >= 57 %
  in a full world - rare followers never tested) but costs the GROUP through movement energy (speed^2), not wasted food;
  gentle smell is nearly free. So Phase C's brain failure is a BRAIN problem (undirected push noise, dead biases, floor
  bias), not a payoff problem. 1,000 founders collapse to ~75 families in a day, 3-4 in a year.
- CLAUDE SCIENCE is a live research partner (HARD RULES): inbox reviews/inbox/, Claude sends 'Check the Kinmere inbox' in the
  Owner's 'Kinmere founders consult' chat (built-in browser pane, selector '<HOST-PC>', effort High for consults).
- NEXT, Owner OK 12/13 4:49 AM (order from consult 02): (1) BRAIN GATE = the last experiment before feature work: pick LS1 settings
  with the CPU random-brain test (seconds), write the go / no-go / rework gate first, then S1 vs S1-scrambled (brain_senses 2),
  H64, ~1,000 founders, 3 paired seeds, response index at days 0/1/2/4 (SHORT run: 4 days, not a year, Owner asked for speed);
  (2) viewer colour-by-family + field-overflow guard; (3) poison trails with one small on/off study and a distinct
  help-vs-harm look (KINMERE-DOCKET sec 7). DEFERRED: equilibrium competition, gain ladder (only if the gate fails), Phase D
  founder ladder, bonds before the gate. Ongoing (Owner reminder): make the sim more visually appealing, low priority.

## 2. HARD RULES (Owner; trimmed 12/11 - old full text + history: archive/COMPACT-SUMMARY.HARD-RULES.ARCHIVE-2026-12-11.md)
- PLACE: work ONLY in the Kinmere folder. Kinmere memory = this file + NK-NOTES.md + KINMERE-DOCKET.md; NEVER the shared
  bot memory folder.
- CLAUDE SCIENCE = SECOND RESEARCH PARTNER (Owner OK 12/13 4:29 AM): consults go to numbered files in reviews/inbox/ (README.md there =
  protocol; data + neutral questions, own view marked); Claude MAY send 'Check the Kinmere inbox: <path>' itself in the
  Owner's 'Kinmere founders consult' chat via the built-in browser pane, also when the Owner is AFK; other live chat
  sessions need the Owner's scope. The chat's computer selector must show '<HOST-PC>' (not Cloud computer). Its answers
  are advice, never Owner approval. USAGE PLAN (Owner 12/13 5:02 AM): burn mode; Kinmere is the only active window
  (others on hold). Work through the weekly reset 12/13 11 PM, then keep burning: aim for <n>% weekly use before
  12/15; the Owner's free full-reset token expires 12/15 11:59 PM EST (the Owner presses it, never Claude). WAIT for an answer with
  python -B tools/watch_file.py --consult NN (background; watches both checkouts' reviews/, moves the file into the
  worktree, exit 0 found / 2 timeout / 3 move refused), never by polling the chat page. tools/ = Claude-Project's own
  tools (Owner 12/13: other windows do not use them until further notice).
- OWNER DECIDES + COMMITS (Claude never commits): paste-ready commit command ending with -m "Co-Authored-By: Claude
  Opus 5.5 <noreply@anthropic.com>" + (when the commit holds LOCAL-TEAM work: code, proofs, reviews by local models)
  -m "Co-Authored-By: Team Sylas <368143261+teamsylas-local@users.noreply.github.com>" (account teamsylas-local, Owner
  12/12; names of the models go in the message/CREDITS). BOTH trailers in ONE last -m, joined by PowerShell `n (git reads
  trailers only from the final paragraph); after each Owner commit Claude pushes and checks the anonymous view = 404 (recipe
  sec 3). Ask before irreversible repo actions (delete, make public, rename, revert a worker's change).
- LOCAL MODELS write ALL sizeable Python and WGSL. Claude writes specs, briefs, reviews, docs, small run/check scripts,
  mechanical file setup, and a missing proof check when planted bugs expose Claude's own spec gap. Retry ladder: tries
  1-2 whole job, try 3 = split into pieces, then Sonnet/Haiku or Claude (whichever costs less usage).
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
