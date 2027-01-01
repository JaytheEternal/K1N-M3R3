# Handoff 12/31/2026: next is Qwen4's touch job (spec SPACING part C)

**What:** rows 20 to 22 (touch), borrowed touch, the switch in the recipe, saves and rewind. One night batch for the local team. Prepare it, say what it needs from the card, and start it only when Jay says the card is free for the night. No study runs.

**Read:** `PROJECTS/spacing/spec-SPACING.md` part C (C1 to C6), `gpu/spacing_gpu.py`, `gpu/spacing.wgsl`. Pattern for briefs and the batch: `briefs/brief-REWIND-CODE.txt`, `briefs/task-REWIND-CODE.txt`, `proofwork/batch-1229-clouds-count.batch` (model `qwen4-xs-64k`, window KINMERE; a frozen test and a GATE per job). Launch only with `PROJECTS/run-batch-rc.ps1`.

**Settled with the spec's owner:** spacing on = 21 direct rows in all three modes, off = 18. The mode changes only what rows 20 to 22 read: 0, own touch, or the donor's.

**What I found in the code (read, not tried):**
- `REFLEX_ROWS` and `REF_IN = 18` stand in three places: `brain_v2.py` (lines 29 and 35, `pool_size`), `brain_v2.wgsl` (`REF_IN`, `is_reflex`, `ref_row`, the pool size in `birth`) and the processor key of the brains. 18 or 21 has to become a setting of the running brains. New rows go at the END of the pool.
- `senses.py` `KINDS` has codes 1 to 7. `touch` would be 8, with `axis` and `full`. The sense table holds at most 32 rows.
- Donors: `b_scr_fill` with `sl_local`, `sl_blocks`, `sl_scatter` in `particles_globe.wgsl` build LIST. With `think_living` on, `step()` already builds LIST after `b_senses`. Borrowed touch needs LIST before the three rows are written and its own salt 0x54434800.
- My suggestion, not decided: a small pass of its own, with its own bind group (touch, stamp, X, LIST), after `b_senses` and the scramble and before the think, that fills rows 20 to 22 from the table's `touch` rows. The main bind group is already long.
- Touch of the step before must be read through its stamp: a slot born after the passes, or refilled, must read 0. `Spacing.touch()` does this on the processor side; the pass must do the same.
- `reset()` switches spacing off and clears touch, and `set_parts()` clears touch. Load and rewind must put `spacing`, `r16`, `touch_mode` and the touch table back AFTER both.
- Saves: `savegame.py` (pack, load), `rewind.py` and `rewind_card.py` (two kinds of history), `recipe.py` `switches`.

**Tools:** scipy only in `muse-review/py-scipy` (PYTHONPATH). `muse-review/gpuq.sh "why" MIN command` books the card; run one at a time, each under `proofwork/guard_run.py`. `muse-review/tmp/digest.py GPUFOLDER` proves that spacing off equals an older copy. `PROJECTS/spacing/spacing_time.py` and `touch_size.py` read saves only.

**State, 12/31/2026 evening:** the card version is in main (merge cfe8ca2), 8 small moves. Nothing of the touch job is written. The clone `muse-review/merge` stands on main with nothing open and is free to use; start a new branch there.

**Touch as measured** (N 64 save at step 321911, one seed, 8 moves, one day left out, then one full day looked at 20 times, about 114,000 alive, energy error 0). 12.2 % are not touched at all. At 50 / 90 / 95 / 99 / 99.9 %:
- |tu| and |tv| together: 2300 / 8270 / 10315 / 14412 / 19463. With `full` 13107, 1.72 % read the ceiling of 127.
- press: 11678 / 56131 / 70592 / 91780 / 109892. With `full` 65536, 6.51 % read 127.

The design thread sets both `full` values from this; take them from the spec, not from here.

**Checks to run again after the touch job:**
- `gpu/test_spacing_gpu.py` (72 s on the card) and `gpu/test_spacing.py` (processor, needs scipy).
- `gpu/test_globe.py`, `test_rewind_full.py`, `test_bonds.py`, `test_brains_save.py`.
- `digest.py` on the new folder and on `muse-review/tmp/oldgpu/gpu`, the gpu folder from before spacing: with spacing off all three lines must be equal.
- `test_size.py` needs `runs/`, which a fresh clone lacks: start it with the main checkout's `gpu` as current folder.

**Not tested yet:** switching spacing on or off in the middle of a run as a test of its own, and spacing together with ties compared with a processor world (the card run with ties only checks that energy is exact). The switch belongs in this job's frozen test.

## Ready to start, 12/31/2026 night

The test is frozen and the jobs are written, on branch `claude/project-thread-7jod6t`; no code yet. Five small jobs, because jobs that read whole files ran out of memory on 12/29: brains and sense words, the touch pass, the world, saves and the switch, rewind. Each has its own part of `gpu/test_touch.py` (`--part 1` to `5`) and a GATE. Work folder `proofwork/touch1` (a copy of `gpu/`), batch `proofwork/batch-1231-touch.batch`, both only on the PC. Gemini read the test and the job texts; its points are worked in.

The test has never run on the card. Its own sums were checked on the processor (the brains' key with 21 rows, the reading of touch, the scenes at the cube edges).

Once Jay says the card is free: look at GPU-BOOKING.md, then `PROJECTS/run-batch-rc.ps1 -Batch proofwork/batch-1231-touch.batch`. It stops at the first job that fails. Afterwards copy the changed files to `gpu/`, run the checks listed above and `gpu/test_recipe.py` (its list of switches has one more line now), one review, merge.

Choices made in the jobs, all inside the spec:
- The three rows need no change to a world's sense table: with spacing on they are there with the spec's numbers. A table may name its own (`21 touch axis=1 full=999`). Another sense in rows 20 to 22 is refused.
- A world set up fresh still gets its founders' brains while spacing is off, so their direct weights for touch are 0, as in an old save. The world of part E3 (spacing from the first day) needs one more small step for random ones.
- Saves from the processor's world with spacing on are refused.

## Built and checked, 12/31/2026, 10:10 PM

Qwen4 wrote all five parts; `gpu/test_touch.py` passes, parts 1 to 5. Part 1 first stopped on a mistake in the test (it compared slots nobody is born in yet), not in the code. All checks listed above pass again, `test_recipe.py`, `test_clouds.py` and `test_size.py` too, and the three lines of `digest.py` are equal to those of the folder from before spacing. Gemini: two small points fixed (no list of the living made for nothing in worlds with old brains; `set_touch` refuses numbers past 32 bits); its third, that going back leaves spacing on, is not so, because `put_back` resets the world first.

Next: part E1, `PROJECTS/spacing/day-check.md` and `day_check.py`, results in `F:/Kinmere-data/spacing/day`. Jay sees the tie numbers before anything longer.

## For the next thread, 12/31/2026, 11:05 PM

Read `day-check.md`: part E1 is done and two stop rules are met. Nothing longer runs before Jay's answer. Worlds after the two days: `F:/Kinmere-data/spacing/day/s1-*-free-real-world.npz` (bodies full size, touch in the save). Files per run there too; the mixed pair with the sun is in `day-sun`. `day_check.py` runs from a frozen copy of `gpu/` (on the PC: `proofwork/touch1/frozen`), one run takes 7 to 10 minutes and about 2.5 GB of memory. To queue behind the card's booking: `proofwork/touch1/q.sh "why" MINUTES command`.
