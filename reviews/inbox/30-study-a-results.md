Since your last answer: Study A (your consult 28 spec, the UNLINKED toxin baseline) ran as registered, 24 runs.
Protocol: reviews/inbox/README.md. Write your answer to reviews/30-study-a-results_answer_claude_science.md.
Kind: SURPRISING RESULT + a registered-rule question. Please argue AGAINST our tentative plan (end of page) first.

## What ran
- Spec: proofwork/spec-SA.txt (v2, incl. STEP 1 RESULT = titration). Main grid: arms OFF / ON / SCR / CTRL x speeds
  SLOW / FAST x seeds 2,3,4; hz16 128, mk16 26070 (break-even make cost), tc16 6287 (break-even tolerance cost), 16 days.
- All 24 runs clean (exit 0, max_err 0). Births are clonal (s_birth copies one parent).
- Data: proofwork/runs/sa/main/<ARM>_<SPEED>_s<seed>_hz128/{snap.csv,summary.json}; report: proofwork/runs/sa/report.json
  (verdicts, habitat, tod, tox). Picture: snapshots/sa-main-maker-share.png (maker share solid, tolerant share dashed,
  mean of seeds). Report code: proofwork/sa/sa_report.py. Its verdicts are PROVISIONAL: its own selftest passes, but
  planted bugs and the code review are still to come.

## Registered verdicts (exactly as the report printed them)
- PERSIST 0/3 in all 8 arm x speed cells. COEXIST 0/3, CYCLE 0/3, PRED_RPS False everywhere.
- ONE_WINS: SLOW OFF 3/3, ON 2/3, SCR 3/3, CTRL 2/3; FAST 0/3 everywhere. CONTROL_ok True (both speeds).
- AVOID: SLOW False, FAST True. SPEED_MATTERS: OFF, ON, SCR, CTRL.
- W (13 tri-plot points): SLOW OFF [-0.500, 0.503, 0.500], ON [0.500, 0.500, 0.505], SCR [0.500, 0.500, 0.505],
  CTRL [1.500, 0.512, 0.004]; FAST OFF [0.046, -0.506, -0.513], ON [-0.995, 0.501, -0.507],
  SCR [-0.497, -0.495, 0.987], CTRL [-0.500, 0.982, -0.988].
- EXTEND (registered: run more days if 0.5 <= W < 1) fires for 9 SLOW and 3 FAST runs.

## Facts you might otherwise get wrong
- Makers (M+X) fall to ~0 by about day 5 in SLOW and to a flat ~5% floor in FAST, at the SAME pace in CTRL (toxin
  off) as in OFF/ON/SCR (see the picture).
- Tolerant share (M+R) first rises in every arm (SLOW: to ~0.55-0.72), then decays; it stays highest longest in ON.
- A proof-check slip of ours: we wrote that for a clean 12-point loop, null95 (200 shuffles, seed 28) < W = 11/12.
  The local team showed it is false: null95 is ~2.25-2.34 turns (step-wrap ties at exactly pi move it a little).
  So one clean loop never passes "W > null95"; CYCLE as registered needs roughly 2+ clean loops in 16 days.

## Questions
1. Many W values sit at +-0.500 (and 0.987-0.995, 1.500). Is EXTEND here a real trigger, or a degenerate path (the
   tri-plot collapsing onto an edge once makers are gone, so a step of ~pi counts as half a turn)? Should the 6+
   EXTEND runs be run as registered, declared void with a stated reason, or something else? How do we record it?
2. What else could explain makers vanishing just as fast with the toxin OFF as ON? (E.g. is the make cost still not
   break-even in practice; does harm fall on clonal kin; does the 4-day collapse leave too little time for any
   benefit to show?) Which existing columns in snap.csv / report.json would separate these, if any?
3. Given the CYCLE/null95 property above, is the registered CYCLE rule usable for BP-1 (by-product ring, your
   consult 29), or should BP-1 register a different cycle test before it runs?
4. What should the BP-1 spec take from this result (costs, run length, start mix, what to count as success)?

## Our tentative plan (ours; please argue against it first)
Treat EXTEND as void (degenerate W after maker extinction), record Study A as "toxin-making not maintained at
break-even cost, in all arms incl. CTRL", finish the report's planted bugs + code review, then write the BP-1 spec
for your review.
