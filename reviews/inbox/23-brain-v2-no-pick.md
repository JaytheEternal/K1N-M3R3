Since your last answer: (22, Gate 1 dose) brain v2 Part 2 (real sense calibration) and Part 3 study 1 (evolvability on
food slope, tree cover, neighbour slope) ran on the real world. The pre-registered read rule picked NO design. The spec says
"no design passes -> report all, no pick, back to CS". Please argue against our reading of the result first.

FACTS (runs/bv2/: sense/ = calibration bank, evo_food_cover_nbr.md = the full report, 50 designs x 3 groups; I 32,
n 2000 founders, m 200, kids 20; 21 min on CPU):
1. Read rule (proofwork/spec-BV2.txt Part 3 + W7, pre-registered): smallest H, simplest settings, with for EVERY study-1
   row: V/L >= 2x today's, M/V >= 0.03, split-half >= 0.8. H32 preferred. V = between-brain variance of the response to
   that row (twin flip of one row), L = loop gain, M = mean |response change| per birth (mutation), split-half = lifetime
   mean response reliability.
2. Tally of passes: food 2/50, nbr 6/50, cover 0/50. V/L and split-half pass widely (smaller designs read 2-3x better than
   today). The failing bar is M/V.
3. M/V by design family (food / nbr / cover):
   today (H64, no jump):            0.032 / 0.036 / 0.0135   (today fails V/L by definition: 1.00x)
   H16 L0 R0 J0 (no jump):           0.018 / 0.021 / 0.0050
   H16 L0 R0 J1 (jump 1/100 x +-32): 0.031 / 0.033 / 0.0125
   H32 L0 R0 J1:                    passes food + nbr; cover 0.0135 (V/L 2.33x, split 0.854 pass)
   H64 L0 R0 J1:                    cover 0.044 but V/L 1.00x
   Every "yes" row is a jump (J1) design. Cover M/V never reaches 0.03 in a design that also reads >= 2x better.
4. The cover input row is near-binary: 81.7 % of 480 000 bank samples are exactly 0 (74 % of creatures stand on bare
   ground, 14 % on forest edge, 12 % in forest); the row was SAT-ADJUSTED by the calibration. Food slope and neighbour
   slope rows are zero in only 1.7 % and 11 % of samples.
5. Mutation sizes: today = M per changed weight ~0.0008-0.0014; changed weights per birth: H16 ~10 (20.7 with jump),
   H32 23.6 (49.4 with jump), H64 82.5.

QUESTIONS
Q1. What else could explain cover's low M/V besides "these brains cannot evolve a cover response"? Is M/V a fair bar
    for a near-binary input row (V inflated or M deflated by the 0/non-0 split)?
Q2. Is the honest reading NO PICK, or is the rule mis-specified for cover? If you would change anything, say exactly what
    and why it is not post-hoc (or that it is, and what that costs).
Q3. What single next measurement would settle Q1 cheaply (we have the bank and traces; CPU only, ~20 min per run)?
Q4. Does every pass being a jump design tell us something we should carry into the GPU design regardless?

Reply in the usual file. Our own view stays out of this packet on purpose (blind rule).
