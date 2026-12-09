# KIN-mere docket (ideas + plans in one place)
Started 2026-12-09 by Claude at the Owner's request. The Owner decides everything; this file only keeps track.
Status: DONE / NOW / NEXT / LATER / IDEA (not decided). "Owner OK" = the Owner approved the direction.
Sources folded in: HANDOFF-2026-12-06 (goals), PLAN-PROPOSAL-2026-12-07, COMPACT-SUMMARY decisions,
specs/IDEA-bonds-eating.md (B1-B9). Add new ideas at the bottom of their section with a date.

## 1. Version order (Owner OK)
| # | Step | Status |
|---|---|---|
| v0 | CPU reference sim: field + creatures + energy ledger | DONE |
| M3/M4 | Field and creatures on the GPU, bit-exact vs CPU | DONE (12/8) |
| v0.2 | THE GLOBE: cube-sphere world + planet sun (G1-G6, J1-J4) | DONE 12/9: GPU == CPU bit for bit; ~225k creatures at ~92 steps/s |
| v0.2b | Nature-map colours (reusable by the live viewer) | NOW |
| v0.3 | LIVE VIEWER + pause/speed controls | NEXT |
| v0.4 | Snapshots + rewind (save/load a world, roll back a bad tweak) | LATER |
| layers | brains -> bonds -> eating -> stealing (section 3) | LATER, one toggleable layer at a time |

## 2. Brains (Owner OK 12/9)
- i8 whole-number brains, ~10k numbers per creature (fits: ~4 GB at 400k creatures). Real brains come after the globe
  because senses depend on the world's geometry.
- IDEA: energy cost that grows with brain size, so complexity must earn its keep.

## 3. Multicellularity: bonds, eating, stealing (Owner OK as direction 12/9; specs/IDEA-bonds-eating.md)
Order: brains -> bonds B1-B7 -> eating B8 -> stealing B9. Option: test bonds BEFORE brains with plain genes.
- B1 bonds form at birth (parent-child); later toggle: touching creatures bond if "glue genes" match.
- B2 two-half energy pore per bond (both valves open, flows downhill; pumping uphill costs extra).
- B3 messages through bonds (2-4 numbers), so relatives can become different cell types.
- B4 senses per bond (partner energy, last net flow) so a body can notice a parasite.
- B5 let go (cut a parasite; a child leaves to start a new body).
- B6 body physics: bonds act like springs, up to 6 bonds per creature.
- B7 parasites are not banned: victims get the tools; metrics track net-taker bonds.
- B8 eating: "bite" + "armour"; bites are not 100% efficient (ledger stays exact).
- B9 stealing traits from prey (kleptoplasty, gene transfer to the next child, later brain-piece transplant).
- Pictures: each bonded group gets ONE shared colour (group id at snapshot time). Reserved in the colour module.

## 4. Richer environments (HANDOFF goal 2; one variable at a time, each must be SENSABLE)
- IDEA: walls/barriers (isolated regions -> populations diverge).
- IDEA: several resource types or patches (more ways to make a living); sunlight "flavours" per region.
- IDEA: movement-cost zones (thick/thin medium); terrain = read-only field channels (walls, viscosity, minerals).
- IDEA: hazard zones that drain energy.
- IDEA: change over time: seasons (the globe already has tilt + year), drifting hazards.

## 5. Other mechanics
- DONE: nutrient recycling (dead creatures leave detritus in channel 1).
- IDEA: heritable mutation rate; limited lifespan.
- Predation = B8 above.

## 6. Metrics (HANDOFF: build early)
- DONE: population, births, deaths, exact energy ledger every step.
- NEXT: number of distinct lineages, energy flow per channel, average bonded-group size (after bonds).

## 7. Pictures + viewer
- DONE: snap_globe.py (cube net + world map, contact sheets); first globe pictures 12/9.
- NOW: nature map (Owner chose option A 12/9): night/day shading, green food, brown detritus, blue chemicals,
  creatures as small dots (hue = diet genes so kin match, brightness = energy), legend. Colour code in a reusable
  module so the v0.3 live viewer uses the same look.
- LATER: colony colour per bonded group (section 3).

## 8. Speed + scale
- Measured 12/9 (G6): globe N=418 (1,048,344 squares), F=32: ~225k creatures at 91-93 steps/s, ledger error 0.
- Flat world 12/8: ~255k at 94-183 steps/s. Memory-bandwidth bound; adding the CPU would give <= ~10% (not worth it).

## 9. Open items + housekeeping
- Low: gc.sun_K divides by zero when no square gets light.
- Proposed (spec v0.2.5, Owner decides): guard test that GpuGlobe never wraps CpuGlobe.
- Picture defaults: raise --cap (population pinned at 20,000 in the first pictures).
- Cleanup candidates (ask first): gpu/globe_geom.CC1.py, gpu/world_cpu.CC1.py, gpu/snap_world.SNAP1.py.
- Open decisions: Flow-Lenia research (mass conservation, nice-to-have); public release later (clean history,
  README); final project name.
