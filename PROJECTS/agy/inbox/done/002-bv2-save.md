# 002 bv2-save
TASK: Teach gpu/savegame.py to save and load BRAIN V2 worlds (GlobeParams brain_v2 = 1) so a loaded world continues
EXACTLY as the original would have. Today save() packs brains with brain.pack_rows (the v0.5 layout); a brain_v2 world
holds GpuBrainsV2 rows instead (gpu/brain_v2.py), so it needs its own format. Old formats 1 and 2 must load unchanged.

BASE: branch agy/002-bv2-save from origin/claude/project-thread-j8n83r at commit fa77f11 (it has gpu/brain_v2.py and
brain v2 wired into the world). `git fetch origin claude/project-thread-j8n83r` in your worktree, then branch from
FETCH_HEAD. Do not merge anything else into it.

SPEC: proofwork\spec-BV2.txt, block "BV2 v2", step (4)(a) "layout v2 + save version (I, H, O, R header ...)" and V5
(capacity). Read gpu/savegame.py whole, and in gpu/brain_v2.py: the constants at the top (I, HMAX, O, R), layout_v2(),
GpuBrainsV2.get_rows / load_rows / get_sizes. A brain v2 row is BW = layout_v2()["BW"] uint32 words and already holds
the creature's active width h in its OFF_H word, so the raw rows are the whole brain: no repacking is needed.

WHAT TO BUILD (gpu/savegame.py only):
1. FORMAT_BRAINS_V2 = 3 with a one-line comment "worlds with brain v2 (spec BV2 v2 (4)(a))".
2. save(): if p.brains and p.brain_v2: fmt 3; slots = the living slots ascending; W, HS = world.brains.get_rows(slots);
   assert |HS| <= 127 as today; write bslots (int32), bw2 = W (uint32, shape (n, BW)), bmem = HS as int8 (n, HMAX),
   and bv2hdr = int32 array [I, HMAX, O, R, BW] from brain_v2. Format 2 is written exactly as today for v1 brains.
3. load(): accept formats 1, 2, 3 (update the "reads formats" message to list all three). For format 3:
   - settings must have brains 1 and brain_v2 1, else ValueError "save file holds brain v2 rows but its settings ...".
   - bv2hdr must equal [I, HMAX, O, R, BW] of the running brain_v2, else ValueError naming both headers.
   - bslots must equal the living slots (as format 2 checks), bw2 shape (n, BW), bmem shape (n, HMAX).
   - a brain_v2 world saved as format 2, or a format 3 file with brain_v2 0, is refused with a plain ValueError.
   - kind "cpu" with brain_v2 1 raises ValueError "brain v2 worlds load on the GPU only" (CpuGlobe has no v2 brains).
   - then world.brains.load_rows(bslots, bw2, bmem.astype(np.int32)) at the same point format 2 loads today.
4. Add to _selftest (keep every existing check): a brain v2 round trip on the GPU with
   GlobeParams(N=16, F=4, n0=2000, capacity=8000, seed=3, sun_total=6000.0, brains=1, brain_v2=1, brain_h0=16,
   brain_grow16=6554, brain_bc16=4096) (so widths differ between creatures): run 60 steps, save, keep running the
   original 40 more steps; load the file and run the copy 40 steps; parts, field, and
   brains.get_rows(living slots) of both must be byte-identical, and the loaded widths (get_sizes) must not all be 16.
   Repeat once with brain_scramble=1. Then: a format 3 file with a wrong bv2hdr is refused; kind "cpu" is refused.
   Print one line per check. The last line stays "SAVEGAME OK ..." with "brain v2" added to its list.
   If GlobeParams refuses any of those settings, stop and write a .blocked.md with the assert text.

FILES ALLOWED: gpu/savegame.py. Nothing else (not brain_v2.py, not globe_gpu.py, not the viewer).

ACCEPTANCE (all GPU, book per README rule 4; about 5 minutes in total):
1. `cd gpu; python -B savegame.py` -> last line starts "SAVEGAME OK" and mentions brain v2.        (GPU)
2. `cd gpu; python -B test_bv2_wire.py` -> last line "BV2 WIRE OK" (savegame is not used there: proves nothing else
   moved).                                                                                             (GPU)
3. `cd gpu; python -B brain_v2.py --selftest` -> last line "BRAIN V2 SELFTEST OK".                    (GPU)
4. `git diff --stat FETCH_HEAD` shows only gpu/savegame.py.                                          (CPU)
Note: test_bv2_wire.py reads git history (git archive 7bbd982), so run it inside your worktree, not a copy.

GPU: yes, about 5 minutes. One job at a time; never while gpu-free.ps1 says BUSY.

OUT OF SCOPE: the viewer, bp_ladder.py, branch.npz files, guild labels, chemistry saves (still refused), any change to
how a world steps. Do not change formats 1 or 2. Any science question -> .blocked.md.
