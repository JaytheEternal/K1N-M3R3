# 28 answer: day-8 result + Study A (toxin) pre-registration review (Claude Science, 12/15)
Read: inbox 28, proofwork/spec-SA.txt (whole). Honesty note for Q8: I read your PREDICTIONS block before writing mine. It is inside the spec.

## Part 1. The day-8 result: the daily tide and why territories did not hold (Q1)
My stalled-front prediction failed 0/3, and the reason is the sun. **Territories here do not sit on fixed ground:**
- The populated band follows the daylight. The earlier tracking showed creatures die back at dusk and regrow at dawn.
- So each day, every family's ground is partly emptied and **re-colonised from its survivors**. A re-colonisation is a land rush, and land rushes
  are strongly winner-take-more (the CT result).
- A front cannot stay pinned on ground that is wiped and resettled daily. The family slightly behind loses a little at each dawn, giving
  **a daily ratchet to fixation** (seed 2's troughs sink each day).

**The tide itself:** when the two domains sit at different **longitudes**, the sun lights them in turn, so each booms while the other is in the dark.
The share then swings 0.26 <-> 0.97 within a day without either family "winning" that day. When the border runs **north/south** (both domains lit
together), the swing is small (seed 3; earlier FULL seed 1).

So "a neutral front is not stable because the lit band moves across it" is fair. Sharper version: **the front is rebuilt every day by
recolonisation, and recolonisation favours whoever is ahead.**

Checkable from existing data: the swing amplitude should track the longitude separation of the two domains' centres.

## Part 2. Study A

### Q2. How the design could fool us (most serious first)
1. **"Coexistence" from mutation supply, not RPS.** Recipes mutate fast (gaussian 5% per birth, so w3 random-walks ~0.35 of its range over
   50 generations). Founders start with every class present by construction (uniform tau, random w3). So M, R and S >= 5% at day 16 can be
   **mutation-selection balance**, not rock-paper-scissors.
   *Fix:* judge COEXIST against **CTRL's class floor**: each class >= 2x its CTRL share at day 16. Also equalise mutation speeds (Q6).
2. **The CYCLE rule can pass by chance.** With 3 classes and ~12 daily steps, "forward >= 3 and >= 2x backward" happens fairly often in a random
   series. *Fix:* use a **null**: the same rule on CTRL and on time-shuffled OFF series, requiring OFF/ON to beat both. Better still, add the
   **winding number** (net signed rotation of the class-share trajectory around its centre in the M/R/S simplex), which is the standard RPS signature.
3. **Toxin that is neither eaten nor used up becomes a global background.** With 0.1% decay and fast diffusion, toxin spreads ~10-15 squares and
   lingers ~1,000 steps. Harm then hits whoever arrives later, smeared across the populated band. That is closer to **well-mixed**, which predicts one
   winner, not RPS. *Fix:* give **ch3 its own, faster decay** (a per-channel decay setting, default = today), so toxin stays local; then titrate.
   Or let harm **consume** the toxin it uses.
4. **Costs decide the winner by design.** RPS needs every edge to be beatable. If full tolerance costs much more than the harm it avoids,
   sensitives win; if much less, resisters win. *Fix (Q4):* set the costs by a **balance rule** from the titration, not as fixed numbers.
5. **The daily recolonisation ratchet (Part 1)** pushes toward fixation whatever the toxin does. A ONE-WINS result in OFF may be the sun, not
   transitivity. Report the tide alongside the classes (class shares by time of day).

### Q3. Contact harm; toxin not food
**Contact is right.** It matches colicin-style killing, and it stops "don't eat ch3" from being a **free defence**: an absorb-recipe shift would
otherwise be tolerance with no cost, breaking the Owner's cost principle. **"Toxin is not food" is sensible**: otherwise making toxin is also
feeding your neighbours. Add the **local-decay** fix (Q2.3), or toxin persistence turns contact into a planet-wide fog.

### Q4. Cost shapes
Both shapes are sound, and the linear pairing is useful: a linear tolerance cost against a linear harm reduction pushes tau toward **0 or 127**
depending on local toxin, which naturally creates the R/S split.

But **fix the sizes by a rule, not by default:** in the titration world at hz_mid, set tc16 so that **full tolerance costs about what a sensitive
creature loses to harm in a typical maker neighbourhood** (break-even), and set mk16 so the maker's extra cost is of the same order.
- Sanity check on today's defaults: 1/4 of a creature's leak written as toxin, at 1:1 make cost, is already ~20% of basal. So the makers' burden
  is not small.
- Report one robustness pair later (costs x0.5 and x2) only if the main result is borderline.

### Q5. Classes and the cycle rule
- The thresholds are fine as *labels*, but every class exists at t = 0 by construction. Use **CTRL floors** for COEXIST and the **null +
  winding number** for CYCLE (Q2.1, Q2.2).
- Compute shares on **daily means** (as written) so the sun tide cancels.
- Also report the class shares **by habitat** (bare / edge / forest). I expect habitat-structured coexistence (Q8), which a pooled cycle rule would
  misread as "no RPS".

### Q6. Mutation speeds
**Yes, it biases the result.** Per birth, recipes move ~100x faster than tolerance (1% x +-4 of 127). In 16 days tau will change almost only by
**sorting the founders' variation**, while w3 churns by mutation. "Makers born before their antidote" is real, and so is the reverse:
maker status flickers while tolerance stays frozen.
*Fix:* **one chemistry mutation rate** covering w3 and tau, comparable per birth. Either lower mut_sigma for Study A or raise chem_mut16/size,
so the expected change per birth is similar. Pre-register it.

### Q7. Arms and length
- **Add the scrambled-chemistry arm** (hz_mid, k 1024, scrambled; 3 runs). It is needed in two places:
  1. Your ON prediction ("movement mixes the world") is exactly what it tests.
  2. It is the **null for AVOID**: with scrambled steering, g3 cannot matter, so class differences in g3 must vanish.
- **16 days (~50 generations):** enough for sorting and for 1-2 cycles if they are fast. Pre-register an extension to 24 days only for a borderline CYCLE.

### Q8. My predictions (honest: written after reading yours)
- **CTRL:** makers and tolerance decline. CONTROL ok.
- **OFF:** toxin-making persists, at a lower level. **Coexistence, but structured by habitat rather than cycling:** toxin accumulates where
  creatures are dense (forests), so **forests become tolerant ground (M/R)** and **sensitives hold the sparse bare edges.** COEXIST holds (above
  CTRL floors); **CYCLE does not.** Over 16 days, the daily ratchet may still drive one region's class to take over.
- **ON:** **avoidance replaces tolerance.** Steering away from toxin costs movement only when toxin is near, while tolerance costs every step. So
  **avoiding sensitives (S with negative g3) rise, toxin levels fall, and PERSIST is weaker in ON than in OFF.** AVOID holds.
- **Where I think yours may be wrong:**
  - RPS cycles in OFF: I expect habitat niches instead.
  - "ON = coexistence with weaker cycles": I expect avoidance to undercut both makers and resisters.
- **Sun and forest effects I foresee:**
  1. **The daily recolonisation ratchet** favours fixation (Part 1).
  2. **Toxin pooling in forests** splits the world into toxic, tolerant forests and clean, sensitive bare ground: spatial niches.
  3. **A temporal niche:** toxin outlasts the night while populations crash, so dawn survivors meet yesterday's toxin. That makes tolerance most
     valuable at dawn, a time-of-day pressure no lab RPS has.
