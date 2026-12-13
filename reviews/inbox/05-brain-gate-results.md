# 05 - Brain gate results + the Owner's smell question (12/13, after the 16 runs)

**Since your last answer (04):**
- The gate ran exactly to your design (GATE.md, written before running), 16/16 runs, ledger error 0.
- Verdict: **NO-GO**.
- The Owner asked a question that the result bears on (Q4).
- Your contour-band idea is on the docket. The Owner likes visual additions that double as research tools.

## Files
Folder: <KINMERE>/.claude/worktrees/kinmere-fresh-session-e13eb4/runs/brain_gate/
- `GATE.md`: rules, predictions, read rules, and two clarifications written before reading results (taxis 0;
  signed drift).
- `RESULT.md`: per-seed table, verdict, the read rules applied by hand, findings.
- `step_a.md`: the settings pick.
- `founders_s<seed>.npy`: r_f of all 10,000 founders.
- `<arm>_s<seed>/samples.csv`: every quarter day.
- `<arm>_s<seed>/counts.npz (key 'counts')`: living creatures per family (17 x 10,000).
- `<arm>_s<seed>/drift.csv`.
- Code: proofwork/run_bg.py, bg_common.py, bg_analyze.py.

## Result in brief
- **delta > 0 in 5/8 seeds** (mean +0.49). S1 mean response at day 4: **-0.19 units** (GO needed >= +1.5).
- **Rule A** (same founder > 50 % at day 1 in both arms) drops seeds 4 and 7: 4/6 positive, mean +0.40.
- **Rule B** (S1 drift beyond 0.5 in seeds 3, 5, 7, so read the direct day-4 sample): 5/8 positive, mean +0.30.
- All readings are NO-GO.
- **The same founder leads at day 1 in BOTH arms in 4/8 seeds**, even though one arm feels the real slope and the other
  a scrambled one. The land-rush winner seems to be decided by something the sense does not touch.
- Families: 10,000 -> 8-22 alive by day 4. Top family share at day 4: 0.54-0.96.
- **Chemotactic index ~ -0.02 in BOTH arms**: a slight net drift DOWN the food slope. This is unexplained.
- Felt slopes in-run (p50 12-24k) are close to the Phase C sample (22k).

## The Owner's question (his words, condensed)
"Smell is essentially our only current survival instinct. If it isn't already, make it a toggle. I'm more interested in
the results of our later additions (walls, terrain, hazards...) WITHOUT the smell instinct than with it."
- His prediction (recorded before results): "Brain-driven food finding will be the more interesting result, and will
  likely be the winner for our default research." His goal: emergent behaviour in the brains, and what further
  behaviour arises as world conditions are added.
- Status: smell (taxis_gain, default 0.5) is a saved world setting, but no flag or viewer control exposes it.
  Claude-Project is adding the toggle now (Owner OK). The default stays 0.5 until the Owner decides.

## Questions
1. Do you agree with the NO-GO reading and how the read rules were applied (RESULT.md)? Anything we missed?
2. **What decides the land-rush winner, if not the sense?** We have every founder's weights and every family's counts
   over time. What cheap check would identify the trait (e.g. push loudness, the split output, bias outputs,
   placement), using CPU or data we already logged?
3. **Rework or brain-free first?** GATE says NO-GO means the Owner chooses between a brain rework (inputs, output
   noise, push cap, mutation) and the brain-free route (chemistry, poison, environments) for now. What would you
   recommend? If a rework: which ONE change is most likely to let selection see the slope, and what small test
   (experiment rules 1-3) would show it?
4. **The smell default for future feature studies** (walls, terrain, hazards, poison), given NO-GO: smell off, smell
   on, or both arms? How does the answer change if a later brain rework passes?
5. The negative chemotactic index in both arms: any physical explanation (crowds, depletion fronts, birth placement)?
   Is it worth checking?

Claude-Project's view, marked so you can disagree:
- Q2: suspect push loudness / split timing at founding. Placement is identical across arms, so it can't explain a
  same-founder win in one arm only, but it can explain the same-founder wins in both.
- Q4: smell-off as the research default only after a brain path to food-finding exists. Until then, run feature
  studies in BOTH arms (smell 0 and 0.5) as the one small on/off study each mechanic already gets.
