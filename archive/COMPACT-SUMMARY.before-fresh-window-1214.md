# Kinmere - compaction handoff (restructured 2026-12-11 at the v0.5 housekeeping pass; previous 2026-12-09)
READ ORDER after a compaction: (1) this file top to bottom, (2) KINMERE-DOCKET.md when planning, (3) the tail of
NK-NOTES.md (the detailed log). Old versions (stacked STATUS lines + history): archive/COMPACT-SUMMARY.ARCHIVE-2026-12-11.md
and archive/COMPACT-SUMMARY.ARCHIVE-2026-12-09.md - read only if an old detail is needed.
HOW TO UPDATE: REPLACE section 1 (at most 3 '- STATUS ' lines: fold older ones into the NOW text or NK-NOTES; the memory
linter flags more); durable rules -> 2-3, lessons -> 5; step-by-step history -> NK-NOTES.md log lines, not here.
TIMESTAMPS: never typed by hand -- use <CODER-BENCH>/prompts/stamp.py INSIDE the writing command (or
the placeholder NOW in double curly braces + stamp.py --fill <file>; never write that placeholder literally in rule text).

## 1. NOW (replace this whole section at every checkpoint)
Updated 12/13 11:22 PM - BURN MODE until the last reset credit is pressed (by 12/15 11:59 PM); then LEAN MODE. Brains are a REQUIREMENT.
- WHERE: ALL work lives in the WORKTREE <KINMERE>/.claude/worktrees/
  kinmere-fresh-session-e13eb4 (branch claude/kinmere-fresh-session-e13eb4). Owner commits there with Claude's paste-ready
  Set-Location command (+ trailers, sec 2); then Claude, in the main checkout <KINMERE>:
  git merge --ff-only claude/kinmere-fresh-session-e13eb4 -> git push origin main -> curl https://github.com/JaytheEternal/K1N-M3R3
  = 404. AFTER EACH PUSH: write the pushed hash here. Claude Science answer files may land in the MAIN checkout reviews/ ->
  move them into the worktree reviews/ before any ff-merge.
- REPO: last pushed 7ad57d8 (see STATUS); before that 508ee2e (12/13 9:05 PM, Owner commit, both trailers: forest_ref + GPU ForestRig + run_batch + TOOLS/HANDOFF-DEEP).
  UNCOMMITTED (next commit, BOTH trailers): README.md ROUGH DRAFT (what Kinmere is / how it works / how to run; NO
  local-team content, Owner 12/13; verify python version + baseline_run flags + step order, then drop the draft banner),
  tools/test_run_batch.py (LINT-TIDY), batch-d files + reviews/code-*-review-prompt.txt, notes/handoff/NOW lines.
  Qwen4 UNLOADED, GPU booking clear. LICENSE: standard MIT, no change needed. About: fine; add 'brains' only once v2 ships.
- STATUS 12/14 3:47 AM (RESUME HERE; supersedes all below). F-c FORESTS DONE + INSTALLED in gpu/ (UNCOMMITTED: commit command
  given to the Owner; after his commit: ff-merge main, push, 404 check, hash here). Proof test_fc.py FC PROOF OK (C1-C12),
  planted bugs 19/19 by named checks, suite 34/34 (+flaky headless_gpu), lints 0. spec-FC v2 = tree store cap
  (forest_store_max, default 2^30). NEXT GPU: F-d viewer tint (proofwork/spec-FD.txt; review then jobs on qwen4-128k),
  spec-BT2 run_batch fixes (incl. X9 unload before suite). CHEMISTRY: council 01 + CS 16 plan (HANDOFF-DEEP #science
  COUNCIL 01); proofwork/spec-CH1-SKETCH.txt Gate 0/1 + CS 17 revisions R1-R8 -> next: Qwen4 spec review, then a job
  spec. OWNER DECIDED 12/14 3:55 AM: FORCES IN THE WORLD (HANDOFF-DEEP #science); chem push added after the brain push.
  PUSHED 12/14 3:59 AM: 7ad57d8 (Owner merge of his 2 GitHub README web commits, finished README kept; F-c = 1383903); 404 OK. COUNCIL WORKFLOW: answers via the sites' own Download buttons (Owner clicks Save in
  PRE-COMPACT 12/14 4:23 AM: COUNCIL ROUTE = CLAUDE IN CHROME (tested: silent download, byte-identical; TOOLS.md + memory
  research-council). Computer use on the Claude app's own window is REFUSED by design (never ask again). Preferred browser
  stays Built-in. NEXT (burn): (1) Qwen4 spec review of spec-CH1-SKETCH (+ Owner decision: forces in the world) -> CH1
  job spec; (2) F-d viewer tint (spec-FD) on qwen4-128k; (3) spec-BT2 run_batch fixes; (4) council packet 02 must state
  'writing is mandatory'. Uncommitted since 7ad57d8: COMPACT-SUMMARY, HANDOFF-DEEP, TOOLS only.
  12/14 4:43 AM OWNER CATCH: packet 01 never told the council about REAL BONDS (specs/IDEA-bonds-eating.md, B1-B7; our split from Neural Kimchi's sticking-by-closeness). The council's main worry ('force-only selects foraging, not kin structure; no benefit to kin proximity') assumed chemistry is the ONLY kin route. Packet 02 MUST state the bonds roadmap as a fact and ask what chemistry's own job + yardstick should be. Gate 0/1 unaffected (physics probe); Study A's measure + stop rule (CH2) wait for that answer.
  12/14 5:15 AM COUNCIL 02 DONE (reviews/council/02-chemistry-job/, Claude synthesis). OWNER DECIDED: (1) order = Gate 1 -> poison study (forces off) -> Study A inside the poison world; brain v2 on its own track. (2) Study A primary = CS gene selection + GPT cross-lineage response; family clustering reported only (habitat + write corrected). (3) CH1 adds: A-only/B-only presets (chem_preset 2/3), one chemistry-genome gene block with reserved words copied whole at birth, push order line (smell/brain + chem (+ future springs) -> one clamp -> cost). NEXT AT 7:10 AM RESET: fold (3) into spec-CH1 + task-CH-CODE2 (presets 2/3), write CH-WIRE + CH-PROOF briefs (qwen4-128k, no -CheckCmd; suite after unload), run as a batch. Then refresh the docket ORDER NOW block (one authoritative order, superseded lines marked; forests DONE). Council copy = python -B tools/council_docket.py <out> (ONE docket; never maintain two). Chrome: Claude may open it + tabs any time (Owner).
  12/14 7:28 AM PYTHON = 3.15.3 now (Owner updated; Claude added pillow + imageio-ffmpeg); suite 33/34 (flaky headless_gpu only). spec-CH1 v2 done; BATCH proofwork/batch-1214-ch.batch RUNNING (CH-CODE2 -> CH-WIRE -> CH-PROOF, qwen4-128k, no suite in batch). After it: unload, run gpu/run_checks.py in proofwork/ch_wire, planted bugs (mutate.py), install into gpu/, scorecard rows. CH1 DONE 12/14 9:34 AM: installed in gpu/ (chem_world.py, test_ch.py + 5 wired files), test_ch 8/8, planted 21/21 (after CH-PROOF2 fixed zero-slope G3/G4), suite 34/35 (flaky headless_gpu), chem-off fingerprint identical; COMMITTED + PUSHED 22c8535 (404 check OK). NEXT: Gate 1 spec -> SPEC v1 12/14 9:50 AM: proofwork/spec-G1.txt (draft + V1-V8 from Claude Science 19). N 128 (my N 320 was a slip). NEEDS a small build first: CH1b chem_scramble (random sign per creature/step/axis, default off) = the movement-cost control; then calibration + 30 runs + 3 B-only code checks. OWNER OK CH1b. CH1b CODE batch was launched WITHOUT the Qwen4 spec review (Claude slip, Owner caught it) -> stopped, review-only batch proofwork/batch-1214-ch1b-review.batch running (-> reviews/spec-CH1B-review.txt), THEN fix tasks + relaunch proofwork/batch-1214-ch1b.batch (folder proofwork/ch1b reset; mutants proofwork/mutants-CH1B.txt ready). BRAIN V2 TRACK RESTARTED 12/14 10:02 AM (Owner reminder; the approved 12:31 AM 'v2 CPU prototype in parallel' was never started): spec proofwork/spec-BV2.txt (sketch + CS 20 W1-W10 folded) ; next, Qwen4 spec review batch, then BV2-REF/PROOF/SENSE/EVO jobs. (calibration run + A/B/A+B x k ladder).
  Docket section 0 = the ONE authoritative order now (old ones 0b/0c superseded; backup archive/KINMERE-DOCKET.before-1214-order.md). GPT-council chat is now window (53) (TOOLS.md). OWNER 12/14 ~7:35 AM: do NOT install torch or cupy; ROCm question dropped (a Linux edition of Kinmere may come one day; not now).
  12/14 4:46 AM OWNER DECISION: EVERY council packet carries the WHOLE design plan as attachments (KINMERE-DOCKET.md + specs/IDEA-bonds-eating.md, current copies at send time) so every seat knows the roadmap (bonds = our kin route, split from Neural Kimchi). Only Claude's usage matters; ChatGPT is the one seat with upload limits (fine for now). Upload via Claude in Chrome file_upload. Blind rule still holds for the QUESTION (argue against first; our preferred answer not stated); the roadmap is context, not an answer.
  the Windows dialog) + watch_file on <HOME>/Downloads/*.md --move-to the council folder; CS via inbox +
  watch_file --consult NN. Relay (tools/council_relay.py) proven but BLOCKED by the sites (kept, not used).
- STATUS 12/14 2:21 AM (RESUME HERE; supersedes below where they differ). New 5-hour window from 2:15 AM (Owner awake, gaming).
  GPU: batch proofwork/batch-1214-fc3.batch RUNNING on qwen4-128k (64k unloaded): FC-CODE2 (spec-FC v2 STORE CAP:
  smax = p.forest_store_max default 2^30, FEParams.pad -> smax, room = smax - st; spec v1 kept as spec-FC.v1.txt) ->
  GATE selftest -> COPY into fc_wire -> GATE smoke (must now pass forests on) -> FC-PROOF (task updated: C5 overflow
  via ch1, C11 store cap; v1 task kept) -> suite + unload. Claude B-rule edit: proofwork/fc_wire/globe_cpu.py +2 lines
  (forest_store_max field + assert) = CLAUDE-SMALL row due. AFTER: test_check, planted bugs (mutants-FC), install into
  gpu/, scorecard, NK-NOTES, commit command. COUNCIL: DeepSeek + Gemini answers pasted to GPT-council (tab-1) asking for
  council-01-synthesis.md as a DOWNLOAD; watch_file is watching <HOME>/Downloads/*.md -> moves into
  reviews/council/01-chemistry-v1/. CS consult 16 WRITTEN (reviews/inbox/16-council-on-chemistry-v1.md, OPEN) -> send
  'Check the Kinmere inbox' in the CS chat (seed tab) once the synthesis lands.
  UPDATE 12/14 3:15 AM: FC-CODE2 OK (128k, 387 s), both gates passed (smoke OK with forests ON), FC-PROOF running (booked ~3:45).
  Synthesis DOWNLOADED (pane shows a Windows Save dialog = Owner clicks Save; watcher moved it in: council-01-synthesis.md
  36 KB). Council verdict: redesign pre-run checks + causal controls, then proceed; staged: mechanics audit -> fixed-
  phenotype test -> evolutionary force pilot (social ch 2/3 only, foraging control, inheritance-scramble) -> poison ->
  brain bridge. KEY OWNER QUESTION (after CS 16): is chemistry v1 testing (1) gradient navigation, (2) lineage feedback or
  (3) chemistry as a substrate for brains? CS 16 ANSWERED 12/14 3:18 AM (HANDOFF-DEEP #science COUNCIL 01): revised plan
  Gate0 -> Gate1 -> Study A -> Study B; OWNER CHOICE asked: forces in the world (CS) vs senses only (Gemini).
  UPDATE 12/14 3:23 AM: FC3 batch done: FC-CODE2 OK, smoke OK (forests on), FC-PROOF max turns; Claude ran it: 7 checks PASS,
  failures = spec slips (C3 world overflows even forests-off; C6/C7 call; C10) -> spec-FC 'V2 PROOF FIXES' + FC-PROOF2
  fix job RUNNING (proofwork/job-1214-fc-proof2.ps1/.log, qwen4-128k, no suite inside). AFTER: unload, full suite,
  test_check, mutants-FC, install fc_wire -> gpu/, scorecard (+CLAUDE-SMALL row for globe_cpu +2), commit command.
  UPDATE 12/14 3:29 AM: FC-PROOF2 OK (128k, 7 turns, FC PROOF OK); model unloaded; test_check read = sound. 19 planted bugs
  RUNNING (proofwork/mutants-FC.txt -> mutants-FC.log; GPU booked 'FC planted bugs' -> book.py del when done). DO NOT touch
  proofwork/fc_wire while mutate runs. Then install + full suite + commit. Chemistry: proofwork/spec-CH1-SKETCH.txt
  (Gate 0/1 design: gene buffer = 4 int8 gains per slot, force beside smell, preset A/B lineages) -> CS + Qwen review.
  UPDATE 12/14 3:32 AM: planted bugs 18/19 (missed world-level forest overflow; 2 fake catches from my mutant typo) -> spec C12 +
  FC-PROOF3 job RUNNING (job-1214-fc-proof3.ps1/.log); then rerun proofwork/mutants-FC-rerun.txt (3) -> install + suite.
  CS consult 17 SENT (watch_file --consult 17 running).
- STATUS 12/14 1:01 AM (RESUME HERE; supersedes the 12/14 12:3x block below where they differ). F-c: FC-CODE (fc_code) DONE in
  substance (job killed by the 64k context watchdog AFTER the work; Claude reran: FC SELFTEST OK). FC-WIRE (fc_wire)
  edits ALL done exactly per spec (diff checked; watchdog killed it at the end on 64k) + fc_wire_smoke.py written.
  Claude ran the smoke: plain OK, brains OK (forests-off fingerprints hold), forests FAIL at step 477: tree STORE u32
  OVERFLOW (store max 4.2e9 on N16 sun 6000; capture ~9.5M/step on the richest square; drip 1/17200 per step ->
  equilibrium ~1.6e11). SPEC GAP = CLAUDE'S (never sized the store; slip). FIX NEXT: spec-FC v2 = store as u64 (two u32
  buffers lo/hi or array<vec2<u32>>; get_store/set_store/store_total/T.store follow), check field ch0 headroom with drip,
  then FC-CODE2 job (team; qwen4-128k per the new TOOLS rule) -> copy into fc_wire -> smoke -> FC-PROOF (128k) + suite.
  Qwen4-64k STILL LOADED (unload or reload as 128k). COUNCIL: packet 01 (chemistry v1) answered by all 3 (reviews/council/
  01-chemistry-v1/: deepseek-council.md + gemini-council.md saved raw, gemini hash-verified; GPT answer still only in its
  tab). Both say REDESIGN not reject (food-gain trap, local family null, physics/signal check first, writing has no payoff,
  poison earlier; Gemini lone dissent: chemicals as brain SENSES not forces). NEXT: Owner OK'd building the COUNCIL RELAY
  (localhost-only server serving reviews/council to the 4 council origins so tabs pull/post text without Claude's context
  or the Owner's clipboard; never touch his clipboard again); then GPT synthesis; then CS consult (reads the files) to
  answer the critiques + revise chemistry v1.
  UPDATE 12/14 1:08 AM: GPT answer SAVED (gpt-council.md, layout of 1 formula + 1 table repaired, noted in its header) ->
  all 3 raw answers on disk. RELAY BUILT + PROVEN (tools/council_relay.py, test 31/31, planted 9/9) but BLOCKED by
  the browser for every council site (CSP / local-network protection / popups open in place) -> not usable; asked
  the Owner about the download route (page saves a .md via the browser download; watch_file moves it in) = needs his
  OK (downloads rule) -> OWNER OK 12/14 1:13 AM: Claude may DOWNLOAD council pages/answers as needed (standing, council
  only; Gemini has its own 'Download code' button on .md blocks). LEAN until the 2:10 AM reset (Owner, 92%). NEXT:
  (Owner 12/14 1:16 AM: DeepSeek .md blocks have their own Copy/Download buttons too; GPT-council gives a downloadable .md
  when asked, esp. for synthesis; Claude-council (Sonnet, Owner's other Anthropic account) is primed as a backup
  synthesizer seat, also gives .md.) Use each site's OWN Download button first; Blob only as fallback -> watch_file --move-to council folder; GPT synthesis (paste DeepSeek + Gemini answers into tab-1) -> CS consult 16.
- (STATUS 12/14 12:31 AM (RESUM... block retired 12/14 3:47 AM; full text in archive/NK-NOTES.ARCHIVE-2026-12-13.md.)
- (STATUS 12/13 11:22 PM (RESUM... block retired 12/14 2:21 AM: burn-mode setup; full text in archive/NK-NOTES.ARCHIVE-2026-12-13.md.)
- (STATUS 12/13 7:28 PM (RESUME... block retired 12/14 1:01 AM: F-a/F-b/batch tool history; full text in archive/NK-NOTES.ARCHIVE-2026-12-13.md.)
- (STATUS 12/13 11:07 AM block retired 12/13 11:22 PM: FP1 S + E1 + F-a history; full text in archive/NK-NOTES.ARCHIVE-2026-12-13.md.)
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
