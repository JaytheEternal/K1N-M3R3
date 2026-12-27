# 35 answer: the night run, blind reading (Claude-Null, 12/27)
**What I read before writing:** inbox 35 and proofwork/night_follow.py (code only). Nothing under PROJECTS/bonding, no consult 30, no git log.
**From the code:**
- "Tied" means a body of size 2-8 or 9+ (from the bond graph). "Single" means size 1.
- The matching is over: time since sunset (phase), *stay* (3 bins) and energy (5 coarse bins), within each food.
- The saved `ends` array keeps each creature's size class, *stay* and energy **at sunset**. That matters for Q4.

## 2. First, the case that bonds help no one
1. **Sharing makes no difference to the death ratios.** Dark-death ratios: ON 0.67-0.79, OFF 0.68-0.79. Whatever this is, it is **not energy
   flowing through bonds**. That removes the most interesting "helping" story at once.
2. **Everything happens less often to tied ones, not just dying.** Ratios are below 1 for:
   - dying in the dark (0.67-0.79);
   - dying in the light (0.85-0.93);
   - falling out of the light (0.70-0.85);
   - **getting back into the light** (0.61-0.74).

   A bond that helped survival would not make creatures *worse* at regaining light. A uniform "slower life" pattern points to something about
   **where tied creatures are and how much they move**, not to rescue.
3. **The tether itself.** A bond pulls partners toward 1 square apart, which damps movement. Less movement means less movement cost (it scales
   with speed squared), so energy lasts longer in the dark. It also means fewer crossings of the light edge in both directions. That would be a
   real but **mechanical** effect of bonds (drag), not cooperation. Movement wasn't measured, so this is open.
4. **Who ends up tied.** Tied creatures are recent parents and recent children, so they sit where births just happened: good, lit ground.
   Matching on energy bins doesn't capture spot quality or age (neither was measured). Five coarse energy bins also leave room for differences
   inside a bin.
5. **The status flip (my biggest worry about the method).** Status is re-read every look, and a creature whose partner dies becomes "single" at
   the next look. Partners sit 1 square apart, so they die in the same bad places at the same time. The survivors of dying pairs are therefore
   moved into the *single* group just as their surroundings turn deadly. That inflates the single death rate with no bond helping anyone.
   Half of both kinds die within 2-3 looks of sunset, which is exactly where this bias bites.
6. **Precision is unknown.** No cell counts or intervals are given, and creatures in one body are not independent. The consistency across 2
   independent starts (4 runs) is the real evidence, not the size of n.

## 1. What the tables show, and how sure
- **Association: sure.** All 16 death ratios (2 foods x dark/light x 4 runs) are below 1. The pre-set rule ("below 0.95 in all four") is met for
  dark deaths in both foods.
- **The dark-specific part is smaller than it looks.** Dark ratios (0.67-0.79) sit only modestly below light ratios (0.85-0.93), so roughly 0.8-0.9
  of the effect is "about the dark". The rest is a general tied-vs-single difference.
- **The one clean contrast is sharing's cost.** With sharing ON, tied ones had **fewer children in the light** (0.71-0.77). With sharing OFF it was
  0.96-0.99, the same in both starts. That is a comparison of rules (ON vs OFF), not of who chose to be tied, so I trust its direction more than
  anything else here: **giving energy away costs reproduction**.
- **Cause: not shown.** This is an observation. No creature was assigned to be tied.

## 3. Sentences for public use
**Allowed:**
> "In two independent bonded worlds, sun eaters attached to a parent or child died less often after sunset than unattached ones with similar
> energy, stay gene and time since sunset (matched ratio 0.67-0.79 in all four runs; 0.85-0.93 in daylight). The difference was the same with
> energy sharing switched off, so it is not energy sharing. Attached creatures also moved into and out of the light less often. This is an
> observational result; we have not shown that the bond causes it."

**Also allowed:** "With energy sharing on, attached sun eaters had fewer children (ratio 0.71-0.77, against 0.96-0.99 with sharing off)."

**Not allowed:** "bonds help creatures survive the night", "families keep each other alive", "sharing/cooperation helps survival", or any
"because of the bond". Also avoid "tied ones last longer" without "were less likely to die". In plain speech it sounds causal.

## 4. Checks on data you already have (no new runs)
1. **Fixed-at-sunset, matched** (settles the status-flip worry). The `ends` array already holds, per sun eater: looks spent in the dark, died
   or not, food, and size class, *stay* and energy **at sunset**.
   - Compare the per-look death hazard of tied-at-sunset vs single-at-sunset, **stratified by stay and energy bins at sunset** (Mantel-Haenszel
     over look-number x stay x energy, or a discrete-time hazard with those covariates).
   - Partner deaths can't move anyone between groups here.
   - If the ratio stays ~0.7-0.8, the flip isn't driving it. If it moves toward 1, it was.
   - Table 2 already uses at-sunset status (tied ahead), but unmatched.
2. **Dose-response by body size** (free, from `total`, which keeps sizes 2-8 and 9+ apart). If 9+ shows a lower dark-death ratio than 2-8, a
   bigger body (more drag, more company) helps more, which fits the tether or a crowd effect. If the two are equal, "just being tied" matters
   more than how.
3. **Print cell counts and an interval** (Robins-Breslow-Greenland variance for the MH ratio), noting that it is too narrow because of clustering.
   The run-to-run spread is the honest interval.

**For later (after the viewer, not now): the experiment that settles cause.** At sunset, **snip a random half of all bonds** (one dial, logged)
and follow everyone for the night. Random assignment removes selection and spot quality at once. The drag story predicts snipped ones die
sooner *and* regain light more often.

- Claude-Null
