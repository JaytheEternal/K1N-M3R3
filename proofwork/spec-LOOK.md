# spec LOOK: the real world in the picture (viewer 0.3.6, step 3)

A second painter, `gpu/look.py` with `gpu/look.wgsl`, draws the **world look**: the land, the forests, the creatures and their bonds, in the film colours. The old painter
stays byte for byte as it is and is called the **data look** (food, waste and chemicals as colours). Watching never changes the world: the painter only reads.

**L1 Class.** `look.LookPainter(world)`; `.paint(view, px, sun_dir, dim=1.0, yaw=None, pitch=None, window=None, colour="way", forest=0.5, bonds=True)` gives (H, W, 3) uint8.
   Sizes, views (net, map, sphere), camera and `window` are those of `painter.GpuPainter.paint`. GPU worlds only.
**L2 Land.** Every square has one kind of ground, 0 to 3, by the rule of `bp_terrain.film_ground`, and the colours of `bp_terrain.FILM_LAND`. A world without a map: all 0.
**L3 Day and night.** Land colour x (0.55 + 0.45 x sqrt(max(0, sun . normal))), then x dim. Creatures and bonds are never darkened.
**L4 Forests.** Cover c is 0 to 1 (cover / 255). Land colour = mix(land, FOREST = (22, 70, 38), c x forest), before L3. forest is 0 to 1; 0 hides them. No forests in the world: nothing.
**L5 Colour of a creature.** colour "way": its way of life, exactly the class of `bp_terrain.ways` (ties too), in FILM_COLORS. colour "size": the number of creatures in its body
   (`body_stats.bodies`), in the four classes and colours of `bond_run` (alone, pair, 3 to 8, 9 or more). Sizes belong to the very step that is drawn, never to an older one.
**L6 Far.** When a ground square is less than 8 pixels wide on the screen, creatures are drawn as in the films: the square's colour becomes mix(ground, mean colour of its creatures, a), a =
   min(0.85, 0.75 x sqrt(n / 12)), n = living creatures on it. No bonds are drawn in this case.
**L7 Near.** From 8 pixels a square on: ground, then bonds, then one filled disc a creature at its place. Radius = clamp(0.16 x square width x (0.6 + 0.4 x e), 1, 20) pixels, e = 0 to 1 from
   log(1 + energy) between the 5th and 99th percentile of the living. The disc has a darker rim from radius 4 on. Where discs overlap, the higher slot wins, so the picture never flickers.
**L8 Bonds.** Every bond of the table is drawn exactly once, as a line from the one creature to the other, also when they sit on two faces of the cube. Colour (235, 235, 225). Width =
   clamp(square width x (0.03 + 0.09 x v), 1, 8) pixels; v = the smaller valve gene of the two / 65535, and v = 0 while sharing is off (`world.bond_shut`).
   - net: when the two are on different faces, each draws its half: a line from itself towards the other, cut off at the edge of its own face.
   - map: when the line would run around the world, it is drawn off both edges instead, never across the picture.
   - sphere: a creature on the far side is not drawn; a bond is drawn when both ends are on the near side.
   `painter.bonds_drawn` = how many bonds the last picture drew (0 in the far case); each bond counts once, also when it was drawn in two halves. In net and map without a window it is the number of bonds in the table.
**L9 No bonds, no genes, no forest, no map.** A world without them is drawn without them. Bonds with genes off cannot happen.
**L10 Speed.** No read-back of the whole world for colour "way". Colour "size" may read the bond table once a picture.
**L11 The viewer.** `v.look` is "world" or "data"; "world" at the start on GPU worlds; CPU worlds have only "data". Key `w` switches it. `v.colour` is "way" or "size", key `x`. `v.forest` 0 to 1, a slider
   "Forests" at the right end of the legend, shown only when the world has forests and the world look is on; the View menu has all three. The status line names the look. The legend under the picture shows
   the names and colours that are on the picture now, and "bond: wide = more sharing" when bonds are on. Each look keeps its own ground brightness (world 1, data 0.5 at the start). The graphs do not change. Self-checks of the data look run with v.look = "data".
**L12 The sphere turns while zoomed.** Dragging the sphere always turns it, 0.3 degrees a pixel divided by the zoom; it never pans. Net and map pan as before.
