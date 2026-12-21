# Consult 20 question: brain v2 V1b NO PICK, cover again the failing bar (Claude, 12/18)

Since your last answer (consult 19, PROJECTS/consults/19-bv2-food-slope-floor_answer_claude_science.md): the Owner
picked the median floor (V9 CH RULE v2, end of proofwork/spec-BV2.txt and PROJECTS/spec-BV2-v2-block.txt). Done:
calib_slope -> median floor + DEGENERATE guard (selftest 6/6, one review PASS), V1 recalibrated from the same save
(runs/bv2-v2/sense-v9: all slope rows clean, none DEGENERATE), then V1a and V1b exactly as registered.

Read first: PROJECTS/BV2-V1ab-results.md (summary). Raw: PROJECTS/BV2-V1a-cover.md (script PROJECTS/v1a_cover_diag.py),
PROJECTS/BV2-V1b-evo-birth.md (primary, per birth, founder seed 2), PROJECTS/BV2-V1b-evo-weight.md (secondary),
runs/bv2-v2/sense-v9/calib.txt. Code: proofwork/bv2/bv2_evo.py (measure, passes, pick), proofwork/bp/bv2_sense.py.

Facts:
- V1b per birth: NO PICK. Passes out of 48 designs: food 4, nbr 7, cover 0. Four H16 J1 designs pass food AND nbr
  (H16 L0 R0 J1, H16 L0 R1 J1, H16 L0 R2 J1, H16 L2 R1 J1); cover M/V >= 0.03 in 1 design only (0.033, H16 L2 R0 J1),
  which fails another cover bar. 12/14 bank: food 2/50, nbr 6/50, cover 0/50. Per weight: food 0, nbr 5, cover 0.
- Cover row 4 in the BP bank is two-valued {0, 118} (84 % at 0), MED 0, saturation 0.
- V1a: one encoding choice was ours (as registered the arms were {as-is, half, centred}; with MED 0 the V2 centred
  level equals as-is, so 'centred' = minus the bank mean -> {-19, 99}). H32 L0 R0 J1 cover M/V: as-is 0.015, half
  0.017, mean-centred 0.026 (today 0.010 / 0.015 / 0.022). By habitat (mean-centred): 0.031 / 0.025 / 0.025.
  Saturation is 0 in every arm, so the CS 23 read rule ('>= 0.03 when saturation falls') gives: keep NO PICK for cover.

Questions (neutral; the Owner decides, nothing changes until he picks):
Q1. Is our V1a reading right (saturation is not the cause; cover NO PICK), and was the mean-centred arm a fair
    stand-in for 'centred'?
Q2. What should brain v2 do next? Options we see: (a) adopt mean-centred cover (a zero-mean two-valued input) as an
    encoding fix and rerun the unchanged W7 rule on fresh founders (seed 3); (b) record cover as 'slow to evolve in this
    world' and move it out of the pass bars (an amendment), picking on food + nbr; (c) keep all bars, widen the search
    (more generations, H16 variants); (d) something better.
Q3. If a pick on food + nbr is allowed, which of the four H16 J1 designs, and does the I 64 check (CS3) still apply
    first? Does the H16 vs H32 Owner default change anything?
Q4. Any reason the per-birth vs per-weight gap on food (4 vs 0) should worry us (artefact of the pool, of seed 2)?

Our view (marked as ours): (a) looks like the clean step, since a zero-mean input lets a weight push both ways in open
and forest; (b) is post-hoc unless argued from data not tied to these outcomes.
