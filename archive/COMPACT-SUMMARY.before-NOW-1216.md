## 1. NOW (replace this whole section at every checkpoint)
Updated 12/15 11:21 PM (after Study A); rewritten 12/15 8:23 PM (Owner awake and watching; previous NOW: archive/COMPACT-SUMMARY.before-sa-1215.md). BURN MODE until
12/15 11:59 PM (last WEEKLY reset credit; Owner presses it when the weekly bar hits <n>%; never run the 5-hour bar to <n>%);
from 12/16 LEAN until the Sun 12/20 11 PM weekly reset (memory usage-pacing-dec-2026; auto-compact 300K; check both bars).
- OWNER DIRECTION 12/15 (in force): ONE TRACK (world groundwork: chemistry -> poison -> Study A -> by-product BP-1); brain v2
  PARKED. Owner WATCHES live, plain English before/after, decisions as short tables with my pick first, he decides. Local
  team writes all code, one review per change. DETECT FIRST. Pictures early. CS reviews every spec BEFORE work begins.
  Predictions in the spec BEFORE a run; registered designs run as registered. Design value: EVOLUTIONARY FREEDOM (memory).
- START: PREFLIGHT.md + TRACKS.md. Workflow rules = runbook 1A ONLY; CS = PARTNERS.md (NEW CS CHAT 9d297766..., see there).
- WHERE: the MAIN checkout <KINMERE>, branch main (moved 12/16 4:07 AM; Owner wish: no
  worktree copies). Old worktrees retired and removed (ignored work files + one copy of saves/ moved into main). The GPU
  booking fix is now live for the FINETUNE window (it runs this checkout's tools/).
- REPO: main = 9c6064b, pushed to origin 12/16; branch claude/kinmere-memory-scripts-a21d8f pushed too. The 12/16 "did
  not land" check was a timing miss (the Owner's commit landed a moment later). Path fixes for the move are uncommitted.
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
  for tests). LIVE FOR FINETUNE since the move to main 12/16 (it runs this
  checkout's tools/). Remaining tiny gap: coder-bench run-job-priority.ps1 wipes every KINMERE line when it
  books/releases a JOB (run_batch re-adds its line before each step); proper fix = wrapper leaves '*-batch' lines alone.
- NEXT (in order): (1) spec v1.1 OWNER OK (12/15 late) -> BP-CODE task + brief (local team; split if > ~2000 words).
  (2) when the GPU is free (preflight!): run the sa_run/sa_report code review (prompt already rebuilt with P7); judge findings by recomputing.
  (3) install sa_run/sa_report (+ sa_main_chart) into gpu/. (4) BP-1 detect-first, then code tasks for the local team.
  (5) TOOLS FIX (GPU clash 12/15, NK-NOTES): run_batch.py one booking per whole batch (not per review step); tools/run-review.ps1
  waits for foreign bookings + books its own line. Local-team task + proof. Until then: preflight GPU line before every Qwen launch.
- PARKED brain v2 (spec-BV2). OPEN for the Owner: track proofwork specs in git?

