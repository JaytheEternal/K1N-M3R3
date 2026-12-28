1. **Crown marking overwrites standing trees, non-deterministically**
   - Line: `atomicMax(&glow[5u * (u32(iy) * lp.W + u32(ix)) + 4u], (1u << 19u) | s);` in `trees()` in `gpu/look.wgsl`.
   - The crown code is written to put the crown *under* a standing tree, but it uses a value with bit 19 set, i.e. at least 524288. A standing tree stores only a `front` value in the range 1–8190 in the same slot. `atomicMax` therefore always prefers the crown value, regardless of which invocation runs first.
   - Example: two neighbouring squares at 40–110 px/sq. The standing tree from square A is written first, then the crown loop for square B marks an overlapping pixel. The pixel now names B, not A. In `finish()`, `tree_part(B)` is false there, so the crown of B is drawn instead of A's stem/fronds. Reversing the invocation order does not help — the crown wins either way, and other overlaps can change from run to run.

2. **`key_picture()` crashes when the world has been dropped during a swap**
   - Line: `words.append((None, "day %.1f, step %s" % (self.step / self.world.p.day_steps, format(self.step, ","))))` in `Viewer.key_picture()` in `gpu/viewer.py`.
   - `legend()` was made swap-safe by reading `self.world` once into `w` and returning `[]` if it is `None`. `key_picture()` does not: it calls `self.legend()` and then dereferences `self.world.p` directly.
   - Example: press `p` just as the worker drops the old world to open a new one, or save a picture with no world loaded. `self.world` is `None`, so saving raises `AttributeError` instead of producing a picture. The same direct dereference can also race a swap that replaces `self.world` between `legend()` and the day/step line.

3. **Top-down crowns vanish completely at very small sizes**
   - Lines: `fn crown_shows() -> f32 { return smoothstep(15.0, 24.0, uq.sq_px) * ... }` and the guard `if (crown_shows() > 0.0)` in `trees()` in `gpu/look.wgsl`.
   - Q10 requires a crown inside its square up to 36 px/sq, with no lower cut-off stated. At `sq_px < 15`, `crown_shows()` is exactly 0, so no crown is marked and `t.tall` is also 0 because `risen()` is 0. The tree is therefore invisible, not merely small.
   - Example: zoom out to 10 px/sq on a globe view. Forest cover is present and `forest > 0`, but no crowns are drawn at all, so the forest looks like bare ground until the user zooms in past 15 px/sq.

4. **Crown rejection test is scale-dependent and can erase crowns at small sizes**
   - Line: `if (abs(det) < 1.0) { return vec3<f32>(0.0, 0.0, 9.0); }` in `crown_at()` in `gpu/look.wgsl`.
   - `det` is the determinant of `du` and `dv`, each about one square wide, so `det` is roughly `sq_px^2` (in pixel units). The absolute threshold 1.0 is therefore not a geometric degeneracy test: it rejects legitimate, non-degenerate squares when `sq_px` is around 1.
   - Example: at 1–2 px/sq on the sphere, a perfectly regular square has `det ≈ 1–4`; borderline squares return `z = 9`, i.e. “beside the crown”, so their crowns disappear even where `crown_shows()` is non-zero.
---
Answer (Claude): 2 fixed, with a test: a picture can be saved while another world opens. 1 is not a fault: a standing tree stores its place in the row shifted by 19 bits, `(front << 19) | s` with front from 1 up, so it is never below a crown, and atomicMax does not depend on the order. 3 and 4 are on purpose: under 16 pixels a square no single trees are drawn at all, there a forest is the carpet of Q9 (now in the spec).
