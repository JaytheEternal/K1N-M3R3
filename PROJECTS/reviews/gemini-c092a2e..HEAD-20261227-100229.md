# Gemini adversarial review: c092a2e..HEAD

- Model: gemini-4-hydrogen (gemini-4-hydrogen)
- Range: `c092a2e..HEAD` paths: gpu/
- Specs: proofwork/spec-LOOK.md
- Tokens: prompt 35202, output 2893, thinking 35244, total 73339
- Finish: STOP, 282.8 s
- Date: 2026-12-27 10:02

---

**Verdict:** Request changes. While the core `look.wgsl` rendering, cube-edge bond math, and numpy reference tests in `test_look.py` are solid, there is a crash-inducing thread race between `viewer.py`'s GUI legend loop and `drop_world()`, a GUI/worker race on `self.look`/`self.dim`, and a workgroup-stride bug in `look.wgsl` for capacities over 16.7M.

## Findings

### 1. GUI/worker thread race crashes `legend()` during `drop_world()`
- **Severity:** major
- **Category:** 1 (Bug / race condition)
- **Location:** `gpu/viewer.py` lines 295 (`drop_world`), 523–534 (`legend`), 1011–1014 (`show_legend`)
- **What is wrong:** `show_legend()` runs on the Tkinter main thread, checks `w = v.world; if w is None: return`, and calls `v.legend()`. Inside `v.legend()`, `self.world` and `self.look_painter` are read again unsynchronized while the worker thread can run `drop_world()`:
  ```python
  # viewer.py:295
  self.world, self.painter, self.look_painter, self.snaps = None, None, None, None
  ```
  ```python
  # viewer.py:523-532
  w = self.world
  ...
  if getattr(w, "bond_on", False):
      if not self.look_painter.bonds_drawn:
  ```
- **Concrete failure scenario:** When loading/rebuilding a world with `close_first=True`, `show_legend()` sees `w` is not `None`, enters `v.legend()`, reads `w = self.world` (with `bond_on == True`), and then `drop_world()` sets `self.look_painter = None`. Line 531 raises `AttributeError: 'NoneType' object has no attribute 'bonds_drawn'` on the GUI thread.
- **Confidence:** high
- **Smallest fix:** Read `w, lp = self.world, self.look_painter` once in `legend()` (or pass them from `show_legend()`), and return the `"data"`/empty legend if `w is None or lp is None`.

### 2. `energy_stats`, `count`, `ground`, `bonds`, and `discs` use `lp.gx` (the pixel-grid width) instead of their own dispatch grid width
- **Severity:** major
- **Category:** 1 (Bug / wrong index)
- **Location:** `gpu/look.py` line 250 (`gxi, gyi = _groups(W * H)`), `gpu/look.wgsl` lines 142, 154, 168, 381, 405
- **What is wrong:** `lp.gx` is populated with `_groups(W * H)[0]`, which is only the X workgroup count for `pixels` and `resolve`. All five other compute shaders also compute their global index with `lp.gx`:
  ```wgsl
  let i = gid.y * (lp.gx * 256u) + gid.x;
  ```
  Whenever `cap` (or `S`) exceeds `65535 * 256 = 16,776,960` (so `_groups(cap)` has `gy > 1` and `gx == 65535`) while `W * H < 16,776,960` (`lp.gx < 65535`), `gid.y > 0` wraps back onto indices already processed by `gid.y == 0`.
- **Concrete failure scenario:** A world with `capacity = 20_000_000` rendered at `px = 1`, `N = 32` (`W * H = 12,288`, `lp.gx = 48`) runs `count`, `discs`, `bonds`, and `energy_stats` with `gid.y == 1` mapping to slot `12288`, double-counting slots `12288..` in `count`/`counts[0]` and skipping slots `16,776,960..19,999,999`.
- **Confidence:** high
- **Smallest fix:** Replace `lp.gx` in every shader entry point with `@builtin(num_workgroups) nwg: vec3<u32>` and `gid.y * (nwg.x * 256u) + gid.x`.

### 3. `render()` reads `self.look` and `self.dim` separately across threads
- **Severity:** major
- **Category:** 1 (Bug / race condition)
- **Location:** `gpu/viewer.py` lines 489–495 (`dim`), 500 (`toggle_look`), 588–595 (`render`)
- **What is wrong:** `render()` runs on the worker thread and evaluates:
  ```python
  if self.look == "world":
      arr = self.look_painter.paint(self.view, px, sun, dim=self.dim, ...)
  ```
  `self.dim` re-reads `self.dims[self.look]`. If the GUI thread runs `toggle_look()` (`self.look = "data"`) between the `if` condition and evaluating `self.dim`, `look_painter.paint` runs with `self.dims["data"]` (`0.5`) instead of `self.dims["world"]` (`1.0`). (Similarly `self.colour` / `self.forest` can change mid-`render`.)
- **Concrete failure scenario:** While paused or stepping, pressing `w` just as `render()` enters the `if self.look == "world":` branch renders a world-look frame dimmed to `0.5`; if the worker had already consumed `self.draw_now`, the mismatched brightness remains until the next draw.
- **Confidence:** high
- **Smallest fix:** Snapshot `look_mode = self.look`, `dim = self.dims[look_mode]`, `colour = self.colour`, `forest = self.forest` together at the start of `render()`.

### 4. `bonds_drawn` overcounts clipped diagonal bonds when `window` is used
- **Severity:** minor
- **Category:** 2 (Spec mismatch — `L8`: "`painter.bonds_drawn` = how many bonds the last picture drew")
- **Location:** `gpu/look.wgsl` lines 366–376 (`draw_half`)
- **What is wrong:** `draw_half` checks only whether the expanded axis-aligned bounding box overlaps `[0, W-1] x [0, H-1]`, then unconditionally returns `true` even if no pixel in the box satisfies `seg_dist(...) <= wdt / 2.0`:
  ```wgsl
  let box = pixel_box(min(a, b) - wdt, max(a, b) + wdt);
  if (box.z < box.x || box.w < box.y) { return false; }
  for (var iy = box.y; iy <= box.w; iy = iy + 1) {
    for (var ix = box.x; ix <= box.z; ix = ix + 1) {
      if (seg_dist(vec2<f32>(f32(ix) + 0.5, f32(iy) + 0.5), a, b) <= wdt / 2.0) {
        atomicMax(&keybuf[u32(iy) * lp.W + u32(ix)], 1u);
      }
    }
  }
  return true;
  ```
- **Concrete failure scenario:** Zoomed into a window where a diagonal bond runs just outside a corner of the window—for example `a = (-10, 8)`, `b = (8, -10)` with `wdt = 1.0`—`box` is `(0, 0, 9, 9)` (non-empty), `seg_dist` at `(0.5, 0.5)` is `~2.12 > 0.5`, zero pixels are written to `keybuf`, yet `draw_half` returns `true` and increments `counts[0]`.
- **Confidence:** high
- **Smallest fix:** Track `var hit = false;` inside the `seg_dist(...) <= wdt / 2.0` branch and `return hit;`.

### 5. Legend shows `"bonds: zoom in to see them"` when already zoomed in if 0 bonds are visible
- **Severity:** minor
- **Category:** 2 (Spec mismatch — `L11`: `and "bond: wide = more sharing" when bonds are on`)
- **Location:** `gpu/viewer.py` lines 530–533 (`legend`)
- **What is wrong:** `legend()` checks `if not self.look_painter.bonds_drawn:` to decide whether to show `"bonds: zoom in to see them"` vs `"bond: wide = more sharing"`. When zoomed in (`sq_px >= 8`) onto an empty region or when `bond_on` is True with 0 bonds present, `bonds_drawn == 0`, so the legend tells the user to zoom in even though they are already zoomed in.
- **Confidence:** high
- **Smallest fix:** Store `self.far = far` on `LookPainter` and gate `"bonds: zoom in to see them"` on `self.look_painter.far` instead of `not self.look_painter.bonds_drawn`.

## Untested paths

- **`colour="size"` in the near case (`discs`/`resolve`):** `test_look.py` checks `colour="size"` pixels in `part_far` (`px=1`), and calls `lp.paint("map", 8, SUN, colour="size")` in `part_plain` without checking any output pixel values against `body_stats.bodies` / `bond_run.SIZE_COLORS`.
- **Disc darker rim (`r >= 4.0`):** `part_near` tests a zoomed window where `r >= 4.0`, but only checks the center pixel colour and disc area, not that rim pixels (`r - 1.0 < d <= r`) are `col * 0.6`.
- **Windowed `map` and `sphere` bonds and `bonds_drawn` clipping:** `part_bonds` tests `window` only on `net` with a horizontal bond completely inside the window; windowed `map` (including edge wraparound), windowed `sphere`, and bonds outside/clipping a window are untested.
- **Near -> far -> near transition on the same `LookPainter`:** `part_plain` tests far -> near, but never transitions back from near (`keybuf` allocated) to far (`keybuf = None`) and back to near.
- **Energy percentile `refresh` rollover:** `test_look.py` uses `refresh=30` and never runs 30 near paints on one `LookPainter` to exercise `self._calls % self.refresh == 0`.
- **`viewer.py` self-test gaps:** Separate `v.dims` brightness preservation across `w`/`d` toggles, `show_legend()` forest slider visibility (`forest == 0` vs `> 0`, `forests=0` vs `1`) and bond-shut legend text, and `drop_world()` concurrency with `show_legend()` are not exercised.

## Questions for the author

1. In `look.wgsl` (`draw_half`, `lp.view == 0u`), if two bonded creatures somehow sat far apart such that `dot(slot_dir(j), frame_row(face_i, 0u)) <= 0.0` (e.g., on opposite faces), `draw_half` returns `false`. Can any simulation mechanic or `set_bonds` call produce bonds between non-adjacent faces, breaking the `L8` invariant that `bonds_drawn` equals the bond table size in unwindowed `net`?
2. Is `keybuf` intentionally freed on every `far` paint (`self.keybuf = None` in `_ensure_key`), forcing reallocation on every zoom-out/zoom-in transition, rather than keeping `keybuf` allocated once `px` is seen? (Note also that while `far` is True, `self._bg` still holds a reference to the old `keybuf` until the next near paint.)