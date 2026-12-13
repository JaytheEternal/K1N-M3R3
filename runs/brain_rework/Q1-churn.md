# Q1 churn check (Claude Science 06 Q1) - offline CPU, today's brain, Step-A settings, 2,000 founders of seed 1
Written 12/13 7:18 AM, BEFORE running proofwork/bg_q1.py. Gate batch running; no S / delta seen. Cost: seconds of CPU.

## Measures (Claude Science 06 Q1)
- C (consistency) per founder = |mean r| / sd(r over its 24 twin trials). Also per axis (12 trials each) and per unit of sense
  (each trial's r divided by its sense value s), because trials draw different slope sizes.
- Loop push split: per neuron, |mean over steps of h.Whh| vs its step-to-step sd (24 steps after 16 warm).
- Pinned persistence: of neurons pinned (+-127) at step 16, the share still pinned at every step to step 39.

## Read rule (Claude Science's, adopted)
- C high (median >= 2) and pinning the main loss -> a reflex path or sense gain suffices.
- C low (median < 1) -> the loop must be calmed too (leaky memory or taming), with or without the reflex.
- 1 <= median C < 2: report as mixed; both fixes go into the evolvability test.

## Predictions
- Claude-Project: C LOW (median < 1): at loop gain ~1.15 the push is mostly churn (step sd > |mean|), and most pinned neurons are
  NOT permanently pinned (they flip). So: calm the loop AND add a reflex.
- Claude Science: no number given.

## What it changes
Which designs enter the evolvability test (06 Q3) first. Nothing is built from this alone.

## Result (12/13 7:18 AM, python -B proofwork/bg_q1.py, seed 1, 2,000 founders)
- C median **0.47** (p25 0.25, p75 0.68); 95.5 % of founders below 1, 0.1 % at >= 2. Per axis: u 0.80, v 0.76 (so mixing the two
  axes is not the cause). Per unit of sense: 0.54.
- Loop push: step-to-step sd **71.5** units vs |step mean| 37.2; churn dominates in 78.9 % of neurons.
- Pinning: 16.4 % pinned at step 16, but only 6.1 % of those stay pinned for all 24 steps: they FLIP, not die.
- **Read: C LOW -> the loop must be calmed too** (leaky memory or taming), with or without a reflex. Claude-Project's prediction held.
  A founder's response is mostly step-to-step churn, not a stable trait, which is why selection had little to grab.

## Correction (12/13 7:38 AM, after runs/brain_rework/EVOLVABILITY.md)
"A founder's response is mostly step-to-step churn, not a stable trait" overstates it: per STEP the response is mostly churn,
but the 24-trial MEAN is strongly inherited (one birth moves it by 0.11 units vs a founder spread of 2.53). The read "the loop
must be calmed" still follows the pre-registered rule; whether calming is NEEDED for selection is now an open question.
