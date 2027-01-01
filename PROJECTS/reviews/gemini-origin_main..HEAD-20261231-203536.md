# Gemini adversarial review: origin/main..HEAD

- Model: gemini-4-hydrogen (gemini-4-hydrogen)
- Range: `origin/main..HEAD`
- Specs: PROJECTS/spacing/spec-SPACING.md
- Tokens: prompt 25460, output 2280, thinking 38336, total 66076
- Finish: STOP, 340.5 s
- Date: 2026-12-31 20:35

---

The implementation in `gpu/spacing.wgsl`, `gpu/spacing_gpu.py`, `gpu/globe_gpu.py`, and `gpu/test_spacing_gpu.py` faithfully reproduces the integer arithmetic, cube-edge transforms, dynamic binning, and determinism guarantees of `SPEC SPACING` parts A and B, with no spec violations or non-deterministic reductions found in the shader logic. However, the single bind-group layout binds 12 storage buffers (and `sp_shove` accesses 10), exceeding WebGPU's guaranteed `maxStorageBuffersPerShaderStage` limit of 8, and several critical integration paths—most notably `sp_bin_blocks` with `bin_blocks > 256`, `touch()` filtering for deaths/births during `step()`, and `bonds` + `spacing` parity against `CpuGlobe`—are not verified for correctness by `test_spacing_gpu.py`.

## Findings

1. **Severity: major | Category: 1 (Bug / device limits)**
   - **Location:** `gpu/spacing_gpu.py` (lines 55–61), `gpu/spacing.wgsl` (lines 30–41, 453–563)
   - **What is wrong:** `Spacing.__init__` builds a single bind group layout with 12 storage buffers (`bindings 1..12`, all with `ShaderStage.COMPUTE` visibility), and `sp_shove` statically references 10 of them (`parts`, `em`, `state`, `touch`, `rad`, `counts`, `offsets`, `blocks`, `records`, `rmax`). WebGPU's baseline guaranteed limit for `maxStorageBuffersPerShaderStage` is 8 (and many drivers cap at 8 or 10). Because `globe_gpu.py`'s device creation is outside the diff, I cannot see whether `GpuGlobe` requests a higher limit or relies on adapter defaults; on any device/driver with limit < 12 (or < 10 for `sp_shove`), pipeline/bind-group-layout creation fails validation.
   - **Concrete failure scenario:** Running `set_spacing(8)` on a WebGPU adapter/backend enforcing the default `maxStorageBuffersPerShaderStage = 8` (or a Vulkan/D3D12 device with limit 8 or 10) raises a validation error in `create_bind_group_layout` or `create_compute_pipeline`.
   - **Confidence:** medium (depends on the adapter/requested limits in `globe_gpu.py`'s `request_device`, which is not visible in the diff).
   - **Smallest fix:** In `sp_shove`, read slot `i`'s `f, a, b, ei, ri` from `records[me * 6u + 1..5]` instead of `parts` and `rad` (eliminating `rad` from `sp_shove` and removing 6 scattered reads), and pack `counts`, `offsets`, `blocks`, and `cursor` into a single `bins` storage buffer (reducing total storage buffers from 12 to 8, and `sp_shove`'s to 7).

2. **Severity: minor | Category: 1 (Bug / stale state)**
   - **Location:** `gpu/globe_gpu.py` (hunk `@@ -800,16 +835,21 @@`, `set_parts`), `gpu/spacing_gpu.py` (lines 130–140)
   - **What is wrong:** `Spacing.touch()` relies on `self.last_stamp` and `stamp_buf` to return 0 for non-living or newly inserted slots. `GpuGlobe.set_parts()` writes `parts_buf` directly without clearing `self._spacing`.
   - **Concrete failure scenario:** In a world with `spacing = 8` that has already run `step()` (`last_stamp == t + 1`), calling `set_parts(new_arr)` (e.g., loading a state or killing/replacing creatures) and then reading `touch()` before the next `step()` returns stale non-zero `(tu, tv, press)` values from the previous world for any slot whose `stamp == last_stamp` (even if that slot is now dead in `new_arr`).
   - **Confidence:** high.
   - **Smallest fix:** In `GpuGlobe.set_parts()`, call `if getattr(self, "_spacing", None) is not None: self._spacing.clear()`.

3. **Severity: minor | Category: 1 (Bug / stale state)**
   - **Location:** `gpu/globe_gpu.py` (hunk `@@ -800,16 +835,21 @@`)
   - **What is wrong:** `reset()` sets `self.spacing = 0`, but writes `if not hasattr(self, "body_r16"): self.body_r16 = 10923`, leaving any modified `body_r16` intact across `reset()`.
   - **Concrete failure scenario:** Calling `w.set_spacing(4, 5000)` followed by `w.reset()` leaves `w.body_r16 == 5000` instead of the default `10923` (harmless if `set_spacing(n)` is always called with `r16=10923`, wrong if `body_r16` is inspected or `spacing` restored directly).
   - **Confidence:** high.
   - **Smallest fix:** Unconditionally set `self.body_r16 = 10923` in `reset()`.

- **Category 2 (Spec mismatches):** none found.
- **Category 3 (Determinism and bit-exactness):** none found. (Note: `sp_scatter` uses `atomicAdd` on `cursor`, so record order within a bin varies across runs, but `sp_shove` accumulates `sx`, `sy`, and `pr` in `i64` integer arithmetic with no overflow possible at real capacities, and `sp_init` uses `atomicMax` on `rmax`, so all outputs are bit-exact.)
- **Category 5 (Silent science changes):** none found.

## Untested paths

- **Multi-chunk `sp_bin_blocks` (`bin_blocks > 256`, `ch > 1`):** `gpu/test_spacing_gpu.py` Checks 2–4 only run at `N <= 16` (`nbins <= 6144`, `bin_blocks <= 24`, so `ch == 1` in `sp_bin_blocks`). Check 6 runs `N = 64` (`bin_blocks = 384`, `ch = 2`) and `N = 200` (`bin_blocks = 3750`, `ch = 15`), but Check 6 only measures timing and never checks `parts` or `touch()` for correctness.
- **Check 3 skipped without `scipy`:** If `scipy` is absent, Check 3 prints `SKIP` and `test_spacing_gpu.py` still exits 0 (`SPACING GPU OK`), leaving `step()` parity against `CpuGlobe` (including `r16` ramping, `spacing = 4`, `p_move_death`, `s_birth`, and `t > 0` edge crossings) unverified on the card.
- **Interaction of `bonds` + `spacing` (`b_pull` -> `p_move_death` -> `spacing` -> `b_clear`):** Check 3 uses a brainless world with bonds off; Check 5 enables brains and bonds with `spacing = 8` but only asserts `error == 0`, `alive > 0`, and `(w.touch()[:, 2] > 0).any()`, never comparing against `CpuGlobe`.
- **`touch()` zeroing for deaths and births within `step()`:** Check 2 tests dead slots only via `_spacing.run(...)` (without `p_move_death` or `s_birth`), and Check 5 never checks that slots killed in `p_move_death` or born in `s_birth` report `[0, 0, 0]` in `touch()`.
- **Mid-run switching:** Check 1 toggles `set_spacing(8)` then `set_spacing(0)` before step 0. No test runs steps with `spacing > 0`, switches `set_spacing(0)` mid-run (checking `touch()` zeroes immediately and subsequent steps diverge from nothing), or switches `set_spacing` on mid-run at `t > 0`.
- **Same-spot odd parity (`(i + j + t + k) & 1 == 1`) in `test_spacing_gpu.py`:** The hand-crafted same-spot check in Check 2 only exercises `i=0, j=1, t=0, k=1` (even sum -> first axis), and Check 4 only runs `t = 0`. (Check 2's `ref_spacing.npz` may cover odd parity, but its contents are not in the diff.)
- **`bgy > 1` in `sp_bin_local`:** Requires `nbins > 65535 * 256` (`N > 836`), not exercised anywhere.

## Questions for the author

1. What `maxStorageBuffersPerShaderStage` limit does `GpuGlobe` request in `device = adapter.request_device(...)` (outside this diff)? If it does not explicitly request `>= 12`, why did `Spacing` bind 12 storage buffers instead of packing `counts`/`offsets`/`blocks`/`cursor` and reading `ri` from `records`?
2. Was `scipy` installed when `test_spacing_gpu.py` was run for commit `19f923dc` ("All checks of test_spacing_gpu.py pass"), or was Check 3 skipped?
3. Was correctness ever checked against `CpuGlobe` or a brute-force reference at `N >= 42` (where `bin_blocks > 256` and `sp_bin_blocks` loops with `ch > 1`)?