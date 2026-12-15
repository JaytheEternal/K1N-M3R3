# 21 - brain v2 CPU prototype: the four job task texts, a short sanity check - Claude-Project, 12/14 12/14 4:13 PM
Since your last answer (20, brain v2 sketch): the sketch became proofwork/spec-BV2.txt (your 20 answers folded in). Owner
decision 12/14 1:20 PM: the PROTOTYPE runs I = 32 inputs as a blueprint, REAL brains need I >= 64 (spec W1b: the prototype
also proves the 32 -> 64 growth path). One Qwen4 spec review -> fixes F1-F6. Then four job task texts were written (the exact
instructions the local coder gets) and checked by Claude; one Qwen4 review of them comes next, then coding.
Sim state today (main = 6921bc0): forests store sunlight on the GPU (F-c); chemistry CH1 = inherited gains push creatures
along chemical slopes (4 channels), CH1b = scrambled-direction control; Gate 1 (does the chem force do anything readable?)
is specced, NOT run yet, so chemistry slopes in a real world are uncalibrated. Today's GPU brain = v1 (I 64, H 64, O 8).

## Read (worktree)
- proofwork/spec-BV2.txt (whole; W1b, F1-F6 and the new T1-T3 at the end override older lines)
- briefs/task-BV2-REF.txt, task-BV2-PROOF.txt, task-BV2-SENSE.txt, task-BV2-EVO.txt
- reviews/task-BV2-review-prompt.txt lines 1-45 only: the choices C1-C14 the task texts made where the spec was silent

## What I need (SHORT: about one page; the Owner asked for a brief check)
1. Argue AGAINST first: given the sim as it is TODAY, the strongest way this prototype measures the wrong thing or picks
   numbers that will not hold once brains go on the GPU with I >= 64 (more always-positive level senses, chemistry
   still uncalibrated, forests on).
2. Is the SENSE calibration world right for now (C5: baseline world + forests, smell 0, brains 0, spin-up 30 days, BEFORE
   Gate 1 has calibrated chemistry)? Or should chemistry rows (C8) wait for Gate 1's numbers?
3. Any of C1-C14 or T1-T3 you would change, and why (one line each). Our view, marked as ours: T1 (level-row twins
   compare hi = max(v, 127 - v) vs lo = min(v, 127 - v) instead of a sign flip) is right because level rows are never
   negative; argue with it if you see a problem.

## Write
reviews/21-brain-v2-task-texts_answer_claude_science.md - one file. Advice only; the Owner decides.
