# KINMERE LOCAL-TEAM SCORECARD (Owner 12/9 4:01 AM: "push the local team ... track how the local team performs and log it")
Started 2026-12-09 04:03 AM EST by Claude. One row per job (a job = one piece of work, possibly several runs).
Worker = Qwen4-35B-A3B UD-IQ2_XXS (35B total, ~3B active per token; whole model on the 16 GB GPU, 64K context, KV q8_0)
unless noted. Difficulty: 1 = copy/edit, 2 = new code from an exact recipe, 3 = new maths/geometry, 4 = GPU shader
(WGSL) or GPU driver, 5 = GPU shader with new maths (crossings, sums, exact integer agreement with the CPU).
Columns: tries = runs until the job passed (fix runs count); Claude = what Claude had to do beyond the brief
(none / found the bug / wrote the fix brief / TOOK OVER); caught by = who found each bug (TESTS = the frozen tests,
REVIEW = Claude reading the code).

| When (EST) | Job | Diff | Runs (label: turns, time, result) | Tries | Bugs (caught by) | Claude | Verdict |
|---|---|---|---|---|---|---|---|
| 12/9 3:01-3:07 AM | G1 tests (test_globe_geom.py, 318 lines) | 2 | G1-TW: 8 t, 255 s, OK; G1-TW2: 4 t, 15 s, OK | 2 | 1: T2 compared shapes (S,4) vs (S,) (REVIEW) | found the bug, 1-line fix brief | GOOD: near line-for-line from the recipe |
| 12/9 3:07-3:57 AM | G1 geometry (globe_geom.py, 229 lines: cube-sphere, edge map, crossing, tables) | 3 | G1-CC: 41 t (turn cap), 48 min, 8 FAILs; G1-CC2: 8 t, 31 s, ALL PASS | 2 | 1: transposed frame lookup in 2 places (TESTS showed it; worker could not find it in 41 turns; Claude found it in review) + debug prints left in (REVIEW) | found the bug, wrote the exact fix | MIXED: 95% right on the first run, but stuck on one subtle bug; with the bug named, fixed in 31 s |
| 12/9 3:58-4:02 AM | G2 tests (test_globe.py, 275 lines) | 2 | G2-TW: 10 t, 180 s, OK; G2-TW2: 7 t, 15 s, OK | 2 | 1: per-face info line used channels not faces (REVIEW; info only) | 1-line fix brief | GOOD |
| 12/9 4:02-4:36 AM | G2 CPU answer key (globe_cpu.py, 427 lines: sun, diffusion, decay, creatures with crossing) | 3 | G2-CC: 42 t, 31 min, 60/64 PASS + correct report; G2-TW3 (test fix): 8 t, 30 s, ALL PASS | 1 (code) + 1 test fix | 1: SPEC bug, T8 'brightest square' ignored unequal square areas (the CODER found it, measured it, quoted the 4 spec lines, stopped) + 1 nit: diffusion vectorised over channels instead of the spec's loop (REVIEW; same result) | checked its claim (light/aq lands within 0.035 rad), fixed the spec, 1-line test fix brief | VERY GOOD: code right first time; it caught MY mistake instead of bending the code to pass |
| 12/9 4:43-4:52 AM | J1 GPU test harness (test_field_globe.py, 377 lines: wgpu rig for the field shader + 5 parts) | 3 | J1-TW: 14 t, 346 s, OK (FAILS 5 on the placeholder, as asked); J1-TW2: 6 t, 46 s, OK | 2 | 2 (REVIEW): table binding size 4*S bytes instead of 16*S (worker; would have failed a CORRECT shader); check(a == b) on arrays crashes (copied from CLAUDE's spec shorthand) | found both, fixed the spec, 3-line fix brief | GOOD: wgpu pattern copied right; one real size bug that no test run could show yet |
| 12/9 4:52-5:08 AM | J1 field shader (field_globe.wgsl 155 lines, FIRST local-team GPU shader + check_globe_wgsl.py) | 4 | J1-CC: 38 t, 16 min, ALL PASS + COMPILE OK | 1 | 0 bugs (Claude blind review + 4-model panel; every panel YES disproved on the GPU) | none (8 of its 16 tool errors = Claude's brief allowed 2 commands, runner allows 1) | EXCELLENT: bit-exact first try, incl. the untested 2-D dispatch path (proven later by label L4) |
| 12/9 5:28-5:42 AM | J1 label script (reviews/J1/label_checks.py, 76 lines: runs reviewers' claimed inputs on the GPU) | 2 | LBL: 21 t (cap), FAILED; LBL2: 2 t, 45 s, OK; LBL3 (fix of CLAUDE's recipe): 5 t, 45 s, OK | 2 | 1 worker: try 1 wrote unasked defensive helpers (API guessing, a CPU-step copy) and no cases; 1 CLAUDE: recipe used beam 256 at N=2 (all light rounds to 0 -> divide by zero) | stricter whole-file recipe; 5-line fix brief | MIXED: free-form try failed; with an exact structure it wrote the file in 45 s |
| 12/9 5:50-6:35 AM | J2 crossing harness (test_cross_globe.py, 298 lines: wgpu rig for cross_check + 5 parts) | 2 | J2-TW: 20 t, FAILED (context overflow); J2-TW2: 3 t, FAILED (same); J2-TW3 (after Qwen4 reload): OK, FAILS 5 as asked; J2-TW4 (API fix): OK, ALL PASS | 4 | 3 worker: invented wgpu calls (encoder.compute_pass, buffer.read_sync), gg.ROW_* rows globe_geom lacks; forced-corner loop builds 2 of 4 corner types (random points still cover the other 2: 29-61 per face, measured) + 1 CLAUDE: brief left out the dispatch snippet | 2 context failures = setup (panel auto-reload), not the worker | MIXED: right structure, guessed the API where the brief was silent |
| 12/9 6:20-6:32 AM | J2 creature shader (particles_globe.wgsl: 10 targeted edits to the 593-line M4 template; cube-edge crossing) | 4 | J2-CC: OK first try, all 13 entry points compile; crossing bit-exact on 15,000 points once the harness ran (6:35 AM) | 1 | 0 bugs (Claude diff review: exactly E1-E10, cost uses rotated velocity, no flat-grid leftovers; 4-model panel: correct) + 1 SCOPE slip: added 10 unused ROW_* lines to globe_geom.py (answer key) to unblock the broken harness | brief did not say 'edit ONLY this file' | EXCELLENT: targeted-edit brief = small context, first-try pass |
| 12/9 2:28-2:31 PM | J2 harness corner fix (test_cross_globe.py points(): force all 4 corner types) | 1 | J2-TW5: 1 Edit, ALL PASS, 4 corner types measured | 1 | 0 | none | GOOD: exact one-Edit brief, done as asked |
| 12/9 3:03-3:05 PM | J3 GPU-vs-CPU globe tests (T10a field, T10 full x2 beams, T11 determinism, T12 crossing stress; +128 lines in test_globe.py) | 2 | J3-TW: 5 t, 105 s, OK (T7-T9 PASS + FAILS 4 'no globe_gpu' as asked) | 1 | 0 (Claude review vs spec 8c) | none | EXCELLENT: exact spec, only the allowed file, no scope creep |
| 12/9 3:10-3:13 PM | J4 globe GPU driver (globe_gpu.py: Claude-assembled FieldRig + M4 driver, 10 targeted edits -> GpuGlobe) | 4 | J4-CC: 14 t, 90 s, STOPPED + correct cause report (binding 9 read-only); J4-CC2 (1-line fix): 6 t, 30 s, ALL TESTS PASSED | 2 | 1 CLAUDE: brief said read-only bindings may use plain storage (wrong); worker's claim 'wgpu-py cannot declare read-only' FALSE (read_only_storage exists) | brief bug | EXCELLENT: stopped instead of editing other files; GPU globe == CPU bit for bit |

## Planned harder jobs (the push)
J1 field_globe.wgsl (diff 4) -> J2 particles_globe.wgsl (diff 5, the hardest: crossing + exact sums on the GPU)
-> J3 GPU tests T10-T12 (diff 2) -> J4 globe_gpu.py driver (diff 4). Judge: compile check + GPU == CPU bit for bit.
Retry ladder: try 1-2 whole job, try 3 split into smaller jobs, then Claude takes over (logged as TOOK OVER).

## Patterns so far
- Recipe-style briefs (exact names, numbers, formulas) give near line-for-line results.
- Failure mode seen: a subtle numpy indexing bug the worker cannot locate by itself, even with failing tests; it
  spends its turns adding debug prints instead. Fix runs with the cause named are fast (15-31 s).
- G2 (12/9 4:36 AM): first time the worker found a bug in CLAUDE's spec. It reported a spec/test contradiction with
  measured numbers and did NOT edit the frozen test or fudge the code. Briefs that say "stop and report a spec
  conflict" work.
- J1 (12/9 5:43 AM): the first GPU shader was bit-exact on the first try (diff 4). Hardest job so far went best: a
  proven template (field.wgsl) + an exact contract. The weakest result was the SMALLEST job with no template
  (label script): it hedged with guessed APIs. Template > size as a predictor of success.
