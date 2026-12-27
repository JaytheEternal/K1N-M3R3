# Gemini adversarial review: origin/main..HEAD

- Model: gemini-4-hydrogen (gemini-4-hydrogen)
- Range: `origin/main..HEAD`
- Specs: proofwork/spec-QUALITY.md, proofwork/spec-LOOK.md
- Tokens: prompt 19766, output 3463, thinking 32387, total 55616
- Finish: STOP, 138.2 s
- Date: 2026-12-27 12:05

---

No critical bugs or determinism regressions were found in the diff: `quality=False` leaves the Performance path untouched, GPU accumulation uses deterministic `u32` `atomicAdd`/`atomicMax` on cleared buffers with read-only world state, and `bonds_drawn` matches Performance whenever both are near. However, there are a few minor spec mismatches and boundary issues—most notably that `wob + s` in `planet` can shift ground lookups up to ~0.74 squares instead of the spec's 0.45 limit, `shine`/`finish` bleed creature halos onto empty black tiles in `net` view and outer pixels lose hue accuracy to `u32` truncation, key `l` flips `v.quality` even on CPU worlds where the menu item is disabled, and `test_quality.py` misses `far` mode on `map` and `sphere` (all `sphere` and `map` cases in it actually fall in the `near` regime) as well as extinction/empty-world and overlap cases.

## Findings

1. **Minor — Category 2 (Spec mismatch): Ground lookup shift in `planet` can exceed 0.45 squares**
   - **Location:** `gpu/look.wgsl`, hunk `@@ -189,16 +191,65 @@`, lines 221–230 (`planet`).
   - **What is wrong:** Spec QUALITY Q1 states: *"The ground colour is the mean of four squares looked up close to d, shifted by at most 0.45 of a square, so edges are soft and irregular."* In `planet`:
     ```wgsl
     let wob = (vec3<f32>(noise(p * 1.3 + 5.0), noise(p * 1.3 + 71.0), noise(p * 1.3 + 133.0)) - 0.5) * 0.5;
     ...
     let s = vec3<f32>(select(-0.18, 0.18, (k & 1u) == 1u), select(-0.18, 0.18, (k & 2u) == 2u), select(0.18, -0.18, k == 1u || k == 2u));
     let c = colour[dir_to_square(normalize(p + wob + s))];
     ```
     Each component of `wob` is in `[-0.25, +0.25]` and each component of `s` is `±0.18`, so each coordinate of `wob + s` is up to `0.43`, but the 3D vector norm (and its tangent projection perpendicular to `d`) reaches up to `0.43 * sqrt(3) ≈ 0.745` squares (`0.43 * sqrt(2) ≈ 0.608` even when `d` is axis-aligned).
   - **Concrete failure scenario:** Where all three noise samples near a cube-face edge or biome border approach `0` or `1`, one of the four taps samples ~0.74 squares away from `d`, blurring narrow 1-square features wider than 0.45 squares.
   - **Confidence:** High.
   - **Smallest fix:** Scale `wob` and `s` so the 3D radius is `<= 0.45`, e.g. `(noise(...) - 0.5) * 0.32` (half-range `0.16`) and `±0.10` in `s` (`0.26 * sqrt(3) ≈ 0.450`), or clamp the tangential offset vector to length `0.45`.

2. **Minor — Category 1 (Bugs): Creature glow bleeds onto unused black margins in `net` view**
   - **Location:** `gpu/look.wgsl`, hunk `@@ -215,35 +266,45 @@`, lines 271 & 296 (`pixels`), and hunk `@@ -400,16 +464,77 @@`, lines 483–511 (`shine`, `finish`).
   - **What is wrong:** In `pixels`, unused net cells (`!ok`) and pixels outside the globe (`a * a + b * b > 1.0`) are set to `0xFF000000u` (black). `shine` accumulates glow into `glow` across the full `pixel_box(p - reach, p + reach)` without checking whether destination pixels belong to a net face, and `finish` unconditionally mixes `glow` onto `image[i]`:
     ```wgsl
     let was = image[i];
     var col = vec3<f32>(f32(was & 255u), f32((was >> 8u) & 255u), f32((was >> 16u) & 255u));
     ...
     if (top > 0.0) {
       let a = 1.0 - exp(-1.6 * top);
       col = mix(col, light / top * 255.0, 0.85 * a);
     }
     ```
     In `net` view, creatures near a face border paint halos onto the empty black padding between unfolded cube faces rather than staying on the planet (and halos do not wrap across joined cube edges or across `lon = ±pi` in `map`).
   - **Concrete failure scenario:** A creature sitting on the edge of face 4 (row 0, col 1) in `net` view (`px=24`) casts a visible coloured halo up to 40 pixels wide into the empty black tile `(0, 0)` or `(2, 0)`.
   - **Confidence:** High (visible in the diff for `pixels`, `shine`, and `finish`; note that `discs` is outside the diff, so whether `discs` itself clips to `!ok` cannot be confirmed from the diff alone).
   - **Smallest fix:** In `finish` when `lp.view == 0u`, skip glow mixing on pixels where `was == 0xFF000000u` (or compute face/ok from `(X, Y)`), while keeping off-limb glow only for `sphere` if desired.

3. **Minor — Category 1 (Bugs): Integer truncation in `shine` shifts hue in faint halos**
   - **Location:** `gpu/look.wgsl`, hunk `@@ -400,16 +464,77 @@`, line 489 (`shine`) and line 505 (`finish`).
   - **What is wrong:** `shine` quantizes light with `vec3<u32>(256.0 * power * (1.0 - q * q) * (1.0 - q * q) * col)` (truncating toward zero). In `near` mode (`power = 0.35`), `256.0 * 0.35 = 89.6`. For a creature colour with a small channel (e.g., `40/255 ≈ 0.157`), the maximum value at `q = 0` is `14u`, and for `q > 0.7` the smaller channels truncate to `0u` while the dominant channel remains `1u` or `2u`. `finish` then normalizes by `light / top * 255.0`, projecting the outer halo to pure R/G/B/RG/etc.
   - **Concrete failure scenario:** A creature with mixed-channel colour in `near` mode produces an outer halo pixel where `light = (1, 0, 0)` instead of its actual hue, tinting the rim of the halo towards a primary colour.
   - **Confidence:** High.
   - **Smallest fix:** Use a larger fixed-point multiplier in `shine` and `finish`, e.g. `4096.0` instead of `256.0` (`4096 * 0.75 = 3072` per creature still allows >1,000,000 overlapping creatures on one pixel before `u32` overflow).

4. **Minor — Category 2 (Spec mismatch): Key `l` toggles `v.quality` on CPU worlds even though `"Quality look"` is disabled, and help text omits creature light direction**
   - **Location:** `gpu/viewer.py`, hunk `@@ -38,16 +38,17 @@`, line 46 (`KEYS`); hunk `@@ -592,16 +595,24 @@`, lines 603–605 (`toggle_quality`); hunk `@@ -1520,16 +1535,18 @@`, lines 1543–1544; hunk `@@ -1607,21 +1624,26 @@`, lines 1637–1641.
   - **What is wrong:**
     1. `sync_menu` disables `"Quality look"` when `v.painter_name != "gpu"` (`gpu_ok = "disabled"`), matching `"World look"`, and Q7 says *"Key `l`. Only for the world look"*. Unlike `toggle_look()`, `toggle_quality()` has no guard (`self.quality = not self.quality`), so pressing `l` on a CPU world flips `v.quality` and toggles the checkmark of the disabled `"Quality look"` menu item.
     2. Spec QUALITY intro says *"Texture, soft edges between two kinds of ground, the blue rim and the direction the light on a creature comes from are decoration. The help page says so."* The `KEYS` entry on line 46 lists `hills, soft edges and the blue rim are only decoration` but omits the creature light direction.
   - **Concrete failure scenario:** Open a CPU world in the viewer and press `l`; `View -> Quality look` is greyed out yet its check mark turns on and off.
   - **Confidence:** High.
   - **Smallest fix:** Guard `toggle_quality` with `if not self.look_painter: return` (and skip `"l"` on non-GPU worlds in the `KEYS` self-test on line 1966, like `"w"`), and add `, and light on creatures` to the `KEYS` string on line 46.

5. **Minor — Category 1 (Bugs): `test_quality.py` `drawn(False)` can match a stale pre-toggle frame if `v.paint_ms.clear()` races with an in-flight paint**
   - **Location:** `gpu/viewer.py`, hunk `@@ -1811,16 +1834,27 @@`, lines 1842–1852 (`run_gui` self-test).
   - **What is wrong:** `v.paint_ms.clear()` runs on the GUI thread without synchronizing with the worker thread. If the worker thread is currently inside `paint(..., quality=False)`, it finishes shortly after `clear()` and writes `v.paint_ms[False]`. Later, after `do_key("l")`, `drawn(False)` sees `False in v.paint_ms` and returns immediately without waiting for a post-`l` frame.
   - **Concrete failure scenario:** In the self-test, an in-flight Performance frame finishes after `v.paint_ms.clear()`, so `drawn(False)` exits before the post-`l` Performance frame is drawn (though `v.quality` is already `False`, so the assertion still passes).
   - **Confidence:** Medium (depends on worker timing during the self-test).
   - **Smallest fix:** Record `n` or wait for `False in v.paint_ms` after setting `v.quality = False` when `False` was removed after `drawn(True)`, or clear `v.paint_ms.pop(False, None)` right after `do_key("l")`.

## Untested paths

- **`far` mode on `map` and `sphere` (`sq_px < 16`):** In `gpu/test_quality.py`, `("map", 20, None)` has `sq_px = 20`, `("sphere", 8, None)` has `sq_px = (768/2 - 2) * (pi/2) / 32 ≈ 18.75 >= 16`, and `("sphere", 8, (200, 200, 400, 400))` has `sq_px ≈ 72`. None of the `map` or `sphere` tests ever exercise `far` mode (`quality=True` with `sq_px < 16`).
- **Both Performance and Quality in `far` mode (`sq_px < 8`):** No test in `gpu/test_quality.py` runs with `sq_px < 8` (e.g. `px = 4`), leaving `far` mode with `quality=False` vs `quality=True` side-by-side untested.
- **Overlapping specks in `far` mode (spec Q5) and overlapping balls/bonds in `near` mode (spec Q6):** `test_quality.py` only checks pixel colour/luminance for a lone creature (`n0 = 1`) and never checks that overlapping specks keep their mean hue while growing towards full colour, that higher-slot balls overwrite lower-slot balls (`key > 1u`), or that bond tubes (`key == 1u`) render with width/height and sit under balls and over halos.
- **Empty / extinct world (0 living creatures):** No test exercises `shine`/`finish` when `glow` is all zero (`top == 0.0`).
- **World feature flags and paint parameters under `quality=True`:** No test checks `dim != 1.0` (ensuring creatures/bonds are unaffected by `dim` while ground scales), `forest = 0.0` / `forest = 1.0`, `bonds = False`, `world.bond_shut = True`, or worlds without map/forest/bonds/genes (spec LOOK L9).
- **Opening a new world after `v.paint_ms` is populated:** `viewer.py` never clears `v.paint_ms` when switching worlds, so the accelerator initially displays the smoothed timing of the previous world.

## Questions for the author

1. In `gpu/viewer.py`, when `v.look == "data"` on a GPU world, should key `l` and `"Quality look"` still toggle `v.quality` (as `x`/`v.colour` does), or should `"Quality look"` be disabled while in `"data"` look given Q7's *"Only for the world look"*?
2. Is `v.paint_ms` intentionally preserved across opening a new/different-sized world (`Ctrl+O` / `n`), or should `v.paint_ms.clear()` be called when replacing `v.world` so a small world's ms/picture doesn't linger for a large world (and vice versa)?
3. In `gpu/look.wgsl`, is creature halo spillover past the limb in `sphere` view intended, and was spillover onto `!ok` empty net tiles in `net` view overlooked?