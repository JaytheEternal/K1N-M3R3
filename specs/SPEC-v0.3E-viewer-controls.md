# SPEC v0.3E: viewer controls -- NEW WORLD panel (+ the GPU memory fix it needs)  -- DRAFT 12/9 11:23 PM, APPROVED by Owner 12/9 11:28 PM: D1-D5 as recommended + D6 menu bar (Owner idea)
Owner principle (12/9): the viewer IS the sim for users, the Owner and Claude -> it needs full control of the sim.
Owner order (12/9 ~11:15 PM): viewer controls first (with the memory fix), then v0.4 save/load + rewind.

## Measured facts (Claude, scratch scripts on the real GpuGlobe; N=128 F=4 cap 450k sun 6000; Qwen4 loaded)
- 'Leak' is NOT permanent: replacing worlds without help -> out of GPU memory at world 119; the same with
  `del old; gc.collect()` after each -> 150 worlds OK (74 s); one shared device -> 150 OK (63 s). Cause: each world +
  its painter sit in Python reference loops that only the cyclic garbage collector frees. FIX = drop every reference
  to the old world AND painter, then gc.collect(), BEFORE building the new one.
- Hardware: cap 16,000,000 builds fine on the RX 7800 XT even with Qwen4 loaded (2.7 s; parts = 18 rows x 4 B =
  72 B per creature -> 1.15 GB). The only hard limit today is the sim's own check `assert 1 <= capacity <= 16000000`
  (world_cpu.py:77, answer-key file, frozen tests) -> not touched here; raising it later = its own job.
- Sun is baked into a fixed integer gain (sun_K) when a world is built -> changing the sun means a new world (D4).

## Decisions for the Owner (Claude's recommendation first)
D1 Key `n` (free) opens a small 'New world' panel: world size N, start creatures, cap, sun, seed, pre-filled with
   the current values (seed +1). Buttons Create / Cancel. Create with nothing changed = restart.
D2 The new world starts PAUSED at step 0 (as V3F); graphs and counters cleared; view (net/map/sphere) kept, zoom reset.
D3 No made-up maximums: only nonsense is refused (N >= 2, start >= 1, cap >= start and <= 16,000,000, sun >= 0).
   The panel shows the GPU memory estimate (cap x 72 B + ground). If building fails anyway, the OLD world keeps
   running and the panel shows the error.
D4 Changing the sun WITHOUT a new world: not in this job (needs a shader-side change). Later if wanted.
D5 F (number of ground channels / gene count) stays 4 in the panel (changing it changes the creature genome).

D6 (OWNER IDEA 12/9 11:28 PM, approved): keep every key, AND add a normal Windows-style MENU BAR whose items mirror the keys,
   with clickable CHECKBOXES / radio choices, for users less at home with keyboards (accessibility). Plan:
   File: New world... (n) | Save picture (p) | Quit (q)
   Sim: [x] Paused (SPACE) | Faster (+) | Slower (-) | One step (s) | Speed: radio list of all 12 levels (1/s .. x64)
   View: radio Net / Map / Sphere (v) | [x] Creature symbols (c) | [x] Graphs (g) | [x] Auto-rotate (r) |
         [x] Relative hue (h) | Ground brightness: radio 1 / 0.5 / 0.25 (d) | Reset zoom (0)
   Help: Keys and symbols... (shows the key list + symbol legend)
   Each item shows its key as accelerator text. Checkboxes/radios STAY IN SYNC when keys are used (tk variables
   refreshed from the viewer state in the GUI loop). Menu and key call the SAME method (one code path).

## Jobs (viewer.py only; Qwen4, quoted edits; worker brief gives the full worktree path)
V3G1 REBUILD PATH: Viewer.request_new_world(params) stores the request; the WORKER thread (the only thread that
   touches the world) does it at the top of its loop: old world + painter references dropped, gc.collect(), new
   GpuGlobe + GpuPainter built, counters/HISTORY/SAMPLES reset, paused. On error: keep the old world, store the
   message. Headless check: 3 rebuilds (one with a bad value) -> new params in effect, step 0, paused, old world
   kept after the bad one.
V3G2 PANEL: key `n` -> tkinter Toplevel with the 5 fields + memory estimate + Create/Cancel; status line shows
   'N=.. sun=.. cap=..'. Help line lists `n new world`.
V3G3 MENU BAR (D6): build the menus above; every menu action calls the same Viewer method as its key. Headless check:
   build the menu without showing the window (root withdrawn), invoke each item programmatically, compare viewer state
   with the same key's effect; check every checkbox variable matches the state after key presses.
Proof (Claude): stress 150 rebuilds through the real rebuild path at N=128 cap 450k with Qwen4 loaded (~75 s).
150 is chosen so the proof CAN fail: plain replacement dies at world 119 (measured). + headless gpu/cpu + Owner live test.
