# Kinmere - compaction handoff (restructured 2026-12-11 at the v0.5 housekeeping pass; previous 2026-12-09)
READ ORDER after a compaction: (1) this file top to bottom, (2) KINMERE-DOCKET.md when planning, (3) the tail of
NK-NOTES.md (the detailed log). Old versions (stacked STATUS lines + history): archive/COMPACT-SUMMARY.ARCHIVE-2026-12-11.md
and archive/COMPACT-SUMMARY.ARCHIVE-2026-12-09.md - read only if an old detail is needed.
HOW TO UPDATE: REPLACE section 1 (at most 3 '- STATUS ' lines: fold older ones into the NOW text or NK-NOTES; the memory
linter flags more); durable rules -> 2-3, lessons -> 5; step-by-step history -> NK-NOTES.md log lines, not here.
TIMESTAMPS: never typed by hand -- use <CODER-BENCH>/prompts/stamp.py INSIDE the writing command (or
the placeholder NOW in double curly braces + stamp.py --fill <file>; never write that placeholder literally in rule text).

## 1. NOW (replace this whole section at every checkpoint)
Rewritten 12/15 10:32 AM (Owner awake and watching; previous NOW: archive/COMPACT-SUMMARY.before-pz-1215.md). BURN MODE until 12/15
11:59 PM; then LEAN. Brains are a REQUIREMENT - but the WORLD comes first.
- OWNER DIRECTION 12/15 (still in force): ONE TRACK (world groundwork: chemistry -> POISON -> Study A); brain v2 PARKED.
  Owner WATCHES live, plain English before and after every step, decisions as short notes with a recommendation, he decides.
  Local team writes all code, one review per change (QA, not ceremony). DETECT FIRST (runbook 1A step 1). Pictures early.
  Claude Science = partner for design forks, kept to what the step needs; get REAL NUMBERS before asking him (Owner 12/15).
- START: PREFLIGHT.md (python -B tools/preflight.py) + TRACKS.md. Workflow rules = runbook section 1A ONLY; CS = PARTNERS.md.
- WHERE: worktree <KINMERE>/.claude/worktrees/kinmere-phase-c2-analysis-277842 (branch
  claude/kinmere-memory-scripts-a21d8f). Owner commits HERE; then Claude in the main checkout: git merge --ff-only
  claude/kinmere-memory-scripts-a21d8f -> git push origin main -> anonymous curl of https://github.com/JaytheEternal/K1N-M3R3
  = 404 -> hash here.
- REPO: branch = d31c7cc, NOT YET PUSHED (main/pushed = 6921bc0). Uncommitted (~79 entries): Gate 1 P1/seeds + runs, G1
  capture, ALL of poison (gpu/: globe_cpu, chem_world, particles_globe.wgsl, globe_gpu, savegame, test_globe, + new
  pz_smoke.py, test_pz.py, pz_run.py), briefs/reviews/consults 24-26, runs/g1 + runs/pz, snapshots, docs. proofwork/ (specs)
  is git-ignored (open question: track specs?). Commit recipe = -m lines, both trailers in the LAST -m.
- DONE TODAY: GATE 1 PASS (spec-G1) -> G1 CAPTURE (snapshots/g1-capture/families.mp4: off / scrambled stay mixed; k 1024 and
  4096 swing B 0.5 -> 0.9 -> 0.5; A-lovers hold out at band edges) -> POISON detect-check -> CS 26 -> spec-PZ -> built.
- POISON (spec proofwork/spec-PZ.txt; notes proofwork/detect-poison.txt):
  * Detect-check (read-only probe proofwork/poison_probe.py): forces off, OTHER trail = ~40% of food (~22% of income); ~99%
    of trail leak returns to creatures. Forces on (k 1024): exposure follows the MAJORITY (majority ~9% at its peak, minority
    ~65%). CS 26: compare against INCOME not the +200 margin; danger = asymmetry (bistable); poison is free to make (cost
    needed before any evolving study).
  * Mechanic INSTALLED in gpu/: GlobeParams.poison_f16 (0..65536, 0 = today bit for bit), mutual (A harmed by ch3, B by ch2,
    genome word 1, byte per channel, 127), destroyed share counted (step() "poison_out", ledger error stays 0), per-family
    births ("births_a"/"births_b"). Proof test_pz.py Z1-Z8 PASS, planted bugs 9/9, CODE OK x2, suite 36/37 (+headless flaky).
  * Runner gpu/pz_run.py (--titrate / --grid --fmid F / --selftest): selftest 11/11, planted bugs 8/8 after fix round 1.
  * TITRATION DONE (runs/pz/titration, seed 1, forces off, 2 days): F_MID = 4096 (1/16). B share at day 2: none 0.53, 1/64 0.51,
    1/16 0.18, 1/4 0.07 (takeover under way), FULL 0.30 (B rose to 0.55 at day 0.5, then fell and LEVELLED: full poison does
    NOT tip the world; untested idea = families clump and shield each other). Chart snapshots/pz-titration-bshare.png.
- NEXT (Owner OK 12/15): run the 2 x 2 AS REGISTERED: cd gpu; python -B pz_run.py --grid --fmid 4096 (12 runs, 4 days, ~15
  min GPU) -> report runs/pz/grid/report.json -> read PRED-CS1 / PRED-CS2 / CONTROL by the coded rules -> explain to the Owner
  with a picture -> THEN the full-strength puzzle as its own small question (picture first) -> both to Claude Science.
  Pending small job PZ-CAP: 2 x 2 family timelapse with poison (gate1_capture's look; world_params has no poison argument).
- AFTER POISON: Study A (tastes evolve in the poison world; needs the Owner's COST principle: making poison costs the maker,
  defending costs the defender) -> more channels only if needed -> VIEWER PASS 1 -> brains -> viewer pass 2. Owner idea: revisit
  k 4096 as the standard chemistry strength after poison (docket).
- PARKED brain v2 (spec-BV2): keep jumps ON, mutation per BIRTH; calibrate brain senses in the chemistry world.
- OPEN QUESTIONS for the Owner: commit + push (d31c7cc + today); track proofwork specs in git?; why the family cycle is ~1 day.

