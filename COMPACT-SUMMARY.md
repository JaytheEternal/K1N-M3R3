# Kinmere - compaction handoff (restructured 2026-12-11 at the v0.5 housekeeping pass; previous 2026-12-09)
READ ORDER after a compaction: (1) this file top to bottom, (2) KINMERE-DOCKET.md when planning, (3) the tail of
NK-NOTES.md (the detailed log). Old versions (stacked STATUS lines + history): archive/COMPACT-SUMMARY.ARCHIVE-2026-12-11.md
and archive/COMPACT-SUMMARY.ARCHIVE-2026-12-09.md - read only if an old detail is needed.
HOW TO UPDATE: REPLACE section 1 (at most 3 '- STATUS ' lines: fold older ones into the NOW text or NK-NOTES; the memory
linter flags more); durable rules -> 2-3, lessons -> 5; step-by-step history -> NK-NOTES.md log lines, not here.
TIMESTAMPS: never typed by hand -- use <CODER-BENCH>/prompts/stamp.py INSIDE the writing command (or
the placeholder NOW in double curly braces + stamp.py --fill <file>; never write that placeholder literally in rule text).

## 1. NOW (replace this whole section at every checkpoint)
Rewritten 12/17 2:40 AM by the Projects BP thread (previous NOW: archive/COMPACT-SUMMARY.before-NOW-1217.md). LEAN until
the Sun 12/20 11 PM weekly reset (12/17 2:40 AM: 5-hour <n>%, weekly <n>%).
- OWNER DIRECTION (in force): ONE TRACK = world groundwork (chemistry -> poison -> Study A -> BP-1); brain v2 PARKED. Owner
  watches live, plain English before/after, decision tables with my pick first, he decides. Local team writes all code;
  one review per change; DETECT FIRST; CS reviews specs with a science question. Design value: EVOLUTIONARY FREEDOM.
- PROJECTS (Owner 12/16-17): work runs in claude.ai Projects threads. Reports/helpers in Kinmere/PROJECTS. CLAUDE NOW
  COMMITS AND PUSHES (main, both trailers, anonymous API 404 check); commit commands go in chat, never only a file.
  A Projects Remote Control thread has no claude.cmd on PATH: launch batches with PROJECTS/run-batch-rc.ps1 (shim
  PROJECTS/bin/claude.cmd -> the desktop app's bundled claude.exe). UNSLOTH_API_KEY is the Owner's user variable again.
- START: PREFLIGHT.md + TRACKS.md. WHERE: MAIN checkout <KINMERE>, branch main.
- REPO (12/21, PUBLIC RELEASE): origin = github.com/JaytheEternal/K1N-M3R3 is the NEW scrubbed, re-signed history (going
  public; Zenodo archives its GitHub releases). The old private repo is archived as K1N-M3R3-private-archive (remote
  "archive"; local old-history branches kept as old/*). Every push runs git-hooks/pre-push = PROJECTS/public-scrub.py
  --check: write labels (README "Neutral labels"), not real paths, PC name, ids or usage readings, in tracked files.
- HOOKS (Owner 12/21; source git-hooks/, installed by cp into .git/hooks): commit-msg blocks a message without the Claude +
  Team Sylas tags; pre-push also blocks unsigned commits and tags >= 1.0; run-batch-rc.ps1 exits 5 while a batch runs.
- DONE 12/17: BP-1 CODE INSTALLED in gpu/ (backups proofwork/bp/before-install). BP-CODE1 hit 50 turns: check_3 failed on
  a creature u32 energy WRAP in the uncapped FOREST sun_split16=65536 world (step ~211; ledger exact otherwise; not a
  split bug). CS consult 11 (PROJECTS/11-...): OWNER: ALL BP WORLDS RUN WITH energy_cap = 4; any overflow = run invalid.
  FIX1 rewrote check_3 (uncapped tolerates flagged overflow; capped run clean, maxE 8294283 <= ecap_q 8388608), then
  BP-CODE2 (diet-linked waste, harm + immunity in the fair-share demand, set_bp_dials, bp_world.branch). One review each,
  no findings. BP SMOKE OK 8/8; FC selftest, SA/FE smoke OK; suite all pass except test_timelapse (imageio_ffmpeg
  missing in the Projects thread's Python) and flaky headless_gpu.
- DONE 12/17 AM: BP-RUN-D (5fe9128): births log for bp_on worlds (w.last_births; bp_smoke check_9 = world unchanged)
  + gpu/bp_detect.py (D1/D2/D3, seed 1, cap 4). 16 runs valid. Coded D3 = B-shallow, BUT D1's 'growth > 0 on day 2'
  is noise: invasion finishes in day 1 (10-25x), then overshoot. Report + options: PROJECTS/BP-RUN-D-results.md.
  Python is now 3.15 only (pymanager; MSI blocked by policy). ONE Qwen4 request at a time (concurrency crashed driver).
- DONE 12/17 2 PM: Owner picked D1 v1.2 (CS consult 12, PROJECTS/consults/12-...): spec-BP1 v1.2 written; detect.json
  rescored (bp_detect.py --rescore): ALL guilds pass D1, D2 pass A g1, B g1, B g3 (A g2/g3 no test) -> D3 = B (full).
  OPEN for Owner (CS 12): 450k agent cap binds at step 179 in INV/MI runs; g1's starved control survives on another
  food; day-2 window starts one row late (4300 not a multiple of 179).
- OWNER 12/17 3 PM on CS 12 items: (1) RAISE the cap to a larger safe number (measured: 1M = 76 MB parts, 535 steps/s;
  2M = 152 MB, 475 steps/s; Claude's pick 1M, 2M if 1M binds) -> rerun detect-first at the new cap, rescore v1.2;
  (2) ACCEPT g1 as facultative dependent (noted in spec-BP1); (3) day-2 window fix (day d starts at the last row of
  day d-1; 4300 % 179 != 0) goes into the NEXT local batch.
- DONE 12/17 PM (BP-D4): batch wrote bp_detect capacity + day_rows (day d starts at the row ending day d-1) and NEW
  gpu/bp_ladder.py. Detect rerun at 2M (1M selftest hit 1M): D3 = B confirmed (runs/bp-detect-2m); 2M still clipped
  by a flash boom-bust in the first 179 steps (invader on an uneaten food pile), counts after it match 450k to 0.1%.
  D4 (runs/bp-d4): random-founder spin-up went to 8 days, still 0% consumers, 97% generalists -> NO PICK. Harm drives
  sun-guild specialisation (web A 41% at hz 1/2). Report + 3 options: PROJECTS/BP-D4-results.md.
- DONE 12/17 eve: CS 13 -> Owner OK option 1 = spec v1.3 (seeded B7 start, Question 'once present', FORMATION not
  registered: NO-IMMUN check 59.8% > BP 34.1% = food side effect). Seeded D4 (631834d, runs/bp-d4-v13): day-0 guard
  fired, NO STUDY RUN: consumers die in a day under mutation SLOW, 97% generalists. Suspect clamp-then-renorm recipe
  mutation (mutate_into) drifts diets to the middle.
- DONE 12/17 night (thread 'mutation off in spin-up'): CS 14 -> Owner: spec v1.4 B7 (spin-up mutation OFF, arms SLOW
  on at day 0, abs-share columns); a656c63. D4 v1.4: guard passed, NO PICK (harm destroyed consumer food). CS 15 ->
  Owner: spec v1.5 B4 HARM IS EXPOSURE (debit only, field untouched, toxused 0); local batch CODE3 + PROOF2, mutants
  13/13; bp_ladder --branch, per-web a1/a3 + gap_A/B (report only); e0e3d04. D4 v1.5 from the v1.4 save: NO PICK;
  low hz keeps consumers (P2 ok, P3 < 10%), 1/4 passes P3 but g3 gone. Tables: PROJECTS/BP-D4-results.md.
- DONE 12/17 night (thread 'Register the D4 finding'): CS consult 16 corrected the draft; Owner picked 'corrected
  finding + F1-F5'. Spec BP-1 v1.6 (proofwork, v1.5 kept): D4 FINDING = NO PICK; at 1/4 (harm 29% of food) web B's
  specialist consumer g3 is gone and n is 0.60 x hz 0; waste eating persists in mixed diets (web-B ch3 absorb 0.127 vs
  0.152); hz 0 itself loses 78% of g3 in 4 days. Seed 1 only. Block + F1-F5 also in PROJECTS/BP-D4-results.md.
- DONE 12/17 night (thread 'F4 replicate'): Owner picked F4. bp_ladder --seed/--ladder (seed 1 reproduces). hz 0 vs 1/4
  on seeds 7-9: F4 FAILS (needs every seed): g3/web B at 1/4 vs hz 0 = 0.085 (s7), 0.78 (s8), 0.011 (s9); seed 1 0.003.
  Replicates on all: n 0.60 x hz 0, harm 28-29% of food, web-B ch3 capacity 36-53%. Web A consumer share halves on
  s7/s8 (held on s1). F2 none lost. D4 finding stays 'seed 1'. Tables: PROJECTS/BP-D4-results.md (F4 section).
- DONE 12/17 night (thread 'D4 seed variation'): CS consult 17: all seeds share g3's day 0-2 path, then branch (seed 8
  g3 holds ~5-6.5k, censored at day 4). Owner picked: spec BP-1 v1.7 (proofwork, v1.6 kept) = F4 REPLICATE RESULT
  (ROBUST vs CONTINGENT; D4 stays 'seed 1') + F3-LITE + F6 SEEDS AS UNIVERSES (ROBUST / TYPICAL N>=8 with exact CI /
  CONTINGENT). Owner: seed variation fits the many-universes goal. Block also in PROJECTS/BP-D4-results.md.
- DONE 12/17 night (F3-LITE): local job BP-F3 (GPU per-guild food/harm/deaths by label, child inherits; bp_ladder
  +23 report-only columns, --days). Seeds 8 (8 days) and 9 rerun from saves: old 23 columns byte-identical to F4, sums
  OK. Seed 8 by the registered rule: SLOW EXTINCTION (g3 0 at 1/4 by day 8). F2 fires: hz 0 loses g3 below 2% at
  day 3.7, extinct day 7 (g1 too by day 8) -> 'no test' past day 4; g3 outlasts hz 0 under harm. F3: g3 eats MORE per
  head at 1/4, harm 31% -> 18-22% of its food; deaths > births on all days but one. PROJECTS/BP-F3-results.md.
- DONE 12/18: Owner OK seed 8 wording (spec v1.7 F3-LITE RESULT): slow extinction by the rule; F2 no test
  after day 4; g3 outlasts hz 0 under harm (CONTINGENT, 1 seed). Owner OK merge F4 + v1.7 + F3 into main (done).
- DONE 12/18 (thread 'Prepare brain v2 for building'): CS consult 18 (PROJECTS/consults/18-...answer): spec-BV2 was the
  12/14 CPU prototype for the pre-BP world (NO PICK, CS 23 diagnostic never run). Owner ADOPTED all 4 picks: C1 recalibrate
  in BP version B (seed-1 v1.4 day-0 save) then CS 23 diagnostic + UNCHANGED W7 rule on fresh founders; C2 slope rows for
  ch0-ch3; C3 brains mutate in the seeded spin-up, recipes stay off; C4 F5 on seeds 1, 7, 8, 9 + scrambled-senses arm.
  Also: mutation per birth (28 + 28, pinned to I32 H32), brain-era capacity 1M. spec-BV2 'BV2 v2' block V1-V8 (proofwork,
  v1 kept), one review (PROJECTS/reviews/review-BV2-v2.md, R1-R9 + N1-N4 folded in, no Owner choice).
- DONE 12/18: Owner picked V9 CH RULE v2 (median slope floor + DEGENERATE guard; consult 19). bv2_sense recalibrated V1
  (runs/bv2-v2/sense-v9): every slope row clean (ch0 CS 77 floor 20451 sat 0.13). V1a cover diagnostic: no encoding
  reaches M/V 0.03 (best mean-centred 0.026), cover NO PICK. V1b EVO rerun (per birth, founders seed 2): NO PICK; food 4/48,
  nbr 7/48, cover 0/48 (cover M/V again the failing bar). PROJECTS/BV2-V1ab-results.md.
- DONE 12/18: Owner picked (a) on consult 20 -> spec V10: cover row 4 centred on the bank mean (19), W7 bars unchanged.
  V1b rerun (founders seed 3, bank runs/bv2-v2/sense-v9-c19): per birth PICK H16 L0 R0 J1, I64 PASS (cover M/V 0.0378 I32,
  0.0332 I64); no H32 passes. Prediction HELD on every clause. Per weight (secondary) NO PICK (nbr 6, food 0, cover 0).
  PROJECTS/BV2-V10-results.md.
- DONE 12/18 3 AM: Owner picked consult 21 option B -> spec V11 EVOLVABLE BRAIN SIZE, built in, OFF for F5: size gene
  h 4..32 step 4 (founders 16, HMAX 32), grow/shrink 1/256 each way at birth (new units random in, zero out), upkeep
  cb_q + u*(h-16)/4 (bc16 819). F5 stays fixed H16 (grow16 0, bc16 0); BV2-S size study later. AGY CPU answer key
  (bv2size/, BV2-SIZE-REF) reviewed and merged to main f81e60e.
- DONE 12/19 (thread 'build brain v2', branch claude/project-thread-j8n83r, all Verified): brain v2 GPU jobs (a)-(i)
  7bbd982 (part 1) + fa77f11 (world: wire, upkeep, senses, scramble) + 8fe0d20 (AGY savegame FORMAT 3) + 85685ed
  (bp_ladder --brains / --prebrain / scr16384 arm / --branch capacity fix) + caeb8db (Gemini fixes: add_guild newcomers
  get fresh founder brains in brain worlds; sense-layer flag mask; 'energy' clevel only). Gates in gpu/: BRAIN V2
  SELFTEST, BV2 WIRE/SENSEG/SCRAMBLE/LADDER, SAVEGAME, BP SMOKE, SENSES S1, BRAIN SETTINGS OK. NOT merged to main.
  SMOKE V8 (5) done (PROJECTS/BV2-smoke-results.md, runs/bv2-smoke, supports no claim): ~23 min for spin-up + 2 days.
- DONE 12/19 (thread 'brain v2 step 6 + F5', branch claude/project-thread-hlbrrk, 9414f29): (6) cover_centre saved in
  calib.npz (Gemini finding 4 closed); recalibrated from runs/bv2-smoke/branch.npz -> runs/bv2-v2/sense-brain (no
  DEGENERATE row, centre 19, food CS 77 -> 65). Owner predicted g3 BETTER at 1/4 (spec-BP1 F5). F5 run, seeds 1/7/8/9:
  ROBUST g3 survives 4 days at 1/4 with brains (8.9-11.9k; pre-brain extinct on 3 of 4) but the scrambled arm survives
  too; full-brain g3 eats 7-14% more than scrambled on every seed. Owner prediction HELD, Claude's failed. NO PICK on
  every seed (P1-P3 as before). PROJECTS/F5-results.md. 'CAPACITY REACHED spinup' flag: likely counter reading, unconfirmed.
- DONE 12/19-21: CS consult 22 (PROJECTS/consults/22-...): the brain-era g3 survival is a harm-independent consumer
  advantage (also at hz 0), not sensing; spin-up add_guild causes a stock pulse/boom (fix: stock-triggered add + energy
  assert). F5 capacity flag = 1.5M refused births (stated deviation). Owner OK plan. Main ab3dc50 (recalib + diag dials
  brain_pull / brain_nogate) -> F5 diagnostic seeds 1/7/8/9 (PROJECTS/F5-DIAG-results.md): the push carries it, the gate
  does not. bp world taxis_gain 0 = 'no push' is no steering at all.
- DONE 12/21: REPO PUBLIC (scrubbed, re-signed history), MIT, CITATION.cff, release v0.3.5 -> Zenodo concept DOI
  10.5281/zenodo.25490665 (each GitHub release = new version; Owner OK before any release; < 1.0 until the viewer is
  ready). Data record (key runs) README + draft-only uploader in PROJECTS (zenodo-data-*).
- DONE 12/21 (CS consult 23, PROJECTS/consults/23-...): labels under F6: retention WITH the push = ROBUST (8/8 runs);
  loss WITHOUT it = CONTINGENT (3/4 per split rule); gate alone = nothing (ROBUST); hz 0 push vs no push = largest effect
  (g3 54-71% vs 3-22%, all seeds; gate confound noted). Likely mechanism: a blind push is a PERSISTENT walk that beats
  self-depletion of patchy consumer food (intake/head +7-10% at equal stock3, lower death rate); producers pay.
- DONE 12/21 7 PM: PERSISTENCE TEST (5194b6d dial set_brain_walk; PROJECTS/WALK-results.md): registered arms A and B both
  lose g3; added equal-cost control: slow steady drift 26 / 56% vs random 1 / 8% at hz 0 (brain push 69 / 71%). Partial.
  Drift at hz 1/4 = 8.8 / 8.0% (ambiguous; half of the brain push). NEXT = BV2-S. The persistence item (3) below is done.
- DONE 12/21: Owner OK split labels -> spec-BV2 V12 + F5-DIAG-results; Owner: persistence test BEFORE BV2-S.
- DONE 12/22: BV2-S, 28 runs valid (PROJECTS/BV2-S-results.md): 20 % upkeep shrinks brains in all guilds on 4/4 seeds, also under
  harm 1/16 (g0, g1, g2); no paid case grew; free g0, g2 rise (cause open). Mixed eaters replace g1/g3 by day 16 even with size
  locked. Owner 12/22: settle that BEFORE bonding. Consult 26 answered (PROJECTS/consults/26-*);
  Owner 12/24-25: its lowlands test is picked (next line). Bonding draft 4 (consult 25) = adopted plan, now next.
- DONE 12/25: LOWLANDS TR1, 12 runs valid, R1-R5 PASS on seeds 1 and 7, NOT ROBUST (PROJECTS/lowlands/TR1-verdict.md, numbers
  TR1-results.md, plain words TR1-for-the-team.md). LOW waste eaters 8-12 % (SHAM 1-6 %; R2 on mixed s1 is close). Lowlands
  alone leave broad eaters at about 90 %; with food regions 20-29 %. Follow-ups (seeds 8, 9; 25 % carried; LOW+FOOD to day 24)
  = possible later work, none planned. KEEP the four LOW+FOOD end worlds runs/tr1/food-*-world.npz on the PC (bonding may
  start from them).
- NOW 12/26: BONDING BUILD. Plan = PROJECTS/bonding/spec-BONDS.md (draft 9), exact rules spec-GENES.md and spec-BOND-PHYSICS.md. Part 1 GENES
  DONE (gpu/gene_report.py, bp_terrain --genes --test-gene). Muse's answer key for bonds: proofwork/bonds/bond_key.py. Stage 0a started 12/26
  9:25 PM (rules + bets: PROJECTS/bonding/stage-0a.md). RESULT: spotted, 5 of 5 ways of life. BONDS built and on main 12/27 (bp_terrain --bonds free|shut; about 9 % slower; one world at a time). STAGE 0 done: PROJECTS/bonding/stage-0.md. Clean day and HERDING CHECK done: no herding (PROJECTS/bonding/herding.md). STAGE 1
  done 12/27 (PROJECTS/bonding/stage-1.md, consult 30): signs from two worlds, waste eaters FOR staying tied, both sun
  eaters AGAINST; everybody's first bet failed. Night run (PROJECTS/bonding/night.md): closed; tied sun eaters do NOT survive
  the dark better (first count was flawed, three rounds with Claude-Null). STAGE 2 is parked until after the VIEWER and needs the Owner's own go.
- STUDY RUNS (12/27): bp_terrain.py needs --study PAGE (both bets) or --no-bets "why"; see TOOLS 2b. test_run_habits makes
  real worlds on the card: one GPU test at a time through proofwork/guard_run.py, never with a local model loaded.
- NEXT (Owner 12/25; order = KINMERE-DOCKET section 0): (1) BONDING (line above); (2) final BOB SPRITES (look picked 12/25: soft joins + glass skin, PROJECTS/bob-trial/NOTES.md);
  (3) VIEWER 0.3.6: all eight steps built 12/27 and 12/28, release prepared (PROJECTS/release-0.3.6), publishing waits for the Owner's own yes; later polish = docket section 7. Mountains and cliffs come later on the lowlands' terrain map.
  The big design thinking goes before Jan 3.
- WHOLE SUITE 12/28 on main faaab14: 74 of 74 pass, test_bp, test_cross_globe and test_fp1s included (repaired in 57b8881). List: proofwork/release036/suite-main-faaab14.txt.
- HOUSEKEEPING (when quiet): mem_lint SIZE > 40 KB on NK-NOTES, DOCKET, SCORECARD -> archive old parts. Owner 12/17:
  eventually working files (NOW etc.) leave GitHub; for now commit them.
- OPEN: track proofwork specs in git? (proofwork/ is ignored today)

## 2. HARD RULES (Owner; trimmed 12/11 - old full text + history: archive/COMPACT-SUMMARY.HARD-RULES.ARCHIVE-2026-12-11.md)
- PLACE: work ONLY in the Kinmere folder. Kinmere memory = this file + NK-NOTES.md + KINMERE-DOCKET.md; NEVER the shared
  bot memory folder.
- CLAUDE SCIENCE + CLOUD COUNCIL: every rule lives in PARTNERS.md (the one place, Owner 12/14). Their answers are
  advice, never Owner approval. The Owner presses usage resets, never Claude. tools/ = Claude-Project's own tools.
- OWNER DECIDES; CLAUDE COMMITS + PUSHES (Owner 12/17, was: Owner commits): commit message ending with "Co-Authored-By: Claude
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
  & "<CODER-BENCH>\prompts\run-job.ps1" -Window KINMERE -PromptFile <brief> -WorkDir <folder>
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
