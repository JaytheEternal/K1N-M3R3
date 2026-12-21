# BV2 GPU build - handoff (Claude, 12/18 ~11 PM ET)

Branch `claude/project-thread-j8n83r` (from origin/main cb6b793). Sign commits with
`git -c user.signingkey=<HOME>\.ssh\id_ed25519.pub commit ...` (repo config still names the old GPG key).

## Done
- Part 1 = jobs (a)-(d) + V11 size step: `gpu/brain_v2.py` + `gpu/brain_v2.wgsl` (GpuBrainsV2). Selftest
  `python -B gpu/brain_v2.py --selftest` 10/10 (GPU == bv2size SizedBrains). Commit 7bbd982 (Verified, pushed).
  Also in 7bbd982: job (g) (globe_gpu glab buffer + set_guild_labels for every bp_on world; untested until smoke),
  fix of bv2size/bv2_size_ref.py double grow/shrink.
- Gemini review PROJECTS/reviews/gemini-7bbd982-*.md: fixed limit 8->9 and check_layout axis (UNCOMMITTED in gpu/brain_v2.py).

## Running / next
- Part 2 batch proofwork/batch-1219-bv2-world.batch (jobs BV2-WIRE, BV2-SENSEG, BV2-SCRAMBLE in proofwork/bv2w,
  briefs/task-BV2-*.txt, task review reviews/task-BV2-W-review.txt). Console PROJECTS/batch-1219-bv2-world.console.txt.
  Local jobs tend to hit max turns: rerun the job's test, fix small things directly, then install bv2w files into gpu/
  (globe_cpu.py, globe_gpu.py, particles_globe.wgsl, senses.py, brain_v2.*, new test_bv2_*.py), commit, Gemini review.
  If the model stays loaded after a failed batch, run tools/run_batch.py directly with --after-keep-loaded.
- Part 3: AGY brief 002 = savegame brain v2 format (FORMAT 3: header I, HMAX, O, R, BW; rows via brain_v2 pack,
  load_rows) once part 2 is on the branch; local job = bp_ladder brain-era options (spec V8 (4)(h): --brains with
  h0/table from calib + cover centre 19, V4 counts, scrambled arm at hz 1/4, capacity 1M, brains in branch.npz,
  day-0 guild shares brain-era vs pre-brain) + Gemini's bug: --branch rerun must use the save's capacity, not the CLI.
- Then V8 (5) smoke (seed 1, hz 0, 1 day, full vs scrambled, intake per guild; exercises job (g)), (6) recalibrate,
  HOLD for the Owner before F5.
