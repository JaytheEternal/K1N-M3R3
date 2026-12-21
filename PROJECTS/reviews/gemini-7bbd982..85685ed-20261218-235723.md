# Gemini adversarial review: 7bbd982..85685ed

- Model: gemini-4-hydrogen (gemini-4-hydrogen)
- Range: `7bbd982..85685ed`
- Specs: proofwork/spec-BV2.txt
- Tokens: prompt 71726, output 3071, thinking 27536, total 102333
- Finish: STOP, 322.7 s
- Date: 2026-12-18 23:57

---

**Verdict:** Not ready to merge without fixes. I found two real GPU bugs in the new sense-table plumbing (`used_layers` drops `flags` when detecting `crowd`/`trees`, and `energy` layer 33 is allowed on square-only sense kinds, causing out-of-bounds `fld` reads), one minor calibration-to-table mismatch on `NO SIGNAL` / V10 `cover` centering, and a major testing gap: `bp_ladder.py --brains --start seeded` (the actual F5 spin-up path) is completely untested, leaving `set_founders`/`add_guild` brain initialization on `GpuBrainsV2` unverified.

## Findings

1. **Major — Category 1 (Bug): `used_layers` in `GpuGlobe.__init__` fails to mask out `flags`, risking out-of-bounds reads on 16-byte `crowd_buf`/`trees_buf` stand-ins**
   - **Location:** `gpu/globe_gpu.py` line 290 (`GpuGlobe.__init__`) vs `gpu/senses.py` line 150 (`rows`).
   - **What is wrong:** `senses.rows` packs `(slot | (code << 8) | (layer << 16) | (flags << 24), a, b, w)`. In `gpu/globe_gpu.py` line 290:
     ```python
     used_layers = self.sense_rows[:self.n_sense, 0] >> 16
     self.use_crowd = bool(np.any(used_layers == senses.CROWD))
     self.use_trees = bool(np.any(used_layers == senses.TREES))
     ```
     Because `flags` sits in bits 24..31, `>> 16` evaluates to `layer | (flags << 8)`. Any row with `flags != 0` (`rel_v`/`slope_v` has `flags |= 1`, `scramble=1` has `flags |= 2`, `clevel ... others=1` has `flags |= 4`) will not equal `34` or `35`.
   - **Concrete failure scenario:** A sense table with `"8 clevel crowd others=1 med=10 div=4"` (or `"10 rel_v crowd ..."` without `rel_u crowd`, or `"4 rel_v trees ..."`) sets `self.use_crowd = False` (or `self.use_trees = False`). `crowd_buf`/`trees_buf` is created as a 16-byte stand-in, `p_crowd`/cover-copy is skipped, and `b_senses` reads `crowd[sq]`/`trees[sq]` out of bounds on a 16-byte buffer. It was only masked in `test_bv2_senseg.py` because `bv2_table` also happens to include `flags == 0` rows on both layers (`4 clevel trees` without `others=1`, `9 rel_u crowd`).
   - **Confidence:** High.
   - **Smallest fix:**
     ```python
     used_layers = (self.sense_rows[:self.n_sense, 0] >> 16) & 0xFF
     ```

2. **Major — Category 1 (Bug): `energy` layer (33) is accepted on square-layer sense kinds, causing out-of-bounds `fld` reads in `b_senses`**
   - **Location:** `gpu/senses.py` lines 20–48 (`KINDS`, `layer_code`) and `gpu/particles_globe.wgsl` lines 605–616 (`layer_at`), 754–768 (`b_senses`).
   - **What is wrong:** `senses.layer_code("energy", F)` returns `ENERGY = 33`, and `KINDS` allows `takes_layer = True` for `slope_u`, `slope_v`, `rel_u`, `rel_v`, and `level` without forbidding `ENERGY`. In `particles_globe.wgsl`, `b_senses` only special-cases `layer == 33u` inside `kind == 7u` (`clevel`); for kinds `3u`, `4u`, `5u` it calls `layer_at(33u, ...)`, which falls through to `atomicLoad(&fld[layer * PP.gg + sq])`, indexing way past the end of `fld` (which only has `F` channels, typically 1–4).
   - **Concrete failure scenario:** Passing `"1 rel_u energy scale=32 floor=1000"` or `"1 level energy shift=10"` passes `senses.rows(p)` without error and executes out-of-bounds GPU reads on `fld[33 * PP.gg + sq]`.
   - **Confidence:** High.
   - **Smallest fix:** In `gpu/senses.py` `parse()`, reject `ENERGY` for any non-`clevel` kind:
     ```python
     if layer == ENERGY and code != 7:
         raise ValueError(f"'{raw.strip()}': 'energy' layer is only valid with clevel")
     ```

3. **Minor — Category 1 (Bug): `bv2_sense.calib_level` / `calib_slope` `NO SIGNAL` outputs (`div=0`, `scale=0`) fail `senses.parse` and would divide by zero in WGSL**
   - **Location:** `gpu/bv2_sense.py` lines 97, 101, 125 (`calib_slope`, `calib_level`) vs `gpu/senses.py` lines 24–32 (`KINDS`) and `gpu/particles_globe.wgsl` line 775.
   - **What is wrong:** On a constant or empty sample array, `calib_level` returns `(0, 0, 'NO SIGNAL')` and `calib_slope` returns `(0, CF, 'NO SIGNAL')`. `bv2_sense.level_value` guards `if div <= 0: return 0`, but `senses.KINDS` enforces `div >= 1` for `clevel` and `scale >= 1` for `rel_u`/`rel_v` (and WGSL computes `c / i64(row.z)` with no `div == 0` guard).
   - **Concrete failure scenario:** If any recalibration world (e.g., an arm/run with zero cover or an unused channel) yields `NO SIGNAL` on one of the 18 calibrated rows, passing its `calib.npz` to `senses.bv2_table()` raises `ValueError` in `senses.parse()`.
   - **Confidence:** High.
   - **Smallest fix:** In `senses.bv2_table`, emit `"{slot} const value=0"` (or raise a clearer error) when `div <= 0` or `cs <= 0`.

4. **Minor — Category 2 (Spec mismatch): `bv2_sense.py` does not compute, save, or apply the V10 `cover` mean-centre constant**
   - **Location:** `gpu/bv2_sense.py` lines 167, 294–301, 319–321 (`sense_rows`, `calib.npz`, `calib.txt`) and `gpu/bp_ladder.py` line 284 (`brain_params`).
   - **What is wrong:** Spec BV2 v2 V10 states: `"row 4 = clip(cover level - MEAN, -127, 127), MEAN = round(bank mean of row 4) (19 on runs/bv2-v2/sense-v9), recomputed at every recalibration (CS5, GPU job (6)); GPU job (e) carries it as the row's centre constant."` `bv2_sense.py` never computes or saves `cover_centre` in `calib.npz` or `calib.txt` (and `bv2_sense.sense_rows` still emits uncentered row 4), while `bp_ladder.py` hardcodes `19` in `senses.bv2_table(cal, 19)`.
   - **Concrete failure scenario:** When GPU job (6) runs `bv2_sense` to recalibrate on the smoke-check brain run, `calib.npz` will not record the new `MEAN` of row 4, and `bp_ladder.brain_params` will silently keep the stale `19` unless manually edited.
   - **Confidence:** High.
   - **Smallest fix:** In `bv2_sense.run()`, compute `cover_centre = int(np.round(bank_rows[:, 4].mean())) if len(bank_rows) else 0`, write `cover_centre` to `calib.npz` and `calib.txt`, and read `cal.get("cover_centre", 19)` in `bp_ladder.brain_params`.

5. **Category 3 (Determinism and bit-exactness):** None found in the visible diff (integer reductions/atomics, ascending slot list `sl_local`/`sl_blocks`/`sl_scatter` without atomic append, two-buffer `sx` -> `bx` copy in `b_scr_fill`, and format-3 save/load round-trip are deterministic).

6. **Category 5 (Silent science changes):** None found in the visible diff.

## Untested paths

- **`bp_ladder.py --brains --start seeded` (`seeded_spinup` -> `bd.set_founders` + `bd.add_guild`):** `test_bv2_ladder.py` only runs `start="random"` for `--brains` (line 63 comment explains `capacity=200000` is too small for `add_guild`), and only passes `"seeded"` to the `capacity=2000000` refusal check before any world is constructed. The actual F5/V3 spin-up path (`set_founders` and `add_guild` on a `GpuBrainsV2` world) is never exercised.
- **Upkeep with `h < 16`, mixed `h`, or starving creatures:** `test_bv2_wire.py` tests `bc16=819` only at fixed `h=16` (`test_upkeep_zero`), `bc16=3277` only at fixed `h=32` on step 1 (`test_upkeep_cost`), and `brain_grow16=8192` only with `brain_bc16=0` (`test_size_step`). It never tests `upi < 0` (`h in {4, 8, 12}`), simultaneous `brain_grow16 > 0` and `brain_bc16 > 0`, `brainup_out` when `h != 16`, or `e < cost` partial-payment behavior.
- **`clevel` and layer-flag edge cases:** No test exercises `clevel` with a negative `centre` (WGSL `bitcast<i32>(row.w)` sign extension), `clevel crowd others=1` without `rel_u crowd`, or `trees`/`crowd` with `rel_v`/`slope_v`/`scramble=1` (the cases broken by Finding 1).
- **`set_brain_scramble` sense verification & extinction edge cases:** `test_bv2_scramble.py` tests `read_senses(True)` and `GpuGlobe(..., brain_scramble=1)` but never verifies `set_brain_scramble(1)` on a running world directly; `b_scr_fill`, `savegame` format 3, and `bp_ladder` are untested at `n_alive == 0` (extinction) and `n_alive == 1`.
- **`bp_ladder.py` `--branch` / `--brain-h0` / `--prebrain` edge cases:** Untested for `--brain-h0 != 16`, `--prebrain` on a non-`--branch` `seeded` run, and `--branch` on a v1-brain (`brains=1, brain_v2=0`) save.

## Questions for the author

1. **Unseen dependency (`bp_detect.py` and `GpuBrainsV2.__init__`):** How do `bd.set_founders` and `bd.add_guild` behave when `brains=1, brain_v2=1`? Specifically, when `add_guild` places newcomers into free slots (some of which may have previously held creatures that died during `seed02`/`seed1` in `seeded_spinup`), are their brain rows (`W`, `HV`, `HS`) initialized to fresh founder brains, or do `add_guild` newcomers inherit stale weights/memories from dead slots (or uninitialized/zeroed `h`)?
2. Is `--branch` in `bp_ladder.py` ever expected to handle a v1-brain save (`brains=1, brain_v2=0`)? Line 340 checks `bool(w0.p.brain_v2) != bool(brains)`, which would treat a v1-brain save as pre-brain (`brains=False`) and omit `"brains": 1` from `d4.json`.
3. For GPU job (6) recalibration, do you intend to extend `bv2_sense.py` to emit `cover_centre` in `calib.npz`, or update the `19` constant in `bp_ladder.py` manually?