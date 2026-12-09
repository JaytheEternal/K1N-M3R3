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
| 12/9 4:02 AM- | G2 CPU answer key (globe_cpu.py: sun, diffusion, decay, creatures with crossing) | 3 | G2-CC: running | | | | |

## Planned harder jobs (the push)
J1 field_globe.wgsl (diff 4) -> J2 particles_globe.wgsl (diff 5, the hardest: crossing + exact sums on the GPU)
-> J3 GPU tests T10-T12 (diff 2) -> J4 globe_gpu.py driver (diff 4). Judge: compile check + GPU == CPU bit for bit.
Retry ladder: try 1-2 whole job, try 3 split into smaller jobs, then Claude takes over (logged as TOOK OVER).

## Patterns so far
- Recipe-style briefs (exact names, numbers, formulas) give near line-for-line results.
- Failure mode seen: a subtle numpy indexing bug the worker cannot locate by itself, even with failing tests; it
  spends its turns adding debug prints instead. Fix runs with the cause named are fast (15-31 s).
