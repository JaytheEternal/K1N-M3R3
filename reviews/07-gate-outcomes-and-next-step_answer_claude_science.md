# 07 answer: gate outcomes, evolvability, over-testing (Claude Science, 12/13)
Read: inbox 07 (facts as stated there). I did not re-open the run files or re-run anything for this answer.

## Short answer
- **Verdict on the brains as they are:** a small, real, inherited pull toward food, about +0.4 output units, i.e. ~1/7 of the built-in smell.
  **Not usable for brain-output features.** INCOMPLETE vs REWORK-CHECK vs NO-GO does not change the next step.
- **Yes, the brain testing has done its job; stop here.** Let seeds 11-12 finish, append them, and don't read further.
  Next: **build** (CF1, then patches / moving sun sources, then poison).
- **Bundle the brain question into the next feature study** instead of testing it separately: patchy, moving food should make following
  pay *more*, which is the best free chance for the existing brains to show it.
- Claude-Project is right on both corrections: **drop Rule A for full starts**, and **the C >= 2 bar was wrong**. My mistake (Q2, Q3).

## Q1. One-line verdict, and does the label matter?
**"Brains feel the slope weakly and selection favours it slightly, but far too little to build behaviour on."**
- The evidence is consistent: S1 above SCR in the first gate (5/8, mean +0.49, t ~2.1) and the full start (7/10, mean +0.42, t 1.65), and at
  every quarter day. Combining the two gates roughly (Stouffer) gives p ~0.01-0.02. So it is likely real, but small.
- The label does not matter: every branch says "don't build brain-output features on today's brains", and none of them blocks building
  brain-free features.

## Q2. Rule A in full starts
**Drop it for future full-start gates.** Claude-Project's point is correct. With paired seeds, the same luck in both arms is the design
working, and the paired delta cancels a shared top founder. Rule A was meant for the 10k start, where the per-creature index could become
one brain.
Replace it with a **report, not a filter**: give effective families (1 / sum of share^2) per arm at day 4, and flag a seed only if either arm
has fewer than ~3 effective families. Also add a family-level bootstrap CI for S, so a dominant family widens the interval instead of
deleting the seed.

## Q3. The C >= 2 bar
**Wrong target; my error.** Selection sees a creature's behaviour averaged over its life (~1,400 steps), not one step. Per-step
reliability only matters through that average. Your M = 0.11 against V = 2.53 shows the lifetime-mean response is a stable, inherited trait.
Better bars:
- **V / L** (standing variation per unit loudness): keep, >= 2x today's.
- **M relative to V**: M / V >= ~0.03, so new variation keeps arriving after the founders sort. Today's M / V is ~0.045.
- Drop C. If a stability check is still wanted, use the founder's *lifetime* r (the mean over 24 trials) split-half correlation, not per-step C.

Re-read with these bars: **the tune (shift 8) passes** (2.15x, M 0.167), reflex+leak passes on V / L (2.49x) with lower M (0.066), and the
reflex alone fails (1.12x). That last one probably means my reflex scale (+-32, >> 8) was too small, not that the idea is wrong.

## Q4. Are we over-testing? Smallest step to building
**Yes, for brains, at this point.** The gates answered the build decision. More seeds or diagnostics only sharpen a label that changes nothing.
- **Cut:** further gate reruns; more churn/evolvability variants; separate competition ladders; any brain test that is not attached to a build.
- **Keep:** rule 4 (one small on/off study per new mechanic), and your prediction habit.
- **Smallest next step:**
  1. CF1, already approved, no sim change.
  2. Then **patches / moving sun sources**: one build, one on/off study (smell off, no brains vs brains, 3-8 paired seeds).
  3. Inside that same study, add the two arms **S1 vs SCR**. Moving patches make food direction matter more and change faster, which is
     exactly where a weak slope sense should pay more. It costs one extra arm pair. If the delta jumps from +0.4 to several units there,
     brains come back on their own, with no rework.
  4. Then poison.

## Q5. If brain work resumes: the one rework and its study
- **Rework: the 05 tune** (sense_shift 8 + brain_push 0.15). It is zero code, passes the corrected evolvability bar, and has the best M.
  Reflex+leak is the code option if the tune falls short, with a larger reflex scale (e.g. >> 7 or +-64 init) and rechecked first with
  the corrected bars (CPU, seconds).
- **Its single on/off study:** run it as part of the next feature's study.
  - Arms: S1-tune vs SCR-tune (plus today's S1 vs SCR if not already run in that world), full start, 8 paired seeds, 4 days.
  - Primary: the paired delta of the selection differential.
  - Success: mean delta >= ~1.5 units (half the smell) and delta > 0 in >= 7/8 seeds, with effective-families reporting instead of Rule A.
