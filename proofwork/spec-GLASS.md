# Spec GLASS: the glassy creatures (viewer step 7, design)

Jay chose the look on 12/25: soft joins with a clear glass skin, a glow inside, on dark ground (PROJECTS/bob-trial/glass-pair.png). This is how that picture becomes something that follows the data while the world runs. Watching never changes the world.

**The idea.** Finished pictures of creatures cannot follow the data: a creature has none to six bonds, each in its own direction and width, and all of that changes. So the outline is computed live and only the inside comes from Bob.

- **G1 Outline, live.** For each pixel near a creature: the distance to its body, blended softly with the distance to each of its bond arms (a smooth minimum). Skin, inner line and glow are functions of that one distance, so body and arm flow into each other and there is no seam to hide.
- **G2 Bond sockets.** An arm leaves the body where the line to the partner crosses the outline; there the body widens into it. Each partner draws its own half up to the middle, and both halves have the same width there. No bond, no arm: a creature without bonds is a plain drop. The loose arms in Bob's trial picture are left out, because on screen an arm means one real bond.
- **G3 Inside, live.** One soft, see-through nucleus with the outline of the solid of spec QUALITY Q6 (Jay's choice, 12/27), so the shapes a viewer has learned stay the only key.
- **G4 What is data.**

| Seen | Means |
|---|---|
| Colour, shape of the core | way of life |
| Size of the body | energy |
| Arm | one real bond |
| Width of the arm | how far both valves are open; thin when sharing is off |
| Violet threads from the core | brain size, one thread for every 4 units; a world without brains has none; in the study world nearly all have 16, so four; where sizes can change, a creature that has not thought yet shows none |
| Gold flecks along one side | this creature nearly starved and recovered while the viewer was watching (G9) |
| Bubbles, reflections, wobble and long side of the skin | decoration (the long side lies along the way it moves, but has no front, so nothing is claimed); the help page says so |

- **G9 Gold.** The painter keeps notes of its own, two numbers a creature, and never writes to the world. Below 3 % of the energy needed to split: nearly starved. Seen climbing after that and back at 25 %: gold for one day, fading over the last third. Another creature in the slot (other genes), a death, or a world that went back in time wipes the note. From nearly nothing to plenty between two pictures gives no gold: that is what a newborn in the slot looks like. Limits: only what happened while the Quality look was on the screen counts, and a new window starts without gold. Harm by waste is not used: in the study world waste is harmless.
- **G10 See-through.** Every pixel knows the creature on top and the one below it; the second shows through the first. A third is not drawn.
- **G5 From solid to glass.** Starts when a square is about 130 pixels wide and is complete at about 200. In between the solid shrinks into the core while the skin fades in around it. Place, size and colour stay, so nothing jumps.
- **G6 Zoom.** The closest zoom is 0.6 times the side of the world in squares, and at least 16: then about five squares fill the height of the picture, whatever the size of the world. Sizes of bodies follow energy only, not today's crowding, because creatures may get more room later.
- **G7 Cost.** Only creatures in the window are drawn, a few hundred at this zoom. A list of the creatures in the picture is made first; each gets 32 invocations that share its rows. Goal: at most 25 ms a picture on the developer's card. If it is missed, the skin loses its reflections first.
- **G8 Order of work.** (1) Outline and sockets live, with a plain core. (2) One crowded spot at five zooms, shown to Jay. (3) Jay picked the soft nucleus; Bob's inner layers are not needed. (4) Tests: a creature with n bonds has n arms; same picture twice; the world is unchanged; no jump between the zooms of G5.
