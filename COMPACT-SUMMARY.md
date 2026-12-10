# Kinmere - compaction handoff (restructured 2026-12-09 03:51 PM EST at the Owner's request)
READ ORDER after a compaction: (1) this file top to bottom, (2) KINMERE-DOCKET.md when planning, (3) the tail of
NK-NOTES.md (the detailed log). Old version of this file (22 stacked NOW blocks + history):
archive/COMPACT-SUMMARY.ARCHIVE-2026-12-09.md - read only if an old detail is needed.
HOW TO UPDATE: REPLACE section 1 (never stack a second NOW block); add durable rules to 2-3, lessons to 5; put the
step-by-step history in NK-NOTES.md (log lines), not here. TIMESTAMPS: never typed by hand -- use <DEV-ROOT>\Documents\coder-bench\prompts\stamp.py
  INSIDE the writing command (or write the placeholder NOW wrapped in double curly braces, then run stamp.py --fill <file>; never write that
  placeholder literally in rule text: --fill replaces EVERY copy in the file, 12/9 10:09 PM slip). Rule since 12/9 9:31 PM (3 slips 12/9).

## 1. NOW (replace this whole section at every checkpoint)
Updated 12/9 10:17 PM: HANDOFF TO A FRESH SESSION (Owner starts it himself in the Kinmere folder, as claude-dev).
  Effort HIGH. Usage: pace to Sunday's reset (weekly ~<n>% at 9:47 PM), 2 Duet resets left.
- WHY a fresh session: the old session was started from DeadLeagueBot, so its memory stayed the BOT index even after
  detaching + moving its folder (checked after compaction 12/9 10:07 PM). A session STARTED in the Kinmere folder gets
  the Kinmere memory slot: <HOME>/.claude/projects/<PROJECT-MEMORY>/memory
  FIRST JOB of the new session: look at the memory block in context. Kinmere slot = MEMORY.md with 2 lines
  ('KIN-mere memory home' + 'Owner profile'); the bot index (DeadLeagueBot flags, Twitch items) must be ABSENT.
  Report the result to the Owner in a table. If the bot index still shows, tell the Owner; do not use it.
- REPO: clean, pushed up to 2099f4f (P5c), anon view 404 (web + API). Contributors box 'claude': look again 12/10.
- v0.3C creature symbols: P5a/P5b/P5c DONE, proven, committed. Owner live test 12/9: looks great, but a MASS --
  ~8 creatures per ground square (200,000 alive = cap on N=64), symbols up to 0.45 x square wide cover the ground
  ~3 layers deep, so the clusters (ground colours) are hidden.
- OWNER DECISIONS 12/9 ~10:20 PM (do these next, in this order unless the Owner says otherwise):
  1. P5e SYMBOL SIZE: radius factor 0.45 -> 0.20 (r = min(24, s * 0.20 * (0.5 + 0.5 t))) and symbols start at
     s >= 12 screen px (was 6). Owner: "we can change again if we dont like it". Steps: update the spec (D3 + P5b
     formula, dated), brief Qwen4 with QUOTED old -> new edits in gpu/paint_globe.wgsl (find the 0.45 and the 6.0
     threshold; maybe painter.py), then Claude updates the proofs that hard-code 0.45 / 6 (check_glyphs.py: its
     fixtures use S_PX = 24, still >= 12; check its r maths) -- run gall/wall/p1-p3/sphere + viewer headless gpu+cpu;
     Owner live test; commit.
  2. POPULATION (Owner's original vision): the world STARTS with the lowest possible number of creatures and fills up
     naturally; raise the cap to ~450,000. Needs a short spec first (Owner approves): (a) 'lowest possible' = the
     smallest n0 that survives reliably -> MEASURE it over several seeds (proof, not a guess); (b) cap 450k: check
     GPU memory (parts buffer bytes = cap x row bytes) and speed (G6: ~225k at ~92 steps/s on N=418; measure 450k);
     (c) viewer + bench defaults (viewer today: --cap 200000 --n0 5000 --N 64). Note N=64 has only 24,576 squares:
     450k there = ~18 per square, so the cap goes with the bigger world (N=418) -- ask the Owner which world size.
  3. P5d BENCH (from the spec): zoom x8/x16 with shapes, N=64 + N=418, target <= 30 ms/picture; Qwen4 UNLOADED for
     N=418.
- GPU: Qwen4 still LOADED (UD-IQ2_XXS recipe). Booking KINMERE until ~10:45 PM in Claude-Handoffs/GPU-BOOKING.md
  (bot queued after): extend it if P5e starts, else release it (after-run.ps1 -ReleaseBooking KINMERE).
- Last slips 12/9 (owned): P5c brief used a guessed 2% limit -> worker tied dots to the symbol toggle to pass
  (lesson: measure a pass/fail bar before writing it); stamp.py --fill also replaced a literal placeholder inside
  the rule text (fixed; reworded). The Fine-tune window's handoff finetune-handoff-2026-12-08-0615.md also holds a
  literal placeholder -- tell the Owner, do not edit it (not ours).
- RULES ON TRIAL (report used/helped/confused at the next memory audit): stamp.py (helped; one --fill slip),
  Qwen3.8 proof writer (not used yet), co-author line (used on 2099f4f), junk delete (not needed today).
- NEW 12/9 decisions (all in section 2 / files): Team Sylas credit + co-author line; Qwen3.8 = proof writer from the
  next sizeable proof; stamp.py for ALL timestamps; memory first; no Projects feature; junk delete OK; rules on trial;
  Owner is he/him (Kinmere memory slot owner-profile.md); RELEASE-IDEAS.md (exe: PyInstaller one-folder + Inno Setup
  installer, Owner likes Inno; team GitHub Organization at public release). Bash heredocs swallow backslashes: use
  forward slashes in Python-in-heredoc strings.
- Qwen4 LOADED (recipe). GPU booking KINMERE to ~10:45 PM (bot queued after); release it when P5 work stops.
- Science (docket 7): clusters = WAVE; baseline before brains.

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
- PROOF WRITER (Owner 12/9 9:27 PM): from the NEXT sizeable proof on, Qwen3.8 (local test writer, a different model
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
