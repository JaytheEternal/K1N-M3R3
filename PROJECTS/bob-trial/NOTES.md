# Bob sprite trial: notes for the final sprites

- Look chosen by Jay (2026-12-25): soft joins with the glass skin, glass leading. `soft.pipe` with `glassy = 1`, see `glass-pair.png`.
- **Steps in the body colour** (like height lines on a map), in the same places in Bob and Blender. Cause: the glow is six nested see-through shells (`_sb`, `_sa` and `shells()` in `soft.pipe`), and each shell's edge is one step. To try: more shells, each fainter, so the total glow stays the same. More shells cost build and render time. Not tested yet.
- **The Blender comparison is not a fair mark on colour or glow.** `glass-pair-blender.png` used Blender's default AgX view, which softens strong colours, and had no added glow, while Bob's picture has bloom. For a fair one: View Transform "Standard" and a glow effect. The times (47 s Bob, 151 s Blender, one run each, 6 processor threads) are not affected by the view setting.
- Still missing in the soft version: the bond sockets.
- `offset2d-sliver.pipe`: a four-point outline that `offset2d` splits in two in Bob 1.3. Cause unknown.
