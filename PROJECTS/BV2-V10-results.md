# BV2 v2 - V10 (cover centred on the bank mean) - V1b rerun (12/18)

Bank: runs/bv2-v2/sense-v9-c19 = sense-v9 with row 4 = clip(cover - 19, -127, 127) (PROJECTS/v10_reencode.py; bank row 4
{0, 118} -> {-19, 99}, bank mean after 0.17). Rows 1-3, 5-19 byte-identical. Code unchanged: proofwork/bv2/bv2_evo.py,
UNCHANGED W7 read rule; its I64 CHECK re-runs the whole rule at I 64 (CS3, cover included). Founders seed 3, n 2000,
m 200, kids 20. Log PROJECTS/bv2-v10-run.log.

## Per birth (primary): PICK H16 L0 R0 J1 (I64 PASS)  -- PROJECTS/BV2-V10-evo-birth.md
| H16 L0 R0 J1 | M/V I 32 | M/V I 64 |
|---|---|---|
| food | pass | 0.0352 pass |
| nbr | pass | 0.0421 pass |
| cover (centred) | 0.0378 pass | 0.0332 pass |
Designs passing all three at I 32: H16 L0 R0 J1, H16 L0 R1 J1, H16 L2 R1 J1 (pick rule -> H16 L0 R0 J1).
No H32 design passes (H32 passes nbr only: L0 R1 J1, L2 R1 J1). Best H32 J1 cover M/V 0.026 (L0 R0).

## Per weight (secondary): NO PICK  -- PROJECTS/BV2-V10-evo-weight.md
Passing designs: nbr 6, food 0, cover 0. Same shape as seed 2 (food 0, nbr 5, cover 0). Reported only; per spec the
per-birth run stands.

## Against the prediction (V10, written before the run)
CS consult 20: H16 L0 R0 J1 passes food, nbr, centred cover at I 32 and the rule at I 64, and is picked; no H32 passes.
HELD on every clause. Flagged risk (centred cover at I 64 marginal, ~0.031) did not bite: 0.0332.
