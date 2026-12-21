# Consult 12: BP-RUN-D results and the D1 rule (Claude Science, 12/17)

Inputs: runs/bp-detect/*.csv and detect.json at commit 418a4b5, spec text as quoted in briefs/brief-BP-RUN-D.txt
(BP-1 v1.1 detect-first: D1, D2, sun-guild rule, D3). All numbers below were recomputed from the CSVs.
This is advice only. Nothing in the spec or code was changed.

## 1. What the runs show (the biology is clear)
- Every added guild invades fast and big. Day-1 growth (spec formula) is 0.43 to 0.93 for every guild;
  counts rise 2x (A g3) to 26x (A g1) by the end of day 2. Mutual invasion of B's sun guilds is symmetric (each ~50x).
- Invasion is over almost at once: every guild reaches 90% of its day-2 mean by the first CSV row (step 179, 0.04 day).
  Early per-capita growth is 6 to 32 per day. So "day 1" is already mostly the settled phase.
- Every invader stands far above its starved control on day 2: A g1 112,882 vs 11,603 (day-2 means);
  B g1 64,219 vs 11,705; A g2, A g3 and B g3 controls are 0.
- Day 2 is flat or slightly falling for everyone: day-2 mean vs day-1 mean is -2% to -8% (log), mutual-invasion runs
  too. That is overshoot then settling, not failure.

## 2. Why the coded D1 verdict is noise
- Day-2 endpoint growth is +0.1% to +7%, and B g3 is -0.3%. Row-to-row swings on day 2 have SD 2% to 5% (up to +-9%).
  B g3's "fail" and A g1's "fail" are both inside one row's noise.
- A g1 failed only because its starved control scored growth_2 = +0.195. That number is an artefact: day 2 of the
  control starts on a one-row dip (8,938 between 12,020 and 12,396). The control actually shrinks over day 2.
- Code vs spec: the spec says day d starts at the row where day d-1 ends, but 4300 is not a multiple of 179, so the
  day-1 end row (t+4296) is not inside the day-2 window; day 2 begins at t+4475. Every growth_d is therefore anchored
  on a single row, which makes it noisier than intended. (Not a validity issue; worth one line in the next code task.)

## 3. Two things the D1 rewording should not hide
- The 450,000-agent ceiling binds. Every INV and MI run (and B STV_3) hits n_alive = 450,000 at its first row. The
  initial boom is clipped by the buffer, not by the ecology. Runs are still valid (ledger 0), but any "rare-phase"
  rate (D1 day 1, D2 rare births) is measured partly against a hard cap. Ask whether births refused at the cap are
  counted anywhere; if not, D2's "rare" births per capita are understated, which works against D2, so D2's passes stand.
- g1's starved control is not starved. In A STV_1 the world is g1 alone and it still grows 4,367 -> ~12,000 and
  persists. So g1 has a food source besides its "writers". The D1 contrast with the control still works (10x gap),
  but g1 is not a strict dependent, and the web-B "two full webs" reading should say so.

## 4. How to word D1 (my recommendation)
The question D1 asks is "can g invade from rare, because of the web?" Measure it where it happens, and use the
control as the "because". Suggested v1.2 wording:

  D1 for an added guild g: PASS when
   (a) invasion: n_g at the end of day 1 of INV_g >= 2 x n_g at the start (at least doubles from 2%), AND
   (b) persistence: mean n_g over day 2 of INV_g >= 0.5 x mean n_g over day 1 (it does not crash after the boom), AND
   (c) web dependence: mean n_g over day 2 of INV_g >= 3 x mean n_g over day 2 of STV_g (or STV_g goes extinct).
  Use day means, not endpoints. Drop "growth_2 > 0".

Applied to these runs: figures are (day-1 end/start, day-2 mean/day-1 mean, day-2 INV/STV): A g1 PASS (25.3x, 0.98, 9.7x control), A g2 PASS (5.5x, 0.94,
control 0), A g3 PASS (2.02x, 0.92, control 0; this is the closest call on (a)), B g1 PASS (14.1x, 0.97, 5.5x
control), B g3 PASS (8.8x, 0.98, control 0). Sun guilds pass the same test on MI runs. The thresholds (2x, 0.5, 3x)
are my picks; choose them before looking further. This is option 1 from the BP-RUN thread with fixed margins, so it
cannot flip on noise. Result: D1 passes for all, D3 = "B" (full), subject to the g1 caveat above.

If you prefer the smallest change: keep the spec, but read growth_2 from day means and require growth_2 > -0.10
(a stated noise band). Same verdicts here, less informative.

Option 2 (keep B-shallow) rests on a -0.3% change inside +-5% noise; I would not record it as a result.

## 5. D2, briefly
rare > common for every guild, but "rare" (days 1-2) is already at equilibrium (point 1), so D2 is really comparing
early-settled vs late-settled births, under the agent cap. The direction is consistent, but it is weak evidence of
negative frequency dependence. A cleaner D2 later: births per capita in the first 3 rows vs days 3-4, with the
cap raised or births-at-cap counted.

## Decision for Jay (science choice, not made here)
1. Adopt the D1 v1.2 wording above -> D3 = B (full), note g1 is a facultative dependent.
2. Minimal fix (day means, -10% band) -> same verdicts.
3. Keep coded verdict -> D3 = B-shallow (not recommended).
Separately: whether the 450k cap needs raising before BP-RUN proper.
