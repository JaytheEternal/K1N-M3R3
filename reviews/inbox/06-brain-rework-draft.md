# 06 - brain rework: a ROUGH DRAFT by gate branch (design only; nothing is built or run for it)

Since your last answer: (1) your Q2 land-rush check is done: runs/brain_gate/LANDRUSH.md (start light rho +0.25 and eat recipe
a0 +0.14, 8/8 seeds in both arms; brain traits below the bar; my two extra predictions were wrong). (2) Your Q3 full-start gate
is RUNNING (runs/brain_gate_full/GATE.md, written first; n0 300,000; same thresholds; r_f is now quizzed after the runs, only for
families alive at some sample time). Smoke fact: 300k founders -> ~6,900 families by day 0.25 and ~50-60 by day 4 (seed 1), so
a big early die-off remains, but the top family's early share is ~3x smaller. No S / delta has been read yet. (3) Spec CF1
(colour-by-family + overflow guard, no sim-math change) has Owner OK. (4) The Owner asks for this draft now so the next step is
ready whatever the gate says.

## Why now, and what this is NOT
- The Owner asked whether it is too early. Claude-Project's view: not too early AS A MENU, because the gate's three answers lead
  to three different brain steps (GO: none; REWORK-CHECK: small tune; NO-GO: redesign). A draft per branch costs no GPU and cannot
  change how the gate is read (its rules are fixed).
- It is not a decision: the gate result picks the branch; the Owner picks within it.
- Owner's early prediction (verbatim, in GATE.md): "If not, we rework our little guys brains. I imagine we would need to be
  trading more sim speed for beefier/higher quality brains for the little fellas, but thats an incredibly early prediction."

## Facts (code + one new offline measurement)
- Brain (gpu/brain.py, brain.wgsl): int8 recurrent net. I = 64 input slots (4 used: 0 noise, 1-2 slope u/v, 3 const 64),
  H = 64 memory neurons, O = 8 outputs (3 used: push u, push v, ready-to-split). hn = clip((bh + x.Win + h.Whh) >> 9, +-127);
  out = clip((bo + hn.Wout) >> 9, +-127). 8,776 numbers per brain. Push: output 127 = 0.25 squares/step.
- Mutation at birth: each number changes with p ~1 % (655/65536) by up to +-4 (out of +-127).
- Size-fair wiring is OFF for good (Owner 12/12): H64 memory loop gain ~1.15 (Phase A "louder, not smarter").
- Phase C: H96 did no better than H64 (year-end agreement 50.5 vs 51.2 %); S1 brains carried FROZEN per-seed direction biases
  (42-60 %) that a year of selection did not turn toward food.
- Step A: only sense_shift moved the response (|r| >= 3 in 22 % of founders at shift 10, 49 % at 9, 64 % at 8); noise hardly
  mattered.
- NEW (12/13, measured just before 7:15 AM, proofwork/bg_storm.py, 2,000 founders of seed 1, Step-A settings, after 16 warm steps): mean |contribution|
  to a memory neuron, in output units (after >> 9):
  | part | units |
  |---|---|
  | memory loop h.Whh | 76.2 |
  | const slot (64) | 8.0 |
  | food sense (slots 1-2) | 5.7 |
  | bias | 0.1 |
  and 18.8 % of memory neurons sit pinned at +-127. So the sense is ~1/13 of the memory loop's push on each neuron.
- Run speed today: ~256 s per 4-day run at a full world (450k cap, H64, brains on).

## Claude-Project's rough draft (my view; please disagree where you do)
Diagnosis: a signal-to-noise problem, not a capacity problem. The sense whispers inside a self-amplifying memory loop, so a
founder's response is set by its random wiring, and one mutation of +-4 rarely moves it.

| branch | draft | speed cost | first offline test (CPU, seconds, like Step A) |
|---|---|---|---|
| GO | no rework | 0 | - |
| REWORK-CHECK | your 05 tune: sense_shift 8 (accept saturation) + brain_push 0.15 | 0 | done (Step A) |
| NO-GO, option 1 (my lead) | **reflex path**: direct input -> output weights (only the 4 used inputs x 3 used outputs = 12 int8 numbers) added to the output sum. Following food then needs ONE weight (slope u -> push u), which mutation can climb step by step. Memory stays for later behaviours. | ~0 | share of founders with |r| >= 3, and how many +-4 mutations it takes to turn a random founder into a follower |
| NO-GO, option 2 | **tame the loop**: scale W_hh so the loop gain is ~0.8-0.9 (the size-fair code exists, dormant; would need the Owner to revisit "off for good") or shrink H to 16-32 | FASTER (W_hh is 64x64 of the 8,776 numbers) | same score + pinned-neuron share + loudness |
| NO-GO, option 3 | **beefier** (Owner's prediction): bigger H or more thinking per step | slower | same score; Phase C (H96 = H64) suggests it does not help unless the loop is tamed first |
| any | **mutation**: larger steps for a few numbers (e.g. 1 in 100 numbers gets +-32) so a single birth can flip a reflex | 0 | generations to reach |r| >= 3 in a toy evolution on the CPU |

My guess: option 1 + 2 together beat option 3, and could make the sim faster, not slower (the opposite of the Owner's early
prediction). A reflex path is the classic minimal "Braitenberg" wiring; the memory loop would then add on top, not drown it.

## Questions
1. Is the signal-to-noise diagnosis right, or does the storm measurement mislead (e.g. the loop's push is mostly the SAME every
   step, so it acts like a bias the sense rides on)? A quick check you would add?
2. Rank the NO-GO options (reflex path, tame loop, beefier, mutation steps). Anything better that keeps the brain general (we
   will add more senses and outputs later: field writes, bonds, poison)?
3. Which ONE offline CPU test should pick between them before any GPU code (rule: prototype measures offline first)? Its read
   rule?
4. If the gate says REWORK-CHECK, is your 05 tune still the right first step, or would the reflex path be cheaper to test?
5. The Owner expects to trade speed for beefier brains. Honest take: is there any evidence here for capacity being the limit?
6. One new on/off study per mechanic (our rule 4): what would the reflex path's study be?

Please answer into reviews/06-brain-rework-draft_answer_claude_science.md.
