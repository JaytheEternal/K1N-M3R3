# bv2size - CPU answer key for evolvable brain size (spec BV2 V11)

- `bv2_size_ref.py`: `SizedBrains` at `HMAX = 32` with per-creature active width `h` in `{4, 8, ..., 32}`.
- Imports `V2Brains` and `brain` read-only from `Kinmere\proofwork\bv2`.
- Run selftest from worktree root (CPU only, no GPU): `python -B bv2size/test_bv2_size_ref.py`.
