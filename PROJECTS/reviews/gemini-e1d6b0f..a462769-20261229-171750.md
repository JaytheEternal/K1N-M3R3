# Gemini adversarial review: e1d6b0f..a462769

- Model: gemini-4-hydrogen (gemini-4-hydrogen)
- Range: `e1d6b0f..a462769` paths: gpu/look.py, gpu/cloud_look.wgsl, gpu/test_cloud_look.py, gpu/viewer.py
- Specs: PROJECTS/clouds/spec-CLOUDS.md
- Tokens: prompt 17896, output 2597, thinking 26871, total 47364
- Finish: STOP, 201.2 s
- Date: 2026-12-29 17:17

---

**Verdict: Conditional pass with one shader bounds bug and one self-test state-corruption bug.** The per-pixel cloud shader matches `clouds.words()`/`clouds.shade()` math, respects close-up creature contrast, and does not mutate sim state during painting, while the slider, menu, and legend key handle the core states; however, negative window coordinates on `"net"` views hit undefined `u32(floor(...))` behaviour in `cloud_look.wgsl`, the GUI self-test leaves mutated `cloud_seed`/`cloud_strength16` on the open world, and `"sphere"` + `quality=True` is explicitly skipped by the tests so its radius agreement with `AIR = 0.94` cannot be confirmed from this diff.

## Findings

1. **Major — Category 1 (Bug): Undefined `f32` to `u32` conversion for negative coordinates in `"net"` view**
   - **Location:** `gpu/cloud_look.wgsl` (`looks_at`, lines 51–58)
   - **Code:**
     ```wgsl
     if (lp.view == 0u) {
       let np = lp.N * lp.px;
       let col = u32(floor(fx)) / np;
       let row = u32(floor(fy)) / np;
       var face = 9u;
       if (row == 1u && col < 4u) { face = (col + 3u) % 4u; }
       else if (col == 1u && row == 0u) { face = 4u; }
       else if (col == 1u && row == 2u) { face = 5u; }
       if (face == 9u) { return none; }
     ```
   - **What is wrong:** In WGSL, converting a negative `f32` to `u32` produces an unspecified value and commonly clamps to `0u` on Metal/DX12 backends. If `fx < 0.0` or `fy < 0.0`, `col` or `row` can clamp to `0u` instead of failing the face check.
   - **Failure scenario:** Calling `LookPainter.paint("net", ..., window=...)` zoomed in near the left edge of face 3 (`i = 0`, so `fx < 0` in the left margin) or top edge of face 4 (`j = N - 1`, so `fy < 0`) paints clouds in the empty margin outside the net (`col == 0u, row == 1u` matches `face = 3u`). `test_cloud_look.py` avoided this only by forcing `edge = 3` (line 68).
   - **Confidence:** High.
   - **Smallest fix:**
     ```wgsl
     let fc = i32(floor(fx));
     let fr = i32(floor(fy));
     if (fc < 0 || fr < 0) { return none; }
     let col = u32(fc) / np;
     let row = u32(fr) / np;
     ```

2. **Minor — Category 1 (Bug): GUI self-test permanently overwrites `cloud_seed` and `cloud_strength16` on the open world**
   - **Location:** `gpu/viewer.py` (`run_gui`, lines 3181–3189)
   - **Code:**
     ```python
     kept_look, kept_sky, v.look = v.look, v.world.p.clouds, "world"
     for sky_, word in enumerate(("off", "drifting", "frozen")):
         v.world.set_clouds(sky_, 1); show_legend()
         ...
     v.clouds = 0.0; want("key: clouds not shown", any(text == "clouds: frozen, clouds not shown" for _, text in v.legend())); v.clouds = 0.5
     v.world.set_clouds(kept_sky, 1); v.look = kept_look; show_legend()
     ```
   - **What is wrong:** `v.world.set_clouds(1, 1)` and `v.world.set_clouds(2, 1)` overwrite `p.cloud_seed = 1` and `p.cloud_strength16 = strength_frozen(...)`. Restoring with `v.world.set_clouds(kept_sky, 1)` fails to restore the original `cloud_seed` and `cloud_strength16` (and when `kept_sky == 0`, Spec A8 states `set_clouds(0)` keeps `seed` and `strength16`, leaving `cloud_seed=1` and the frozen strength behind so a subsequent *Drifting clouds* switch per Spec A9 will use `seed=1` and the frozen strength instead of the world's seed and `clouds.STRENGTH16`).
   - **Failure scenario:** Running the self-test on a clear world (or a cloudy world with `cloud_seed != 1`) and continuing to use it or saving it leaves altered cloud settings on `v.world.p`.
   - **Confidence:** High.
   - **Smallest fix:** Save `kept_seed, kept_str = v.world.p.cloud_seed, v.world.p.cloud_strength16` and restore `v.world.set_clouds(kept_sky, kept_seed, kept_str)` (or restore the two fields directly when `kept_sky == 0`).

3. **Minor — Category 2 (Spec mismatch): Clouds live in `cloud_look.wgsl` and compute from `clouds.words()` instead of `look.wgsl` and `cloud_table`**
   - **Location:** `gpu/cloud_look.wgsl` (lines 1–2, 83–91), `gpu/look.py` (`_ready_clouds`, lines 262–281)
   - **Spec quote (D):** `"A layer of its own in look.wgsl, drawn from the same table as the sim, over ground, trees and creatures."`
   - **What is wrong:** Rather than adding a layer in `look.wgsl` that reads the sim's square-resolution `cloud_table`, the diff adds a separate `cloud_look.wgsl` shader that re-evaluates the 24 waves of `clouds.words()` per pixel and perturbs the edges with procedural 3D noise (`noise(q * 17.0)`, `noise(q * 41.0)`). While this avoids blocky square edges up close and avoids triggering `world.cloud_table()` writes, it diverges from the spec wording and duplicates the wave/soft-edge logic separately from `clouds.py` / `cloud_table`.
   - **Confidence:** High.
   - **Smallest fix:** If per-pixel clouds and edge puffs are desired, update Spec CLOUDS D to match `cloud_look.wgsl` and `clouds.words()`.

4. **Needs more context — Possible Category 1 (Bug): `sphere` view with `quality=True` (`AIR = 0.94`)**
   - **Location:** `gpu/cloud_look.wgsl` (`looks_at`, lines 67–73), `gpu/test_cloud_look.py` (`part_same_sky`, line 35)
   - **Code:**
     ```wgsl
     let D = f32(3u * lp.N * lp.px);
     let a = (fx - D / 2.0) / lp.R;
     let b = (D / 2.0 - fy) / lp.R;
     if (a * a + b * b > 1.0) { return none; }
     ```
     ```python
     for fine in ((False, True) if view != "sphere" else (False,)):     # the Quality globe is a little smaller than squares() says
     ```
   - **What could be wrong:** `cloud_look.wgsl` uses `lp.R` verbatim. If `look.py` scales `lp.R` by `AIR = 0.94` on the host when `quality=True`, `cloud_look.wgsl` is fine; if `look.wgsl` scales `lp.R` by `0.94` inside the shader when `lp.quality == 1u`, `cloud_look.wgsl` will draw clouds into the empty border around the Quality globe.
   - **Context needed:** `LookPainter.paint()`'s `lp_buf` packing (`gpu/look.py` lines 290–330) and `pixels()` in `gpu/look.wgsl`.

5. **Determinism & bit-exactness (Category 3):** None found (the picture path does not alter sim buffers; `cloud_look.wgsl` uses deterministic integer hashing and read-only world settings).

6. **Silent science changes (Category 5):** None found.

## Untested paths

- **`view == "sphere"` with `quality=True`:** Explicitly excluded in `gpu/test_cloud_look.py:35`, so the cloud boundary against the `AIR = 0.94` Quality globe is never tested.
- **Zoomed/panned `window != None` on `"map"`, `"sphere"`, and `"net"` borders:** `test_cloud_look.py` only passes `window` on `"net"` with `edge = 3` (away from `fx < 0` / `fy < 0`).
- **Dynamic `image_buf` reallocation:** Changing `view` or `px` on the same `LookPainter` instance after a cloudy `paint()` (exercising `self._cloud_image is not self.image_buf` bind-group recreation in `gpu/look.py:271`).
- **`Viewer.key_picture()` cloud text:** Tested only via `v.legend()` in `gpu/viewer.py:3181–3189`; `key_picture()`'s fallback for `"clouds: off"` and `"clouds: ..., clouds not shown"` on a CPU globe world or in `"data"` look is not exercised by any test in the diff.
- **World menu *Drifting clouds* switch:** Spec A9's menu toggle and its omission for `FROZEN` worlds are not exercised in the diff's tests.
- **`v.world` becoming `None` after a cloudy world was open:** `show_legend()` (`gpu/viewer.py:2307`) returns early when `w is None`, leaving `cbar` packed until another world loads.

## Questions for the author

1. In `LookPainter.paint()` and `look.wgsl`, is `AIR = 0.94` applied to `lp.R` before writing `lp_buf`, or inside `look.wgsl` when `lp.quality == 1u`?
2. Is replacing `look.wgsl` + `cloud_table` with per-pixel `clouds.words()` + edge `noise()` in `cloud_look.wgsl` an intentional change to Spec D that should be reflected in `PROJECTS/clouds/spec-CLOUDS.md`?
3. Should `View -> Clouds in the picture` (and `Forests`) be disabled when `v.painter_name != "gpu"` or when the open world has no clouds, matching `World look` / `Quality look`?