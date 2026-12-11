# SPEC v0.3C (painter P5): detailed creatures when zoomed in  -- APPROVED by Owner 12/9 8:50 PM (D1-D5 all as recommended)
Owner idea 12/9: creatures are all little squares today; when zoomed in, show WHAT they are and WHAT they are doing.
Built on the GPU painter (v0.3B, P1-P4, commit 1d17f3b). Facts below were read from the code by Claude 12/9 ~8:35 PM (clock read 8:38 PM).

## What the Owner will see
Zoomed out: exactly today's picture (1-pixel dots). Zoom in until one ground square is >= 12 screen pixels wide (P5e) and
each creature becomes a small symbol:
| Look | Means | From (data the sim already has) |
|---|---|---|
| SHAPE  circle / triangle / diamond / square | eats mostly FOOD / DETRITUS / CHEMICALS / a MIX | diet genes (rows 7..6+F) |
| SIZE   small .. big | low .. high energy | energy (row 4, log scale, same scale as today's brightness) |
| WHITE TICK sticking out one side | the way it is moving (longer = faster); no tick = standing still | velocity (rows 2, 3) |
| COLOUR (unchanged) | family likeness: relatives share a hue; brightness = energy | today's dot colour |
| thin dark outline | makes symbols readable on bright ground | - |
Shapes also help colour-blind viewers (shape carries the diet even with no colour). Key `c` turns symbols on/off.
A legend line under the picture explains the four shapes.

## Decisions for the Owner (Claude's recommendation first)
D1 Shape = diet GROUP, not single channel. Channels are 0 food, 1 detritus, 2..F-1 chemicals (30 of them at full
   size F=32), so 4 shapes cannot cover 32 channels one-to-one. Groups: food share a0, detritus share a1, chemical
   share a2+...+a(F-1). Shares always add up to 65536 (=100%; the sim renormalises them). Alternative: one shape per
   channel, only possible at F=4 (test worlds), meaningless at full size.
D2 "Mixed" (square) = no group has MORE than half (share <= 32768). Ties between groups -> lower group (food first).
   Alternative thresholds: 40% (fewer squares) or 60% (more squares).
D3 Symbols start when a ground square is >= 6 screen pixels (about zoom x2-x6 depending on view and world size).
   CHANGED 12/9 10:22 PM (P5e, Owner decision 12/9 10:17 PM, 'we can change again if we dont like it'): start at >= 12 px,
   radius factor 0.45 -> 0.20 (Owner live test: ~8 creatures per square at the 200k cap hid the ground clusters).
   Side effects at 0.20: outline (r >= 3) needs s >= 15-30 px, centre dot (r >= 5) needs s >= 25-50 px.
D4 Square = "mixed" keeps today's look for generalists; specialists stand out.
D5 OPTIONAL "what it gives off" mark: creatures also carry OUTPUT genes (rows ROW_W..+F: each step a creature
   writes part of its energy into the ground, split by these shares; globe_cpu step 5 WRITE). Show it as a small
   centre dot in the ground's own colours: green = mostly food, brown = detritus, blue = chemicals, grey = mixed
   (same >half rule as D2), only when r >= 5. Recommendation: YES (it is a real behaviour, cheap, and reads well
   against the shape: e.g. a circle with a brown dot = eats food, leaves detritus). Can be dropped from P5b.

## Facts (verified 12/9 against gpu/globe_cpu.py, paint_globe.wgsl, painter.py, viewer.py)
- Diet genes: parts rows 7..6+F, uint32 holding 0..65536, sum per creature = 65536 (wc.renorm16). Eating: request on
  channel c = field[c] * a_c * ar16 >> 32 (globe_cpu ABSORB), so a_c is literally the share of effort on channel c.
- Velocity: rows 2 (VU), 3 (VV), int32 16.16 squares/step along the face's e_u, e_v; |v| clamped to vmax16.
- Output genes: rows ROW_W..ROW_W+F-1 (ROW_W = row_w(F) in globe_cpu = 7+F), also shares summing to 65536
  (renorm16; mutation re-normalises too). Ground colours: food (0,190,40), detritus (170,90,20), chemicals (20,40,190).
- Energy: row 4 (E) uint32; painter already has log(1+E) per slot in xyl[3k+2] and elo/ehi in stats[2], stats[3].
- Painter today: paint(view, px, sun_dir, dim, pct, yaw, pitch, dots, hue) -> full frame (H,W,3); W,H: net 4N*px x
  3N*px, map 4N*px x 2N*px, sphere 3N*px square, sphere radius R = W/2 - 2. Dots: entry paint_dots, 1 px each.
- Viewer zoom today = CPU crop + Image.NEAREST resize of the full frame (viewer.view_of): x0 = int(cx*W - cw/2),
  y0 = int(cy*H - ch/2), cw = W/zoom, ch = H/zoom, crop box (x0, y0, int(x0+cw), int(y0+ch)), resized to (W, H).
  Symbols need real screen pixels, so the GPU must paint the zoomed WINDOW itself (P5a).
- Free key: `c` (used today: space + = - s v h g p [ ] PageUp PageDown arrows 0 r d q Esc).

## Jobs (one file per job where possible; Qwen4 64K context: briefs paste these facts, Grep + small Reads only)
P5a WINDOW PAINTING (painter.py + paint_globe.wgsl). paint(..., window=None, shapes=False). window = (x0, y0, x1, y1)
    = the viewer's crop box in full-frame pixels (ints). Output stays (H, W, 3) of the full frame. Output pixel
    (X, Y) samples full-frame point fx = x0 + (X + 0.5) * (x1 - x0) / W, fy = y0 + (Y + 0.5) * (y1 - y0) / H, then
    the SAME per-view maths as today with fx, fy as floats (net: block from floor; map: lon/lat; sphere: a, b).
    Dots: full-frame float position (fxd, fyd) -> screen X = (fxd - x0) * W / (x1 - x0), same for Y; drawn only if
    on screen. window=None == today's picture exactly. New uniform at binding 12: struct Wq { x0, y0, sx, sy: f32,
    sq_px: f32, shapes: u32, pad0: u32, pad1: u32 } (4-byte scalars only; Q's layout is NOT touched).
    Proof (check_shapes.py w1-w3): w1 window=None and window=full frame == today exactly, 3 views; w2 net ground
    == viewer crop+NEAREST resize at zoom 2, 4, 16 (>= 99.9% of pixels, dots off); w3 map/sphere: 3000 random
    pixels' square == CPU dir_to_square of the analytic direction (>= 99.9%).
P5b SYMBOLS (paint_globe.wgsl entry paint_glyphs + painter.py). One thread per alive creature; skip if centre is
    more than r+8 px off screen. Screen square size s = sq_px (net/map: px * W/(x1-x0); sphere:
    R * (pi/2) / N * W/(x1-x0)). If shapes == 0 or s < 12 (was 6 until P5e): today's 1-px dot. Else:
      t = clamp((le - elo)/(ehi - elo), 0, 1) (0.5 if ehi <= elo); r = min(24, s * 0.20 * (0.5 + 0.5 t))
      (factor was 0.45 until P5e).
      (dx, dy) = pixel centre - creature centre, screen y down; up = -dy.
      circle   dx^2 + dy^2 <= r^2
      triangle -0.5r <= up <= r  and  |dx| <= (r - up) / sqrt(3)
      diamond  |dx| + |dy| <= r
      square   max(|dx|, |dy|) <= 0.8 r
      fill colour = today's dot colour; outline (only if r >= 3) = pixels inside the same shape at r+1 but not at
      r -> black. Heading: screen direction h = normalised (screen(pos + 0.25 * v/|v| squares) - screen(pos)),
      computed by projecting both points with the same per-view maths (no face wrap: tan/linear maths extend past
      the face edge); tick = pixels within 0.75 px of the segment centre + h*(r+1) .. centre + h*(r+1+L),
      L = max(2, r * 0.8 * |v| / vmax16) -> white. |v| == 0 -> no tick.
    Overlapping creatures: arbitrary winner (as today); proofs only judge isolated creatures.
    D5 centre dot (fixed 12/9 9:21 PM for the brief): pixels with dx^2+dy^2 <= (0.3 r)^2 when r >= 5, colour by the
    OUTPUT-gene group (green / brown / blue / grey). One colour per pixel, priority: tick > centre dot > fill >
    outline > ground. Wq.pad0 renamed vmax16 (u32). Proof file: gpu/check_glyphs.py g1-g7 (g6 = centre dot colour,
    g7 = map + sphere smoke test); brief: archive/briefs/v0.3/brief-P5b-GLYPHS.txt.
    Proof (check_shapes.py g1-g5, Claude): a hand-built world (GpuGlobe N=32 F=4; all slots dead except 8 placed
    on chosen empty squares with chosen genes / energy / velocity, written straight into parts_buf; painter
    refresh=1): g1 each symbol's pixel mask == CPU reference raster of the formulas above (>= 97% IoU, float edges);
    g2 shape class right for all 8 (incl. a 50/50 tie and a 34/33/33 mix -> square); g3 higher energy -> more
    pixels; g4 every tick pixel lies on the velocity side (dot((pixel - centre), h) > 0); g5 s < 6 or shapes=False ->
    identical to P5a output.
P5c VIEWER (viewer.py only). GPU painter: pass the crop box as window and skip view_of's crop/resize; CPU painter
    unchanged (fallback). Key `c` toggles shapes (default ON); legend line "circle food | triangle detritus |
    diamond chemicals | square mixed | size = energy | white tick = heading". Headless: existing checks + zoom checks
    (d)-(h) run for both painters (gpu tolerance: <= 2% pixels vs cpu crop path, symbols off).
P5d BENCH (bench_painter.py): add zoom x8 and x16 rows with shapes on, N=64 and N=418. Target: <= 30 ms per picture.

## Forward rule: brains + multicellular creatures (Owner 12/9 8:50 PM: must not limit them)
Symbols are DISPLAY ONLY: the painter reads parts/field and never writes them, so nothing here constrains what the
sim, brains or bonds can do. One symbol per CELL. When bonds (B1-B7) exist, a separate bond pass draws lines
between bonded cells on top of the symbols (the window painting from P5a is its base), so a many-celled creature
shows as its real arrangement of cells, whatever shape evolution gives it. No body shape is ever imposed.

## Not in P5 (recorded for later)
Body plans from bonds (B1-B7); animated swimming; per-channel chemical shapes; labels / click-to-inspect a creature.

## P5e SYMBOL SIZE (12/9 10:22 PM, Owner decision 12/9 10:17 PM)
paint_globe.wgsl only: `s >= 6.0` -> `s >= 12.0` and `s * 0.45` -> `s * 0.20`. Proof: check_glyphs.py updated by Claude
(creatures 2 squares apart, main window x16 = 48 px squares so outlines + centre dots stay tested, g1 also at x8 = 24 px,
g5 boundary: x3 = 9 px -> plain dots, x4 = exactly 12 px -> symbols). Proof proven first: passes on the old shader with the
old constants, fails on it with the new ones (g1 20% match, g5 symbols at 9 px).
