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
