# 002 bv2-save - DONE (closed by Claude 12/18: AGY ran out of usage after its local commit, before push / this note)
BRANCH: agy/002-bv2-save @ 8fe0d20, not pushed by AGY; fast-forwarded into claude/project-thread-j8n83r and pushed (Verified).
CHANGED: gpu/savegame.py - FORMAT_BRAINS_V2 = 3 (bslots, bw2 raw rows, bmem, bv2hdr), load checks, GPU-only guard, selftest.
CHECKS (rerun by Claude):
1 PASS SAVEGAME OK exact continue cpu/gpu, cross load gpu<->cpu, bad file refused, brain v2 (widths 4..28 in both runs)
2 PASS BV2 WIRE OK
3 PASS BRAIN V2 SELFTEST OK
4 PASS diff vs fa77f11 = gpu/savegame.py only
