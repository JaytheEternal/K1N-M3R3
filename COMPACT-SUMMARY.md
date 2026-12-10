# Kinmere - compaction handoff (restructured 2026-12-09 03:51 PM EST at the Owner's request)
READ ORDER after a compaction: (1) this file top to bottom, (2) KINMERE-DOCKET.md when planning, (3) the tail of
NK-NOTES.md (the detailed log). Old version of this file (22 stacked NOW blocks + history):
archive/COMPACT-SUMMARY.ARCHIVE-2026-12-09.md - read only if an old detail is needed.
HOW TO UPDATE: REPLACE section 1 (never stack a second NOW block); add durable rules to 2-3, lessons to 5; put the
step-by-step history in NK-NOTES.md (log lines), not here. TIMESTAMPS: never typed by hand -- use <DEV-ROOT>\Documents\coder-bench\prompts\stamp.py
  INSIDE the writing command (or write the placeholder NOW wrapped in double curly braces, then run stamp.py --fill <file>; never write that
  placeholder literally in rule text: --fill replaces EVERY copy in the file, 12/9 10:09 PM slip). Rule since 12/9 9:31 PM (3 slips 12/9).

## 1. NOW (replace this whole section at every checkpoint)
Updated 12/10 5:20 AM. Usage at last screenshot: 5-hour <n>% (resets 5:20 AM), weekly <n>% (Sun 11 PM). Effort High.
- WHERE: WORKTREE <KINMERE>/.claude/worktrees/kinmere-fresh-session-e13eb4
  (branch claude/kinmere-fresh-session-e13eb4). Owner commits there: Set-Location "<worktree>"; git add -A; git commit
  -m "..." -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"  (ALWAYS give the Set-Location form). Then
  Claude: cd Kinmere main checkout -> git merge --ff-only claude/kinmere-fresh-session-e13eb4 -> git push origin main
  -> curl anon = 404. Claude shows in Contributors only once the repo is PUBLIC; GitHub Organization before release.
- REPO: main == origin/main == 14ec3dd (V5B). WAITING FOR OWNER COMMIT: V5C (brains in the world) + first S0 year.
- DONE 12/10: v0.4 save/load+rewind; v0.4.1 controls guide; V5A clock + baseline recorder + BASELINE YEAR 1
  (runs/baseline_y1, snapshots/09: ~390k, crowds 35-56); V5B brain module (brain.py/brain.wgsl, GPU==CPU);
  V5C brains wired into globe_cpu/globe_gpu/particles_globe.wgsl + gpu/test_brains_globe.py: ALL 6 files == dry run,
  BRAINS GLOBE OK, BRAIN SELFTEST OK (python -B brain.py --selftest), BASELINE SELFTEST OK, HEADLESS OK gpu+cpu,
  MENUTEST OK. FIRST S0 YEAR (n0 5, H64, 582 s): NO die-off, steady ~327k (baseline 390k), NO crowds (busiest
  square ~30 vs ~200), fewer trail flecks (move less), genes evolve as baseline, err 0 (runs/brains_S0_n5/REPORT.md,
  snapshots/10 + compare_year_end_baseline_vs_S0.png). GPU booking released, no model loaded.
- SPEC v0.5 (specs/SPEC-v0.5-brains.md) Owner answers: D2 H=64; D3 senses ONE AT A TIME measured vs baseline: S0 done
  -> S1 food slope -> S2 energy -> S3 my square -> S4 other slopes -> S5 sunlight -> S6 crowd -> S7 my speed; D4
  outputs push u, push v, split (>0); D5 ladder 5->50->500->5000 only if all die (NOT needed at S0); D6 copy+mutate,
  no learning; D7 upkeep 0; D8 exact, brains-off == v0.4; D9 rewind stores only changed brains; D10 colour by brain
  family.
- NEXT: (1) Owner commit -> push. (2) V5D: save/load + rewind WITH brains (saves lack brains now) + recorder final
  save + brain measures in the log (split-yes share, mean push size, distance moved per 100 steps). !!! Qwen3.8
  writes the V5D proof file (rule resumed). (3) V5E viewer brain options + colour by brain family. (4) S1 run.
- SCRATCH TOOLS (scratchpad <HOME>/AppData/Local/Temp/claude/s/708590882897/scratchpad): run_s0.py N0
  [STEPS] (from gpu/; gpu/ first on sys.path; final save), render_run.py <run> <outdir> <prefix> (pictures from
  saves, loads with brains off), v5c/ dry-run copy. Promote run_s0 into the repo during V5D (generalise per stage).
- LESSONS TODAY: Qwen4 Write breaks on brace+double-quote in file text (use dict(...)); scratch-dir module copies
  shadow gpu/ imports.
- OPEN / LATER: HOUSEKEEPING PASS after v0.5 (section 2); ground-layer view option; mouse-pointer question;
  try computer-use screenshots at the next visual check.

## 2. HARD RULES (Owner)
- Work ONLY in <DEV-ROOT>\Documents\deepseek-harness\Kinmere (from 12/9 the session itself starts here).
  Kinmere memory = this file + NK-NOTES.md + KINMERE-DOCKET.md; NEVER the shared bot memory folder.
- The Owner decides everything and COMMITS (Claude never commits). Claude gives a paste-ready commit command at each
  passing job, then PUSHES after every Owner commit and checks the anonymous view = 404 (private repo
  github.com/JaytheEternal/K1N-M3R3, branch main, MIT 'Jay the Eternal'; gh = "/c/Program Files/GitHub CLI/gh.exe").
  Ask before irreversible repo actions (delete, make public, rename, revert a worker's change).
- Local models write ALL Python and WGSL. Claude writes specs, briefs, reviews, docs, and small run/check scripts;
  Claude may do mechanical file setup (placeholders, copies, assembling proven pieces).
- Retry ladder: try 1-2 whole job, try 3 = the job split into smaller pieces (local team), then Sonnet/Haiku or Claude,
  whichever costs less usage.
- PROOF RULE (Owner 12/9): claims (AI or human) count only when tested. When Claude disagrees, Claude TESTS it.
  Picture checks must call the REAL code and compare with physics.
- Never read .env/keys/credentials; never print a key. No downloads/installs/GPU model loads without OK, EXCEPT the
  MCP free-use tools studio_status, list_models, plan_load, load_model, unload_model, chat, cancel.
- Never touch ACLs/admin/blocked folders (<UNSLOTH-DIR>, Ollama, "DONT LOOK HERE"); never edit the bot repo or the
  fine-tune project.
- Owner is not a coder: paste-ready commands (one per powershell block) or numbered clicks. Every technical result =
  table technical | value | plain English. Explanatory style with Insight blocks. Report own slips openly.
- Usage: the WEEKLY limit matters; the 5-hour one only for not stopping work. Delegate to the local team.
- Science partnership: translate the Owner's real-world ideas into accurate sim physics; correct facts gently.
- Snapshots: every milestone -> snapshots/NN_date_milestone/ + row in snapshots/PROGRESS.md + SendUserFile sheet.
- EFFORT (Owner 12/9): assume the effort shown in the Owner's latest usage screenshot (bottom bar, e.g. 'Opus 5.5 High'; 'Extra' made turns costly). Say when to switch: routine runs/logs = medium, specs + GPU/maths reviews = high, big architecture calls = max.
- MEMORY FIRST (Owner 12/9 9:48 PM): memory/rules/protocol work always comes before project work. Owner declined
  the app's Projects (Beta) feature: do not use 'Continue in project'; Kinmere stays a normal top-level session.
RULES ON TRIAL (Owner 12/9 9:34 PM: prove our rule changes help, not confuse): stamp.py, Qwen3.8 proof writer,
  co-author line, junk-delete OK. At each audit report per rule: used? helped? confused? -> keep / simplify / drop.
STANDARD WORKFLOW (Owner 12/9): every so often restructure this memory + audit that procedures are still followed
  (the project has no end date and is complex). Propose one at quiet moments.
HOUSEKEEPING (Owner 12/10 5:11 AM): the CODE gets the same periodic care as the memory. Goal: the codebase stays economical
  to read and write, for a human AND for Claude (not overbuilt). One HOUSEKEEPING PASS = (a) memory audit (above) +
  (b) code tidy: list old/unneeded tests, dead code, superseded *.CC1/*.SNAP1/*.TW copies, stray scripts, stale
  briefs/runs; table per item (keep / archive / delete + why); Owner OKs the list; deletions via the Owner's commit
  (frozen-test copies only after the code they guard is retired). WHEN: propose one at each version boundary
  (e.g. after v0.5) or when a file/folder feels hard to read; never mid-experiment.
- !!! PROOF WRITER: RESUMED (Owner vote + Claude agreed 12/10 5:15 AM; it was skipped in v0.4.1-V5C = Claude wrote the tests,
  faster but costly). From V5D on: Qwen3.8 writes every SIZEABLE proof file; Claude keeps small run/smoke/picture scripts.
  Original rule (Owner 12/9 9:27 PM): from the NEXT sizeable proof on, Qwen3.8 (local test writer, a different model
  from the coder Qwen4) writes the proof scripts from the spec's exact maths; Claude reviews them and PROVES THE PROOF
  (self-test against known-good code / one reference picture) before any coder run. Ladder: Qwen3.8 tries 1-2 ->
  split -> Claude. Swap models in VRAM between writer and coder (both may not fit). Cost order for any job: local
  (no usage) -> cheapest Claude model that can do it right (Sonnet/Haiku subagent) -> Claude itself.
- CO-AUTHOR (Owner 12/9: "we're a team"): EVERY commit command Claude gives ends with the extra part
  -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"  (GitHub then shows Claude as co-author, as on the
  bot repo). Commits before 1d17f3b lack it; do NOT rewrite history for it (force-push) unless the Owner asks.
  "Sylas" = TEAM SYLAS (named after the first project, DeadLeagueBot): the Owner + local team + all Claude-Project
  variants; it already covers the local team, so NO separate Qwen4 credit line. The Claude trailer adds the one
  member GitHub can't otherwise show. Cloud Council = brainstorm/research advisors, not contributors (Owner's call).
- JUNK (Owner 12/9): Claude may delete junk files (worker leftovers, stray scratch scripts) without asking; look first,
  say what went. Generated output folders go in .gitignore instead (gpu/snaps/ = test pictures, regenerated).
- Owner setup note: start Unsloth Studio BEFORE Claude (the MCP link connects only at session start).

## 3. RECIPES
- WORKER: MCP load_model model unsloth/Qwen4-35B-A3B-GGUF, variant UD-IQ2_XXS, max_seq_length 65536, kv_cache_type
  q8_0, kind llm, device gpu (RELOAD this way after any review panel: auto-loads come back with a smaller context).
  Run (Bash, run_in_background): cd gpu && powershell -NoProfile -ExecutionPolicy Bypass -File
  "<DEV-ROOT>\Documents\coder-bench\prompts\run-local-agent.ps1" -PromptFile <brief> -WorkDir "...\Kinmere\gpu"
  -Label kinmere-XX -Role coder -TestCmd "<exact>" -Model "unsloth/Qwen4-35B-A3B-GGUF" -MaxTurns N -StallMinutes N
  -MaxMinutes N. Only the TestCmd may run. Result: DSH Outputs\local-agent\<label>.json (utf-8-sig).
  "MODEL MISMATCH served <synthetic>" + exit 1 -> look for "Prompt is too long" (context overflow).
- !!! BEFORE ANY BRIEF: does the job need a NEW sizeable test/proof file? -> Qwen3.8 writes it first (PROOF WRITER rule,
  section 2); Claude proves it (mutations fail); only then the coder brief. (Dropped once in v0.4.1-V5C: Owner 12/10.)
- BRIEFS: self-contained (no "read the spec"); paste exact snippets (wgpu dispatch/readback); say "edit ONLY <file>;
  if something else is broken, STOP and report"; for big files = Claude copies a proven template, worker makes
  TARGETED edits (quoted old -> new); say when "FAILS: N" is the expected success.
- AFTER EVERY RUN: powershell -NoProfile -ExecutionPolicy Bypass -File
  "<DEV-ROOT>\Documents\coder-bench\prompts\after-run.ps1" -Label <l> -Note "<..>" [-Lesson "<..>"]
  [-ReleaseBooking KINMERE]; plus a LOCAL-TEAM-SCORECARD.md row per job.
- REVIEW PANEL (DeadLeagueBot method): reviews/<job>/build_prompts.py (header = what + design WHYs + allowed ranges
  FROM THE CODE'S ASSERTS; one question per Qwen4 call, --max-tokens 30000 --timeout 2400) + run-panel.ps1
  (gpt-oss-64k medium 12000, gemma4-12b-64k 16000, ministral-3-8b-32k 4000). Label every claim by a GPU/numpy test;
  append rows to coder-bench\prompts\REVIEWER-FINDINGS.csv (ASCII) + a REVIEWER-PERFORMANCE.md section.
- GPU BOOKING: Claude-Handoffs\GPU-BOOKING.md, one line per window, UTF-8 BOM + CRLF (after-run's release can drop
  the BOM: restore it). Own line only; never unload another window's model; big sim runs need ALL LLMs unloaded.
- WGSL 64-bit: u32 -> i64 only via u64; shift amounts u32; literals li/lu; no early return before a barrier; 2-D
  dispatch index gid.y*(groups_x*256)+gid.x; explicit layouts need BufferBindingType.read_only_storage for every
  var<storage, read>; layout "auto" = each entry point uses exactly its bindings.
- SHELL TRAPS: heredocs eat backslashes in Python strings (use chr(92) or raw paths); never PS 5.1 Get/Set-Content
  on non-ASCII files; shared files = append own lines only; runs.csv only via run-local-agent.ps1.

## 4. FILES + FROZEN TESTS (cmp file vs .TW.py before trusting any result)
- Globe: gpu/globe_geom.py (G1), globe_cpu.py (G2 answer key), field_globe.wgsl (J1), particles_globe.wgsl (J2),
  globe_gpu.py (J4 GpuGlobe = FieldRig + M4 driver), snap_globe.py + globe_colors.py (pictures), budget_globe.py (G6),
  check_globe_wgsl.py. Spec: specs/SPEC-G1-globe.md v0.2.4 (copy gpu/SPEC-G1-globe.md must stay identical).
- Frozen: test_globe_geom.TW.py 5738a0ad; test_globe.TW.py 34e3b686 (T7-T12); test_field_globe.TW.py 6f8b5c38;
  test_cross_globe.TW.py 6f12a0b1; flat world: test_field.TW.py, test_world.TW.py.
- Records: LOCAL-TEAM-SCORECARD.md (row per job), reviews/J1, reviews/J2, reviews/G6-budget.txt, briefs/.
- Cleanup candidates (ask first): gpu/globe_geom.CC1.py, gpu/world_cpu.CC1.py, gpu/snap_world.SNAP1.py.

## 5. LESSONS (short; details in NK-NOTES + PROMPT-CHECKLIST)
- 12/10: runner allows ONE -TestCmd only. Dry-run every brief on a scratch copy first (apply the same edit list by
  script) + mutation-test it: 7 jobs in a row came back identical. Viewer speed checks fail while Qwen is loaded.
- 64K worker context: self-contained briefs + targeted edits on proven templates pass first try (J1-J4).
- Workers invent APIs when the brief is silent -> paste exact snippets. Workers may "fix" the wrong file -> "edit ONLY".
- Symmetric cases hide bugs (identity frames hid the map row/column mix-up); test with asymmetric cases.
- My own checks must call the worker's real code, not my re-typed formula (G5).
- Review headers must give the ranges the code allows, not the defaults (J2 vmax16).
- Check our own files before answering what is planned (bonding slip 12/9: it was already approved).

## 6. POINTERS
- KINMERE-DOCKET.md = all ideas/plans/status (version order: globe DONE -> v0.3 live viewer + pause/speed -> v0.4
  snapshots/rewind -> brains -> bonds B1-B7 -> eating B8 -> stealing B9). Handoffs keep ONLY this pointer.
- NK-NOTES.md = detailed log (append a dated line after each step). archive/ = old handoff versions.
- RELEASE-IDEAS.md = forward-thinking release ideas (exe packaging, team GitHub org); read only when release work starts.
- snapshots/PROGRESS.md = picture milestones. Claude-Handoffs/THREE-WINDOW-PLAN.md = window coordination.
