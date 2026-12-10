# SPEC v0.4 -- save / load + rewind

STATUS: DRAFT (Claude, 12/10 ~12:30 AM, AFK work). Waiting for the Owner's decisions D1-D6. Nothing is built.

## Why
Owner principle (12/9): the viewer IS the sim for users, the Owner and Claude, so we need full control. Saving a
world lets us keep an interesting run, share it, and come back to it. Rewind lets us go back and watch a moment
again (for example a swarm swallowing a green patch).

## What the world is made of (measured from the code, 12/10)
A world is fully described by 4 things:

| Part | Where | Owner size (N=128, cap 450k) |
|---|---|---|
| settings (GlobeParams) | `world.p` | tiny |
| step number | `world.t` | tiny |
| creatures table (18 rows x cap) | `get_parts()` / `set_parts()` | 32 MB raw, mostly empty slots (compresses well) |
| ground fields (F x 6 N^2) | `get_field()` / `set_field()` | about 1.6 MB |

There is NO hidden random state: every step's randomness is computed from (seed, step number). So a loaded world
continues EXACTLY as the original would have, bit for bit. That is the main proof (below).
Note: GPU and CPU worlds are twins (same answers), so a save from one should load into the other.

## Decisions for the Owner

**D1 File format.** Recommend ONE file per save: `.kin` (really a compressed numpy archive) holding settings
(as text), step number, creatures, ground, AND the viewer's graph history so the graphs come back too.
Alternatives: a folder of files (easier to inspect, messier to share).

**D2 Where and how.** Recommend a `saves/` folder next to `snapshots/`. Keys: **Ctrl+S** save, **Ctrl+O** load
(both show the normal Windows save/open window, starting in `saves/`), and the same items in the File menu
(accessibility rule from v0.3E D6). Default file name: `world_N128_seed1_step5234.kin`.
A loaded world starts PAUSED (same rule as a new world).

**D3 Rewind: how far back.** The viewer keeps automatic in-memory snapshots while the sim runs.
Recommend: one every **100 steps**, keep the last **20** (= 2,000 steps back). Memory at Owner size:
about 34 MB each, about 700 MB for 20. Both numbers adjustable later (standing rule: bigger if the hardware allows).
Alternative: snapshots by time (every N seconds) instead of steps.

**D4 Rewind: controls.** Recommend key **b** = back one snapshot (press again to go further back), plus
Sim menu -> "Rewind 100 steps". Rewinding PAUSES the sim. Show "rewound to step X" in the status line.
Optional extra: a slider over the snapshots (later; more work).

**D5 What happens after a rewind.** Because the sim is exact, pressing play after a rewind replays the SAME future
(same seed). Recommend: keep that (it is a true "watch it again"). Snapshots newer than the rewind point are
dropped when the sim moves on. A different future needs a different seed (New world) -- or, later, a
"change something" feature.

**D6 Graphs on rewind.** Recommend: the graph history is cut back to the rewind step (graphs match the picture).

## Jobs (after approval; local team builds, Claude proves)
- **V4A save/load core** (new file `gpu/savegame.py`): `save(world, path, history)` and
  `load(path, kind) -> (world, history)`. Load builds a world from the saved settings, calls reset(), then
  set_field / set_parts and sets the step number.
- **V4B viewer hooks**: Ctrl+S / Ctrl+O + File menu items; load goes through the V3G1 rebuild path idea
  (worker thread only, old world kept on error).
- **V4C rewind**: snapshot ring in the worker thread (only it touches the world), key b + Sim menu item.

## Proofs (must be able to fail)
1. **Exact continue**: run 300 steps, save at step 150, load into a NEW world, run it 150 steps: the creatures
   table and ground must equal the uninterrupted run's EXACTLY (GPU and CPU). A load that forgot the step number
   or a field would fail this.
2. **Cross load**: GPU save -> CPU load (and back) continues identically.
3. **Rewind**: rewind 100 steps, play 100: same state as before the rewind (exact).
4. **Bad file**: a damaged or wrong file is refused with a message; the old world keeps running.
5. Headless gpu/cpu + --menutest still OK; Owner live test.
