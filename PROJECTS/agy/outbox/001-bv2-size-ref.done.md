# 001 bv2-size-ref - DONE
BRANCH: agy/001-bv2-size-ref @ fd5d61d, pushed yes
CHANGED:
- bv2size/bv2_size_ref.py: new CPU answer key (`SizedBrains` at `HMAX=32`, `SIZE_SALTS`, `randomize`, `copy_mutate` with size step + V4 active-pool draws + active `bh` & `bo`, `think`), importing `V2Brains` and `brain` read-only from `Kinmere\proofwork\bv2`.
- bv2size/test_bv2_size_ref.py: new CPU selftest covering all 6 acceptance checks.
- bv2size/README.md: new 5-line overview and usage note.
CHECKS:
- python -B bv2size/test_bv2_size_ref.py -> PASS (`BV2 SIZE REF SELFTEST OK`, 6/6 checks passed in 20 s):
  1. ZERO = IDENTICAL at h0=16: PASS (h0=16 20 rounds x 512 slots byte-identical)
  2. ZERO = IDENTICAL at h0=32: PASS (h0=32 20 rounds x 512 slots byte-identical)
  3. GROW IS NEUTRAL: PASS (h16->20 64 steps out_same=True in_nonzero=True out_zero=True)
  4. SHRINK IS CLEAN: PASS (had_outgoing=True zeroed=True regrow_exact=True differ_old=True)
  5. BOUNDS AND RATES: PASS (grow_share=0.004248, shrink_share=0.003721 vs target=0.003906; hist={4: 7, 8: 27, 12: 104, 16: 164, 20: 92, 24: 67, 28: 38, 32: 13}; draws=56 for h=4..32; pool_size(64,h)=480, 848, 1248, 1680, 2144, 2640, 3168, 3728)
  6. OLD KEY UNCHANGED: PASS (exit=0 line=BV2 REF SELFTEST OK)
GPU USED: 0 min, none booked (CPU-only).
NOTES:
- Read-only `Kinmere\proofwork\bv2\` sits outside the sandboxed workspace, so running `bv2size/test_bv2_size_ref.py` required running outside the sandbox (`python -B`).
- Background inbox watcher (`tools/agy/watch_inbox.py --new-only`) is active for new briefs.
