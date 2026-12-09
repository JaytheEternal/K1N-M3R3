# Kinmere - compaction handoff (was "Neural Kimchi"; started 2026-12-04)

## >>> CURRENT STATE - READ FIRST (rewritten 12/8 8:50 PM EST; keep this block current at every checkpoint) <<<
DOCKET: all Kinmere ideas/plans/status live in KINMERE-DOCKET.md (Kinmere root). Read it when planning; update it
  when the Owner adds/decides ideas. Handoffs keep ONLY this pointer (Owner 12/9), never the docket's contents.
### NOW (12/9 03:46 PM EST) - G5b NATURE MAP DONE + SENT (globe_colors.py + snap_globe edits; logged, scorecard).
  Findings for the Owner: all creatures one hue (same starting diet genes; mutation too slow in 600 steps); day side
  covered by creatures (200k on ~12k lit squares); pop pinned at cap (food-rich defaults). Offered tweaks: relative
  hue (stretch genetic differences), smaller/sparser dots or crowding shading, world tuning. Commit pending (G6 +
  docket + G5b). ### (prev) KINMERE-DOCKET.md WRITTEN (done). Nature-map job G5b-NAT RUNNING (bg; brief
  briefs/brief-G5b-NAT.txt: new gpu/globe_colors.py (pure numpy, reusable by the v0.3 live viewer) + snap_globe.py
  edits, --px 4, --cap 200000). AFTER: run N=64 600 steps, LOOK, check colours make sense, send sheets, log + scorecard,
  Owner commit (G6 files + docket + G5b). Owner 12/9: memory may be restructured when needed for compactions.
### (earlier) NOW (12/9 ~03:40 PM EST) - CLAUDE SLIP CORRECTED: bonding IS planned (Owner 12/9: B1-B9 in specs/IDEA-bonds-
  eating.md LIKED = direction, built AFTER brains; original HANDOFF goal 3 = true multicellularity). OWNER ASKS:
  (1) write KINMERE-DOCKET.md (new, Kinmere root) collecting ALL ideas/plans: sources = COMPACT-SUMMARY (owner
  decisions ~line 132, version order ~164-177 + ~239-242: globe -> v0.3 LIVE VIEWER + pause/speed, design ideas
  ~332), HANDOFF-2026-12-06 goals, PLAN-PROPOSAL-2026-12-07, specs/IDEA-*.md; mark done/next/later + Owner-decided.
  (2) START nature-map job: colours as a REUSABLE module gpu/globe_colors.py (pure numpy: field+parts+geom+sun ->
  RGB) used by snap_globe AND later by the v0.3 live viewer; colour by group id when bonds exist (reserved).
### (earlier) NOW (12/9 ~03:37 PM EST) - OWNER CHOSE COLOUR OPTION A (nature map). Owner also asked: 'multicellular
  structures share the same color when they bond?' -> ANSWER GIVEN: the sim has NO bonding/multicellularity yet
  (creatures are independent cells); kin already share hue because diet genes are inherited; a real 'colony colour'
  needs a bond mechanic first (future roadmap idea, Owner decides) -> picture would colour each bonded group by group id.
  NEXT JOB 'G5b nature map' (local team edits gpu/snap_globe.py; brief = self-contained): 4 px per square; background
  = night navy blended to day by max(0, nq . sun) (gc.sun_vector(p, world.t)); food ch0 = green, detritus ch1 =
  brown/orange, chemicals ch2..3 = blue tint (per area, percentile stretch); creatures = 2x2 px dots placed inside
  the square by the low 16 bits of pu/pv; hue from the creature's affinity rows (inherited -> kin match), brightness
  from energy (log); legend strip on sheets; default --cap high enough (pop pinned at 20000). Check: run + LOOK +
  send sheet; spec 9 update (Claude) first.
### (earlier) NOW (12/9 03:36 PM EST) - G6 DONE: ~225k creatures at 91-93 steps/s, err 0 (reviews/G6-budget.txt). Qwen4 RELOADED.
  Owner commit pending: gpu/budget_globe.py, briefs/brief-G6-BUD.txt, reviews/G6-budget.txt, notes. Colour choice pending.
### (earlier) NOW (12/9 03:35 PM EST) - G5 committed 9a8b7fa + PUSHED (anon 404). G6: gpu/budget_globe.py by Qwen4 (smoke OK);
  Qwen4 UNLOADED (only model loaded); full run RUNNING bg -> reviews/G6-budget.txt (N=418, n0 300k, cap 1M, 4000
  steps). Compare with flat 12/8: ~255k creatures at 94-183 steps/s. AFTER: reload Qwen4 via MCP recipe; NK-NOTES +
  PROGRESS row. OWNER ASKED: bolder picture colours; Claude offered A nature map (night/day shading, green food,
  brown detritus, creatures = small dots hue = diet genes (affinity), brightness = energy, legend; recommended),
  B science panels (food | crowding heat-map | chemicals), C minimal (creatures by energy). WAITING for choice.
  Then: snap_globe colour job (local team) + raise --cap (pop pinned at 20000).
### (earlier) NOW (12/9 03:22 PM EST) - G5 DONE: first globe pictures SENT (gpu/snaps/globe-gpu-N64/sheet*.png); map fixed
  (G5-SNAP2) and proven vs cos law 0.9999. Population pinned at cap 20000 from step 100 (raise --cap). Owner commit
  pending: gpu/snap_globe.py, briefs/brief-G5-*, notes (snaps/ = check .gitignore before adding pictures).
  NEXT: G6 budget run on the globe (needs all LLMs unloaded = release GPU booking; Owner OK).
### (earlier) NOW (12/9 ~03:15 PM EST) - J3+J4 committed 955b337 + PUSHED (anon 404). G5 RUNNING (bg, label kinmere-G5-SNAP,
  brief briefs/brief-G5-SNAP.txt): Qwen4 writes gpu/snap_globe.py (net 4Nx3N + map 4Nx2N, amount/area colours,
  creatures white; sheet.png + sheet_map.png). AFTER: check net faces line up (sun band continuous across edges),
  then run N=64 600 steps --world gpu, LOOK at sheet.png/sheet_map.png, send to Owner (SendUserFile), snapshot +
  PROGRESS row, after-run + scorecard, Owner commit. Then G6 budget run (all LLMs unloaded, Owner OK).
### (earlier) NOW (12/9 03:13 PM EST) - J4 DONE: globe_gpu.py GpuGlobe ALL TESTS PASSED (GPU == CPU bit for bit); ASM copy
  deleted; logged + scorecard. Owner commit J3+J4 pending -> push + anon 404. NEXT: G5 snap_globe.py (spec section 9)
  = first globe picture (snapshot + PROGRESS row + send sheet.png); G6 budget run on the globe.
### (earlier) NOW (12/9 ~03:10 PM EST) - J4-CC RUNNING (bg, label kinmere-J4-CC, brief briefs/brief-J4-CC.txt E1-E10).
  NO J4a needed: Claude ASSEMBLED gpu/globe_gpu.py (454 lines) = FieldRig (test_field_globe 39-240, verbatim) +
  GpuWorld (world_gpu 16-end, verbatim); copy kept as gpu/globe_gpu.ASM.py (delete after review). Qwen4 edits
  GpuWorld -> GpuGlobe. AFTER: cmp test_globe.py TW (sha 34e3b686); git status = only globe_gpu.py; diff ASM vs
  new = only E1-E10; grep 'CpuGlobe' in globe_gpu.py must be 0; T10a-T12 PASS -> after-run, scorecard, panel?,
  Owner commit J3+J4, push, then G5 pictures (snap_globe.py) = FIRST GLOBE PICTURE for the Owner.
### (earlier) NOW (12/9 ~03:10 PM EST) - Owner said START J4. PLAN (Claude, mapping done): template gpu/world_gpu.py (248 lines,
  class GpuWorld; field via field_gpu.GpuField(p.field_params()) = FLAT field; n_cells = F*G*G line 34; particles.wgsl
  path line 74; bind group lines 81-99; _write_pparams 113-116; step 167-232 (pg(name) helper); math_check 233-248).
  The globe has NO field class (only J1's test rig FieldRig in test_field_globe.py drives field_globe.wgsl).
  => SPLIT: J4a = class GlobeField in NEW gpu/globe_field_gpu.py modeled on FieldRig (+ field_gpu.GpuField interface
  as world_gpu uses it: fields[c] buffers, step); J4b = Claude copies world_gpu.py -> globe_gpu.py, Qwen4 makes
  targeted edits (GpuGlobe(p, geom=None), gg.build_geom like CpuGlobe, GlobeField, particles_globe.wgsl, bindings
  9 nbr + 10 em, n_cells = F*S, PParams g=N gg=S l=L, gc.make_initial_parts, sun_K/sun_vector into GStep, 14-key
  ledger = CpuGlobe's; ASSERT vmax16 <= 65536 and (227077*so16 >> 16) < L). Tests: python -B test_globe.py
  (T10a-T12). Review: not a CpuGlobe wrapper. Read field_gpu.GpuField + world_gpu.step 167-232 before briefing.
  MAPPED 3:12 PM: GpuWorld uses fld.device/.queue/.device_name (ONE device), fld.fields[c] (2 ping-pong buffers,
  4*n_cells bytes), fld.cur (current after fld.step()), fld.step() -> dict t, sun_in, decay_out, overflow; bind groups
  self.bg[c] per field buffer; step = fld.step() then ONE pass p_demand..s_birth, sum_parts, sum_field (cgx x cgy),
  ledger from ptot_buf (12 u64). FieldRig (test_field_globe.py lines 39-240): __init__(p, geom) own device;
  set_field/get_field; _step_bytes(sx,sy,sz,key,K); step(t, K) -> total/decay/sunin/overflow; hash. CPU sun:
  sv = gc.sun_vector(p, t), K = self.K (CpuGlobe attr), key = fc.step_key(p.seed, t). J4a = Claude copies FieldRig
  lines 39-240 (+ its imports/e() helper) into gpu/globe_field_gpu.py; Qwen4 edits it into class GlobeField(p, geom,
  K) with GpuField's attributes + step() (no args) -> {t, sun_in, decay_out, overflow, total}; test = new small
  test? (or go straight to J4b and use T10a). J4b as above.
### (earlier) NOW (12/9 03:05 PM EST) - J3 DONE + reviewed + refrozen (test_globe.TW.py sha 34e3b686), scorecard + after-run
  logged, .bak deleted. NEXT = J4 globe_gpu.py driver: self-contained brief (M4 driver template + 7a contract +
  asserts vmax16 <= 65536, (227077*so16 >> 16) < L); review must confirm it is NOT a CpuGlobe wrapper.
### (earlier) NOW (12/9 ~03:10 PM EST) - J3 RUNNING (bg, label kinmere-J3-TW, brief briefs/brief-J3-TW.txt): Qwen4 appends
  T10a/T10/T11/T12 to gpu/test_globe.py (import globe_gpu INSIDE parts). EXPECTED: T7-T9 PASS + FAILS: 4
  (No module named 'globe_gpu'). Backup gpu/test_globe.pre-J3.bak (= old TW.py sha 454235c2). THEN: check only
  test_globe.py changed (git status), read the 4 parts vs spec 8c, refreeze test_globe.TW.py, after-run + scorecard,
  delete the .bak (own file). Then J4 = globe_gpu.py driver brief (asserts vmax16 <= 65536, birth offset < L).
### (earlier) NOW (12/9 03:01 PM EST) - J2 COMMITTED 2aedf2e + PUSHED (anon 404); globe_geom.py reverted (Owner OK).
  The J2 commit-pending line below is DONE. Next = J3.
### (earlier) NOW (12/9 02:53 PM EST) - J2 COMPLETE (code, tests, panel, labels, logs). Qwen4 loaded (recipe). Owner commit
  pending (J2 files: gpu/particles_globe.wgsl, gpu/test_cross_globe(.TW).py, briefs/brief-J2-*, reviews/J2/*,
  specs+gpu SPEC v0.2.4, notes). Then push + anon 404. SPEC TODO (for J4): driver asserts vmax16 <= 65536 and
  (227077*so16 >> 16) < L (cross() has 2 rounds). NEXT JOB: J3 = test writer appends T10a-T12 to test_globe.py
  (spec 8c; self-contained brief; paste wgpu snippets), review + refreeze; then J4 driver (globe_gpu.py), G5 pictures.
### (earlier) NOW (12/9 02:34 PM EST) - Unsloth MCP reconnected after an app restart (RULE for the Owner: start Unsloth BEFORE
  Claude). Qwen4 loaded via MCP recipe. GPU booked 2:25-~5 PM (BOM restored: after-run's release had dropped it).
  J2-TW5 corner fix DONE: all 4 corner types forced, ALL PASS, refrozen TW.py sha 6f12a0b1. J2 PANEL RUNNING (bg):
  reviews/J2/run-panel.ps1 (build_prompts.py = changed shader parts + globe_geom 82-122 + globe_cpu 280-400; Q1 cross
  math, Q2 ranges, Q3 CPU parity, Q4 untested code). NEXT: read review-*.txt, label claims by GPU/numpy test,
  REVIEWER-FINDINGS.csv rows + REVIEWER-PERFORMANCE section, Claude review, RELOAD Qwen4 via MCP, scorecard J2-TW5,
  commit command for Owner (J2), then J3 (tests T10a-T12, spec 8c).
### (earlier) NOW (12/9 02:23 PM EST) - J2 steps (1)-(4) DONE: diff = E1-E10 exactly; harness refrozen (TW.py sha c8cf510d);
  scorecard + after-run logged; booking RELEASED. LEFT: Owner starts Unsloth Studio -> re-book GPU line -> load Qwen4
  via MCP recipe -> (a) tiny TW fix: forced corners in points() cover only (low,low)/(high,high) -> make c pick
  a-side and b-side separately, refreeze; (b) J2 review panel (reviews/J2); (c) reload Qwen4; (d) Owner commit J2;
  (e) J3 tests T10a-T12, J4 driver, G5 pictures.
### NOW (12/9 02:21 PM EST) - Owner BACK; PC was shut down after the 5-hour limit and restarted. Unsloth Studio
  NOT running (MCP ECONNREFUSED) -> local team offline until the Owner starts it; then load Qwen4 via MCP recipe.
  GPU booking line (ours) is stale (said ~9:30 AM): re-book or release. 5-hour reset (<n>%), weekly <n>%.
  The J2 steps below are still the plan; do (1)-(4) (reviews/logs) without the GPU first.
### (earlier) NOW (12/9 06:35 AM EST) - OWNER AFK/SLEEPING since 6:19 AM: AFK protocols, brief messages, AVOID the 5-hour limit
(93% at 6:18, resets 8:00 AM), pictures when applicable, handoff updated often. J1 committed+pushed 984357d.
J2 STATE: gpu\particles_globe.wgsl = Claude's file copy of particles.wgsl + Qwen4's 10 edits (brief-J2-CC.txt, run
  kinmere-J2-CC). gpu\test_cross_globe.py (Qwen4: J2-TW3 wrote it; J2-TW4 fixed invented wgpu calls + gg.ROW_* rows)
  -> ALL TESTS PASSED 6:35 AM (J2a compile 13 entry points, J2b/J2c cross N=16/N=7, J2d 2-D dispatch, J2e range).
  test_cross_globe.TW.py is STALE (copy from before TW4): re-freeze only AFTER the review.
  AFTER 8 AM, in order: (1) read ALL of test_cross_globe.py (could it pass trivially? compares GPU vs gg.cross?);
  (2) diff particles.wgsl particles_globe.wgsl = only E1-E10 of brief-J2-CC?; (3) re-freeze; (4) after-run.ps1 for
  J2-TW3, J2-CC, J2-TW4 (+ scorecard rows: J2-TW try1/try2 = context failures, see NK-NOTES); (5) J2 panel
  (reviews/J2, DeadLeagueBot method, Qwen4 --max-tokens 30000) then RELOAD Qwen4 via MCP recipe (UD-IQ2_XXS,
  max_seq_length 65536, kv q8_0, device gpu); (6) commit command for the Owner; (7) J3 tests T10a-T12, J4 driver.
  LESSONS 12/9: Qwen4 briefs self-contained (64K ctx); panel API auto-load broke the context (unproven: TW3 max 27K).
### (previous) NOW (12/9 05:43 AM EST) - this block SUPERSEDES older lines below where they differ
J1 DONE 5:08 AM (field_globe.wgsl bit-exact first try; panel + GPU labels logged; see NK-NOTES 05:43). Spec v0.2.4.
  NEXT: Owner commit + push -> J2: run brief-J2-TW (crossing harness, spec 8e) -> review + freeze -> J2 coder
  (particles_globe.wgsl from particles.wgsl + 7a + 8e; ONE TestCmd = python -B test_cross_globe.py) -> panel
  (reviews/J2, same method; Qwen4 --max-tokens 30000) -> J3 tests T10a-T12 -> J4 globe_gpu.py driver.
  Frozen: gpu\test_field_globe.TW.py (sha 6f8b5c38...). OWNER RULE 5:37 AM: proof is the only evidence.
### (previous) NOW (12/9 04:37 AM EST)
PHASE: building the GLOBE (spec specs\SPEC-G1-globe.md v0.2.2 APPROVED; copy gpu\SPEC-G1-globe.md must stay identical).
  Plan: G1 geometry DONE -> G2 globe_cpu.py DONE (4:36 AM, ALL 64 PASS) -> G3 WGSL BY THE LOCAL TEAM (Owner 12/9 4:01 AM
  "push the local team"): J1 field_globe.wgsl + check_globe_wgsl.py (NEXT) -> J2 particles_globe.wgsl -> J3 test
  writer appends T10a-T12 (spec 8c) -> J4 globe_gpu.py driver; contract = spec section 7a -> G5 snap_globe pictures
  -> G6 globe budget. Claude = spec, read EVERY line, fallback only after the retry ladder (1-2 whole, 3 split, Claude).
G2 RESULT: G2-CC 42 turns / 31 min; code right first time; the 4 T8 fails were MY spec bug ('brightest square' must
  be per area: light/aq) - the coder diagnosed it with numbers and stopped. Spec v0.2.2 fixed; G2-TW3 1-line test fix
  (30 s). Both logged (after-run.ps1) + scorecard row. Owner: "major win for Qwen4" (agreed, with caveats).
  NEXT: one-line commit command for the Owner -> PUSH (standing OK) -> anonymous 404 check -> J1 brief + run.
FROZEN TESTS: gpu\test_globe_geom.TW.py (sha 5738a0ad...), gpu\test_globe.TW.py (sha 454235c2... since 4:36 AM;
  J3 will append T10a-T12 -> review + refreeze). Cleanup candidates (ask first): gpu\globe_geom.CC1.py,
  gpu\world_cpu.CC1.py, gpu\snap_world.SNAP1.py.
GPU: BOOKED KINMERE since 3:00 AM, line now says ~7:30 AM (our own line only; Qwen4 UD-IQ2_XXS loaded, reused).
  GPU order (Owner 1:55 AM): Twitch bot first, KINMERE second, Finetune last. Release via after-run.ps1
  -ReleaseBooking KINMERE + unload OUR Qwen4 only when the GPU jobs are done. Small GPU tests run fine with Qwen4
  loaded (M4 proof); big perf/snapshot runs need ALL LLMs unloaded.
SHARED TOOLS (Owner 12/9): after-run.ps1 after every run (-DryRun first once; done). Runbook section 0 SHARED FILES:
  append own lines only; never touch runs.csv; never PS 5.1 Get-Content/Set-Content on shared files.
GIT/GITHUB: local repo branch main, upstream origin = PRIVATE github.com/JaytheEternal/K1N-M3R3 (MIT, 'Jay the Eternal').
  Commits: bd552e1 first, f2120ed licence, b78a557 merge (pushed 4:18 AM). Owner commits; Claude PUSHES after each
  Owner commit (standing OK 4:20 AM) and checks anonymous view = 404. gh CLI: "/c/Program Files/GitHub CLI/gh.exe"
  (Owner signed in 4:2x AM); About section set 4:27 AM. Ask before irreversible repo actions (delete / make public).
OWNER DECISIONS 12/9: brain format = i8 (whole numbers); globe spec section 0 A-J approved; bonding proposals B1-B9
  (specs\IDEA-bonds-eating.md) LIKED = direction, built after brains; public release later (clean history, README,
  credit line, safety note, CITATION.cff idea).
SCORECARD: Kinmere\LOCAL-TEAM-SCORECARD.md = one row per JOB (Owner wants the local team tracked + logged).
USAGE 4:35 AM: 5-hour <n>%, weekly <n>% (reset #1 used 12/8 10:08 PM; 2 left by 12/15). Context compacted on request.
MY SLIPS 12/9 (all fixed): stamps written before reading the clock (3x) -> ALWAYS read the clock in a SEPARATE step
  first; spec hand-values off by one (3) + T7 D=0 (caught before use); notes wrongly said 'no git repo'.

WHO/WHERE: KINMERE window. Work ONLY in <DEV-ROOT>\Documents\deepseek-harness\Kinmere (session cwd = bot folder
for technical reasons only). Also read NK-NOTES.md (Project/Environment/Three-window rules/Decisions + Log tail) and
Claude-Handoffs\THREE-WINDOW-PLAN.md. Kinmere memory = THIS file + NK-NOTES.md, NEVER the shared bot memory folder.
HARD RULES: Owner decides + commits (never commit). Kinmere git: see NOW block (branch main, private GitHub remote). Claude gives a paste-ready one-line
commit command at every passing job. GitHub: PRIVATE repo github.com/JaytheEternal/K1N-M3R3 (remote origin,
branch main, MIT 'Jay the Eternal'). STANDING (Owner 12/9 4:20 AM): Claude PUSHES after every Owner commit (then
check anonymous view = 404). GitHub CLI installed 12/9 (signed in as JaytheEternal): "/c/Program Files/GitHub CLI/gh.exe";
About section set 4:27 AM. Ask before irreversible repo actions (delete, make public). Local models write ALL Python (Claude = specs +
WGSL + briefs + review). Never read .env/keys/credentials; never print a key. No downloads/installs/GPU model loads
without OK -- EXCEPT MCP free-use tools studio_status, list_models, plan_load, load_model, unload_model, chat, cancel
(anything else = ask every time). Never touch ACLs/admin/blocked folders (<UNSLOTH-DIR>, "DONT LOOK HERE"); never edit
the bot repo or the fine-tune project. Stamp times from the clock (EST). Owner is not a coder: paste-ready commands /
numbered clicks. Every technical result = table technical | value | plain English. Report own slips openly.
Explanatory style (Insight blocks). Effort: xhigh for WGSL, high OK for worker phases (say when it should change).
GPU: one booking at a time in Claude-Handoffs\GPU-BOOKING.md (UTF-8 BOM; line format
"window | model | since (EST) | expected end | why"); studio_status + read the file before any load/worker/wgpu run;
delete our line when done; never unload another window's model; wgpu sim runs need ALL LLMs unloaded.
OWNER STANDING (12/8 ~6:05-6:13 AM): (1) AFK protocols (no commits, design decisions wait, usage numbers in
reports, quiet during runs, remind that the AFK go-ahead was used) -> ENDED 12/8 5:57 PM: Owner awake/present.
  USAGE RULE (Owner 12/8 5:57 PM): the WEEKLY limit is the one that matters; the 5-hour limit doesn't, as long as
  every window works within it (work up to it, don't stop early at 87-90%). 3 account resets exist for the weekly
  (use by 12/15); 12/7-12/8 was a trial of how costly 2-3 windows working at once are. (2) Keep TAKING + SENDING
  SCIENCE PARTNERSHIP (Owner 12/8 6:10 PM): Owner describes how they understand the real world; Claude translates
  it into the sim with ACCURATE physics/science (correct facts gently, explain in plain English). Owner welcomes this.
snapshots of the CA until the live viewer exists (very excited): every milestone -> snap_world.py ->
Kinmere\snapshots\NN_date_milestone\ + a row in snapshots\PROGRESS.md (look at the picture before describing it) +
SendUserFile the sheet.png (status proactive). (3) Update this handoff + NK-NOTES log frequently, detailed.
WORKER RECIPE (proven 12/8 6:02 AM): alias -Model qwen4-64k is BROKEN (model_not_found, "served <synthetic>").
Instead: MCP load_model model unsloth/Qwen4-35B-A3B-GGUF, variant UD-IQ2_XXS, max_seq_length 65536,
kv_cache_type q8_0, kind llm, device gpu; then run (Bash, run_in_background):
  cd gpu; powershell -NoProfile -ExecutionPolicy Bypass -File "<DEV-ROOT>\Documents\coder-bench\prompts\run-local-agent.ps1"
  -PromptFile <brief> -WorkDir "...\Kinmere\gpu" -Label kinmere-M4-XX -Role coder -TestCmd "<exact cmd>"
  -Model "unsloth/Qwen4-35B-A3B-GGUF" -MaxTurns N -StallMinutes N -MaxMinutes N
Workers have Read/Edit/Bash only: Claude creates the "# PLACEHOLDER" file first. Brief must say the ONLY command
allowed is the TestCmd (no python -c). Results: DSH Outputs\local-agent\<label>.json (BOM: utf-8-sig).
After each run: tracker row in coder-bench\prompts\LOCAL-AGENT-PROMPT-LOG.md + NK-NOTES log line.
MILESTONES: v0.1 CPU float sim DONE (12/7). M2 GPU probe DONE. M3 field kernel DONE 12/8 5:07 AM (bit-exact,
639.5 steps/s @1024x1024x32). M4 particles on GPU = IN PROGRESS (spec v1.0 APPROVED). Then v0.3 viewer +
pause/speed -> v0.4 snapshots/rewind -> layers.
M4 STATUS 7:11 AM (M4 DONE): particles.wgsl (Claude, 11 kernels + math_check) COMPILE OK first try (CHK2, checker
gpu\check_world_wgsl.py by Qwen4). GPU was booked 6:01-7:10 AM; Qwen4 loaded 6:02-7:08 AM (both released).
DONE 6:20 AM: TW + TW2 -> test_world.py (578 lines, Claude read all, 3 fixes) FROZEN as gpu\test_world.TW.py
  (before trusting any later result: cmp test_world.py test_world.TW.py must say identical).
DONE 6:50 AM: CC1 = world_cpu.py OVERTIME (30 min); Claude read all 397 lines = logic matches spec. Causes: MY
  SPEC SLIP (small() double-passed n0/capacity -> TypeError; spec line 179 fixed 6:5x, both copies identical; REPORT
  TO OWNER) + coder's undefined ROW_W/ROW_GR. TW3 (6:53, 60 s) fixed small() only; REFROZEN test_world.TW.py 6:54.
  Baseline before CC1b: gpu\world_cpu.CC1.py.
DONE ~6:55 AM: CC1b PASS -> world_cpu.py ALL TESTS PASSED (--cpu, 79 checks). CPU reference DONE.
DONE ~6:56 AM: SNAP PASS (snap_world.py, 91 lines, read) + CPU snapshot -> snapshots\02_2026-12-08_M4-cpu-integer (PROGRESS row 02, sheet SENT). Steps 2-3 below DONE.
DONE 7:07 AM: CC2 PASS FIRST TRY -> world_gpu.py (248 lines, Claude read all, real GPU path). python -B
  test_world.py = ALL 24 PARTS PASS (118 checks), GPU == CPU bit for bit. Qwen4 UNLOADED by us ~7:08 AM.
DONE 7:08 AM: --perf = 69.6 steps/s at 1024x1024x32 + particles, ledger 0 (M3 field-only was 639.5 -> profile later).
DONE 7:09 AM: GPU snapshot -> snapshots\03_2026-12-08_M4-gpu-1024 (PROGRESS row 03, frame 450 + sheet SENT).
  err 0; die-off 262k -> 7.5k -> steady ~12k (sun fixed size in cells). Picture WASHED OUT (tool flaw).
*** M4 DONE 7:10 AM. GPU FREE: Qwen4 unloaded 7:08, our booking line removed 7:10. NOTHING COMMITTED (Owner commits;
  Kinmere has no git repo yet). STOPPED at 5-hour <n>%. ***
NEXT (Owner present since 12/8 5:57 PM; act on the Owner's go):
  A. SNAP2 = briefs\brief-M4-SNAP2.txt (contrast stretch 1st..99.9th pct, --pct). Needs GPU booking + Qwen4 load
     (recipe above). Claude reads the diff, deletes gpu\snaps\test2, re-renders snapshot 03 (or 03b) and resends.
  B. OWNER DECIDED 12/8 5:57 PM: ONE BIG SUN THAT GROWS WITH THE WORLD (not several suns). Owner's long-term interest:
     simulate EARTH'S NATURAL ENVIRONMENTAL CONDITIONS (fits the planned "sun flavours / seasons / tides" layers).
     FACT: each sun stamp sums to S_q = sun_S*Q = TOTAL light per step, fixed; so a bigger sigma alone only spreads
     the same light. Big Sun = scale sigma + radius by G/128 AND sun_S by (G/128)^2 (same brightness per cell, 64x
     the light at G=1024 -> ~800k particles fed -> capacity must rise to 1,048,576: 102 rows x 4 B = 428 MB, fine).
     Sun is a CPU-built integer stamp table (field_cpu.py sun_stamps) -> NO WGSL change; at G=1024 R=240, W=481,
     64 stamps = 59 MB. vmax = 1 cell/step: orbit pace question asked (same pace = omega*128/G, or same angle).
     Still open: perf profiling (69.6 steps/s measured with only ~8k alive; real speed at ~800k unknown).
     6:10 PM OWNER: wants EARTH-LIKE ROTATION interacting with the sun. Claude proposed: sun_mode = spot (today's
     sun, scaled; proven) | planet (day side sweeps east-west, light = cos of sun height, latitude = north-south,
     equator brightest; seasons = tilt 23.4 deg later; Coriolis only with a future winds/currents layer). Ledger
     stays exact (one lit half = fixed total light/step; light precomputed as integers on CPU like today's stamps).
     OPEN for the spec: doughnut map vs poles (mirror latitudes, no core change | real pole edges, core change).
     6:17 PM OWNER leans REAL POLES NOW. Claude recommends WORLD MAP (cylinder, poles = edges, equal-area rows,
     ~pi:1 wide) over TRUE GLOBE (cube-sphere, 3-5x work). Spot-sun scaling step dropped. Next = spec on go.
     (Lesson: sed 'a' with backslash-newlines joins lines in Git Bash; use Edit for multi-line inserts.)
     6:28 PM Claude's honest double-check answer (Owner asked "are you certain?"): NOT certain. Map flaws = no pole
     crossing; distances distort with latitude (60 deg: E-W step half as long; >60 deg = 13.4% of surface, >70 deg =
     6%); full correction near the poles is unstable = the "POLE PROBLEM" (why NOAA moved to the FV3 cubed sphere,
     2019). Globe wins for future winds/ocean currents + polar ecosystems. Cost map ~8-<n>% weekly vs globe ~25-<n>%.
  >>> 8:48 PM OWNER LEANS TRUE GLOBE ("better template to build on for the future"; wants polar ecosystems to be
     able to DEVELOP ON THEIR OWN; "we have the resets for a reason"). Owner's worry: is the population big enough to
     fill a globe, and do size/shape limit how many creatures we can have? CLAUDE'S ANSWER (given 8:5x PM):
     - TERMS: the Owner says "cells" for the living things (= our particles/creatures); Claude says "squares" for
       grid cells. Use "creatures" vs "squares" with the Owner from now on.
     - SHAPE does NOT limit population: a globe and a map with the same number of squares hold the same number of
       creatures. Population is set by (1) total sunlight per step (a setting), (2) creature slots (GPU memory:
       ~408 B per creature at F=32 -> 1M = 428 MB), (3) SPEED (steps/s; squares and creatures both cost time).
     - Design target (NK-NOTES 12/7): 250-400k creatures. At ~300k, the regions beyond 60 deg (13.4% of the surface,
       ~40% of equator light on average) would hold roughly ~15k creatures = about TODAY'S WHOLE WORLD -> polar life
       is a real population, enough to evolve -> the globe's fair poles matter.
     - Smaller world != more creatures by itself; it frees speed. Real budget is unknown: perf 69.6 steps/s was
       measured with only ~8k alive.
     - PROPOSED NEXT (cheap pilot first, per experiment-cost rule): BUDGET TEST on today's flat world = raise sunlight
       so ~300k creatures live (capacity 1,048,576), measure steps/s at full population, try 2-3 world sizes. ~<n>%
       weekly, a small worker job (snap/perf options for sun_S, sun_sigma, capacity). Result picks the globe's size
       (e.g. 6 faces x 384^2 or 512^2 squares). THEN the "World shape (cube-sphere globe) + Planet sun" spec.
     - Cube-sphere facts for the spec: 6 square faces, equiangular -> squares nearly equal everywhere (within ~30%;
       per-square area table corrects it); seams + 8 corners need neighbour/rotation tables; halo-exchange diffusion
       (symmetric integer flux keeps the ledger exact); particles crossing a seam rotate position+velocity frames;
       sun = per-square integer light table from 3D position (exact, like today's stamps); viewer = unfold cube or
       reproject to a world map. Globe needs xhigh effort for WGSL; seam logic is hard for local workers.
     Owner has NOT yet given the final go on globe vs map or on the budget test. Ask first after compaction.
  C. Then v0.3 = live viewer + pause/speed (Owner's version order). World shape comes BEFORE the viewer.
  Cleanup candidates (ask first): gpu\world_cpu.CC1.py baseline copy.
KEY M4 FACTS: fixed-point pos/vel (1/65536 cell); integer gauss (4 x 16-bit sum); fair-share absorb req*fv//D;
births = k-th splitter -> k-th lowest free slot via prefix sum (s_local/s_blocks/s_scatter/s_birth); death below
death_q -> detritus channel 1; a/w sum to 65536; move cost uses FINAL velocity (spec wording fixed at v1.0);
explicit 9-binding layout shared by all particle kernels; GpuWorld reuses GpuField's device; use only Lf t/sun_in/
decay_out/overflow from the field step.
*** 12/8 8:55 PM: OWNER GO = BUDGET TEST + SNAP2 (see NK-NOTES 8:55 PM entry for the exact plan). NEW USAGE RULE:
  the weekly <n>% stop does NOT apply while resets exist: work to <n>% weekly, THEN the Owner uses a reset; don't burn
  all resets in 1-2 days; current pacing OK. Briefs ready: briefs\brief-BUDGET.txt + brief-M4-SNAP2.txt (extended).
  Waiting for the bot window's GPU booking (8:14 -> ~9:30 PM) to clear. ***
*** 12/8 9:07 PM: BUDGET TEST DONE + SNAP2 DONE (details: NK-NOTES 8:59-9:07 PM entry). ~255k creatures at
  sun_S 4000/sigma 45: 1024^2 ~94 steps/s, 768^2 ~183, 512^2 ~158 (slower than 768, repeated = real); base 12k at
  1024^2 = 384 steps/s. err 0 everywhere. LIGHT CEILING: S_q < 2^32 -> sun_S <= ~4095 -> ~262k creatures max today
  (globe spec must widen it). Snapshot 04 sent (PROGRESS row 04). GPU released 9:06, bot window told. Qwen4 unloaded.
  9:16 PM OWNER CHOSE GLOBE SIZE 6 x 320^2 (sizes stay settings for bigger GPUs). Owner wants REAL brain-cost data
  early -> Claude proposed a BRAIN COST PROBE before the globe spec (see NK-NOTES 9:1x PM); waiting for the go.
  OLD NEXT: Owner picks globe size (candidate 6 x 320^2 = 614,400 squares ~= 768^2) + final go -> write the globe spec
  ("World shape (cube-sphere) + Planet sun"), xhigh effort. Cleanup candidates (ask): world_cpu.CC1.py, snap_world.SNAP1.py. ***
*** 12/8 10:11 PM: BRAIN COST PROBE DONE (Owner go 9:2x PM; details + full table: NK-NOTES 10:04-10:11 PM entry).
  gpu\brain_probe.wgsl (Claude) + gpu\brain_probe.py (worker, PASS 1st try). 9/9 checks PASS (i8 exact). At 255k
  creatures, ~10k-number brain alone: f32 19.5 ms (51 steps/s), f16 9.9 ms (101), i8 5.3 ms (189) = memory-bandwidth
  bound (~520 GB/s). With the world (~5.5 ms): ~40 / ~65 / ~93 steps/s. Claude recommends i8 10k brains (fast +
  bit-exact); memory scales with SLOTS -> capacity ~1.5x population. GPU released 10:11 (bot window told).
  NEXT: Owner picks the brain number format (asked), then the GLOBE SPEC (6 x 320^2, Planet sun, wider light
  total), xhigh effort; real brains come after the globe (senses depend on the world's geometry). ***
*** 12/8 11:05 PM OWNER AFK (relayed by bot window): AFK protocol (no commits, design waits as proposals, quiet
  during runs, usage in reports; GPU only via GPU-BOOKING.md). 11:12 PM: GLOBE SPEC DRAFT v0.1 DONE =
  specs\SPEC-G1-globe.md (+ gpu\ copy, identical). Section 0 A-J waits for the Owner (incl. MY CORRECTION: squares
  differ up to ~1.41x in area, not ~30%). Phone push sent 11:1x PM (brain format + spec OK). NOTHING BUILT.
  ON THE OWNER'S OK: G1 = globe_geom.py (test-writer brief for T1-T6, then coder brief), GPU booking + Qwen4 recipe.
  Effort: xhigh for G3 WGSL; high OK for G1/G2 worker phases. ***
*** 12/9 12:3x AM EST: OWNER BACK. APPROVED: brain format = i8 whole numbers; GLOBE SPEC section 0 A-J as
  written (spec now v0.2 APPROVED, both copies identical). Owner asked (via Claude Sonnet): are parent-child bonds
  enough for real multicellular bodies? + sharing/messages, parasite children/parents, trait gain from eating (also
  body eats body). Answer + proposals B1-B9 = specs\IDEA-bonds-eating.md (waits for the Owner). Next: G1 on go. ***
*** 12/9 01:34 AM: Owner GO for G1 + likes B1-B9. Spec v0.2.1 (3a interface, 8a G1 tests). Briefs G1-TW/CC ready,
  placeholders made. WAITING for GPU. ORDER (Owner 1:55 AM): bot (Batch L) first, KINMERE second, Finetune last ->
  G1 starts only after the bot's booking line appeared AND is gone. Then: book, Qwen4 recipe, TW -> read+freeze -> CC. ***
*** 12/9 03:58 AM: G1 DONE (globe_geom.py ALL PASS; frozen tests test_globe_geom.TW.py sha 5738a0ad...). Spec v0.2.1
  has 3b (globe_cpu interface) + 8b (G2 tests). Briefs G2-TW/CC ready. G2-TW RUNNING 03:58 AM (GPU booked KINMERE
  since 3:00). Post-run: after-run.ps1 (-DryRun first; -ReleaseBooking KINMERE at the end). ***
*** 12/9 04:03 AM: OWNER: PUSH THE LOCAL TEAM on hard parts + track/log it. -> G3 WGSL now = LOCAL TEAM (J1 field_globe,
  J2 particles_globe, J3 tests T10-T12, J4 globe_gpu.py); contract = spec section 7a, tests = 8c. Claude = spec, review,
  takeover only after the retry ladder. SCORECARD = Kinmere\LOCAL-TEAM-SCORECARD.md: ADD A ROW AFTER EVERY JOB.
  G2 tests frozen (test_globe.TW.py sha 558a0721...). G2-CC (globe_cpu.py) RUNNING since 4:02 AM. ***
USAGE 12/8 10:08 PM: OWNER USED RESET #1 -> 5-hour <n>%, WEEKLY <n>% (resets Sun 11 PM). 2 resets left (use by 12/15). Rule: work to <n>% weekly, then a reset. Was 5:57 PM weekly <n>% (Tuesday! resets Sun ~11 PM EST). Pro, one shared pool.
  WEEKLY is what matters (see USAGE RULE above). Worker runs cost little; my reading costs.

## (older header lines below = history)

## UPDATE 12/8 12:00 AM EST: PROJECT IS NOW "KINMERE" (said/styled "KIN-meer"); folder renamed to
## <DEV-ROOT>\Documents\deepseek-harness\Kinmere. "Neural Kimchi" = Fraser's project (inspiration, credit line only).
## Version order, toggleable layers, biome rule, rewind: see NK-NOTES.md log (12/7 11:38 PM onward).
## 12/8 1:04 AM: M2 DONE (wgpu 0.33.0; 7800 XT/Vulkan; 2 GiB buffers; 502 GB/s; int64 atomics). GPU unbooked.
## Next = M3 first WGSL kernel (diffuse+decay vs CPU answer key), effort xhigh suggested. Nothing committed; no git repo.
## 12/8 2:08 AM: M3 IN PROGRESS (Owner said go; effort xhigh). GPU BOOKED (our line), Qwen4 loaded. Done: field.wgsl
## (Claude) compiles; test_field.py (frozen, copy test_field.TW.py); field_cpu.py 21/21 PASS. Running: CC2 field_gpu.py.
## Exact next steps: NK-NOTES.md log entry "1:51-2:08 AM". Owner wants technical + plain-English tables in every report.
## 12/8 2:13 AM: *** PAUSED (Owner order via bot window: live beta ARAM stream, bot first). *** GPU FREE: our Qwen4
## unloaded, booking removed. field_gpu.py fix applied (CC3, stopped) but GPU tests NOT rerun. Resume only on the
## Owner's go in this chat: steps in NK-NOTES.md log entry "2:13 AM ... PAUSED".
## 12/8 5:07 AM: *** M3 DONE *** (Owner's go 4:5x AM + AFK go-ahead). ALL 15 test parts PASS: GPU == CPU bit for bit,
## energy error 0, deterministic; 639.5 steps/s at 1024x1024x32. GPU unbooked. Next = M4 particles (Owner decides).
## 12/8 7:10 AM: *** M4 DONE *** (see CURRENT STATE block). 6:11 AM: M4 RUNNING (AFK protocols; Owner wants snapshots sent each milestone). particles.wgsl COMPILE OK;
## GPU BOOKED + Qwen4 loaded (repo id + variant UD-IQ2_XXS; alias qwen4-64k is broken). See NK-NOTES log 5:53-6:11 AM.
## 12/8 5:38 AM: M4 SPEC DRAFT written (specs\SPEC-M4-particles-gpu.md, copy in gpu\); waits for Owner OK on its
## section 0 (fixed-point positions etc.). Then: Claude particles.wgsl -> workers. See NK-NOTES log 5:2x AM.

## UPDATE 12/7 (read this first; older sections below are history)
- Window now runs ON THE HOST (GPU here). VM no longer used. Paths: <DEV-ROOT>\Documents\...
- Notes/memory for this project = NK-NOTES.md (this folder). Runbook = Claude-Handoffs\ENVIRONMENT-RUNBOOK-V2.md.
- Local agents = Unsloth workers (run-local-agent.ps1); DSH overlays + fix-host-ip + switcher below are OBSOLETE.
- Python 3.13.17 on host; numpy + wgpu not installed. GPU shared with local LLMs (Qwen4 ~15 GB loaded at 6:38 PM).
- Proposal waiting for the Owner: PLAN-PROPOSAL-2026-12-07.md (M0 install, M1 CPU sim + energy test, M2 GPU probe, M3 first WGSL kernel).
- 11:10 PM: Owner OK'd M0 + M1. M0 = global `python -m pip install numpy pillow` (Owner runs it). M1 spec done:
  specs\SPEC-v0-cpu-sim.md. Next = GPU booking -> test-writer worker -> coder worker. See NK-NOTES.md log.
- 11:30 PM: M0 + M1 DONE (uncommitted): cpu-sim\ nk_cpu.py + run.py + 17-part tests ALL PASS; energy ledger exact
  (~2e-12 abs); 1000 steps = 8 s; frames in cpu-sim\frames. GPU freed. Next: M2 GPU probe (wgpu install) -> M3 WGSL.

## What this project is
Side project (Twitch bot stays priority). Goal: SEE a Fraser Price-style "Neural Kimchi" sim run on the Owner's own PC; may be released later for other non-coders. Owner is not a coder: paste-ready steps only.

Mechanics (from Fraser's X posts): particles at continuous positions over a GxG field, F channels per cell (his: 1k x 1k x 32). No direct particle contact: read/absorb/write the field. Energy per particle; everything costs energy; 0 = death. Sunlight = moving Gaussian sources injecting energy. Chemistry = mutated per-particle rule: what absorbing the field does (energy +/-, push/pull velocity), a tradeoff. NN per particle (1k-30k params, now RNN): inputs = field values/grads at evolved ranges; outputs = split gate + child energy, write gate + F-dim unit "aim" + write energy. Child gets mutated chemistry + NN arch/params. His scale: 400k x 10k = 4B; 2M = 40B; 3M = 60B at 16 steps/s (multi-GPU).

## Decisions so far
- Hardware: RX 7800 XT 16 GB, 7500X3D, 16 GB RAM. This VM has NO GPU. Target ~250-400k particles x <=10k params (~his 4B run fits).
- Stack: Python + wgpu-py (WGSL compute shaders, Vulkan/DX12). No CUDA/JAX/ROCm/WSL/GPU passthrough. Owner OK if not worse (it isn't; and portable for release).
- VM = workshop (code + small CPU tests); host = GPU runs via the host Claude-Project window. Ollama won't conflict (Owner's call).
- Code split: local agents do most Python (CPU reference sim, tests, tools); Haiku/Sonnet subagents for mechanical jobs; Opus = spec + WGSL core + review. CPU sim = answer key for GPU version.
- Design ideas noted (from 12/3 critiques): terrain = read-only field channels (walls/viscosity/minerals), sunlight "flavours" per region, day/night/seasons, optional parent-child bonds with energy sharing (real bodies), gene transfer on absorb (later).
- Key design rules: strict energy accounting (conservation check first), unit-norm chemistry, energy cost per NN param, weights laid out k*N+i for coalesced reads.
- Budget: undecided share; bot first. Weekly was <n>% on 12/4 (90% = no new Claude-heavy work).

## Research setup (done 12/4)
- NEW overlay `DSH Outputs\headless-overlays\team-small-web-research.yml`: qwen3.5:9b lead + up to 4 children on SMALL, our #19 webtool MCP only, built-in tool-web + shell OFF, one model (no co-load OK needed). Verified with --dump-config. Runbook TODO line updated (backup .bak-2026-12-04).
- Cross-family check = separate gemma4 notools run on the summary afterwards.
- Webtool sources: wikipedia, stackexchange, github, marginalia, pypi, npm only (no arXiv/blogs).
- First prompt ready (solo-sized, 3 questions: wgpu-py version/Python/AMD; compute+>1GB buffers+shader-f16; Flow-Lenia mass conservation): `research\nk-research-1-prompt.txt`. Could be widened into a team prompt (one question group per child).
- Run recipe: fix-host-ip.ps1 first -> switcher to SMALL -> prompt_lint -> run-dsh.ps1 (-Role research, EMPTY -WorkDir, run_in_background) + watchdog Monitor -> record row. See Claude-Handoffs\ENVIRONMENT-RUNBOOK.md.

## Research results (12/4)
- nk-research-1 (qwen3.5:9b, 16K): FAIL, ran out of context after 30 calls. Lesson: seed exact URLs + use the 100K model.
- nk-research-2 (qwen3.5-100k, overlay team-small-web-research-100k.yml, switcher BIG): PASS. Results: research\nk-research-2-results.md
  (wgpu 0.33.0, Py 3.11+, Win DX12/Vulkan OK, WGSL compute YES, shader-f16 YES, >1GB buffers = check adapter.limits on host).
- Webtool problems: pypi robots.txt block, arXiv SSL CERTIFICATE_VERIFY_FAILED, marginalia 429. Q3 (Flow-Lenia) still open.

## Next
1. Q3 Flow-Lenia when the webtool arXiv SSL bug is fixed (or via Wikipedia/GitHub).
2. Write the v0 spec (CPU NumPy, ~5k particles, 128^2 field, energy conservation first).
