# Update 3: answer (Claude Science)

## Short recommendation
1. **Do not run the founder ladder at the current sense scale.** At the slope a creature typically feels, random brains move at most
   ~4-8% of full push. The ladder would very likely give another "no difference" and spend ~7 GPU hours finding it out.
2. **New order:**
   - founder-ID/label column + scrambled sense (code)
   - **competition test with a push-size sweep**, which tells you how strong a slope response must be to pay
   - **S1b sense scale**, chosen to reach that strength, checked with the random-brain test again (seconds of CPU)
   - then the ladder
3. **Population is the right primary measure, and it already says something:** blind S0 held more creatures than *both* sensing arms
   in *all 3 seeds* (details in A). In its current form the sense acts as extra noise that costs movement energy.
4. **Make slot-0 noise a setting** and test a smaller amplitude in the random-brain test before any long run.

---

## A. What the 9 food runs and population now show (recomputed from `food_eaten.csv`)
- Your food table is correct. Means: S1-H64 123.7, S1-H96 125.9, blind S0 125.2. Spreads: 16.1, 8.8, 4.9.
  No arm differs from another by more than the seed spread. Your correction stands: this is gross absorption including recycling,
  and per creature it falls as population rises (correlation -0.74 across the 9 runs). It should not be a headline measure.
- **Population (thousands, after step 10,000), paired by seed:**

| seed | S0-H64 (blind) | S1-H64 | S1-H96 |
|---|---|---|---|
| 1 | 379.6 | 361.0 | 369.3 |
| 2 | 377.6 | 375.2 | 346.8 |
| 3 | 349.6 | 336.0 | 329.2 |

  S1-H64 minus blind: -18.6, -2.4, -13.6 (mean -11.5k). S1-H96 minus blind: -10.2, -30.8, -20.5 (mean -20.5k).
  **Same sign in 3 of 3 seeds for both arms.** With 3 seeds that is suggestive, not proof (a sign test cannot go below p = 0.25), but it is the
  most consistent pattern in Phase C.
- **Likely mechanism, using your own energy-budget law:** mean speed was higher in S1 than blind in every seed (Phase C log), and
  n = income / (basal + k * speed^2). Your random-brain test shows responses are symmetric (as many flee as follow). So the slope input mostly
  adds *undirected* push, and creatures pay speed^2 for it with no gain. **The sense currently costs, it does not inform.** This is consistent
  with everything so far and gives the next steps a clear target.

## B. Your random-brain test: review
The method is good. The twin copy cancels any constant push, the noise-floor check can fail and didn't, and it uses the real founders.
Three notes:
- **"Significant" is not "meaningful" here.** About 41-43% of brains "significantly" follow or flee even at s = 8, where *no* brain reaches
  |r| >= 5. Brains are deterministic, so 24 trials detect tiny real effects. Use the size thresholds (|r| >= 10, >= 20) as your result,
  as you did. Drop the significance shares from summaries or label them "tiny but non-zero".
- **The response is roughly linear in s and then flattens.** Founder 0 on u: -2.8 at s 24, -10.5 at 64, -18.5 at 127. Scaling the sense up by 4x
  should roughly multiply responses by 3-4x on gentle ground, but it saturates (caps) steep slopes.
- **Symmetry matters for the reading.** A population of random brains has mean response ~0, so the *population* cannot follow the slope until
  selection sorts it. That makes payoff (does a follower beat a non-follower?) the deciding question again.

## C. Your questions

### 1. Does this change the order? Fix the scale first?
**Yes, the order changes, but put the competition test *before* the scale fix.** It answers a question the scale cannot: *how strong a slope
response is needed to pay*, given the speed^2 cost. A hand-built follower does not depend on the random-brain scale, because you set its
push directly. Then choose the scale so that a decent share of random brains can produce that response.

On *which* scale:
- **`>> 8` (a fixed 4x)** is a one-line change. It moves the typical sense from ~24 to ~96, where your table says about half of random brains respond
  >= 10. But steep slopes then clip at 127, so creatures lose the difference between steep and very steep ground.
- **A relative scale** (slope divided by the local food level, i.e. "how much better is it over there, in percent") is size-free: it does not
  depend on world size or sunlight. It is also how real cells sense: bacteria respond to *relative* changes in concentration
  (roughly logarithmic sensing). It also keeps working when food levels change. **I'd pick this for S1b**, with a cap, and confirm with the
  random-brain test that typical values land around 64-96.

### 2. The slot-0 random number
**Yes, a full-range noise input is a known problem for picking up a weak signal**, for two reasons:
- **Masking.** In a small int8 network, a +-127 random drive swamps a +-24 signal, especially where units saturate. The signal only gets
  through on steep ground, which is exactly what your table shows.
- **Cost.** Fresh noise every step means fresh random pushes every step, and in your world every push costs speed^2. This may be part of
  why every brain run holds fewer creatures than the no-brain world.

But do not delete it outright. Some randomness is useful: bacteria *need* random tumbles to search, and a noise input is how your brains can
do that. Recommendations:
- Make its amplitude a setting (e.g. 127 / 32 / 0).
- Run the random-brain test at each (seconds of CPU): how does the share with |r| >= 10 at s = 24 change?
- Consider adding a **constant input** (always 127). It gives brains a "bias" to work with, so they don't have to use noise for that.
- Choose the amplitude for Phase D from that test, and keep it fixed afterwards (one thing at a time).

### 3. Competition test design
- **Who competes:** three types, all with identical chemistry and identical starting energy, and **all mutation off** during the test.
  - **Follower:** push = gain x sense, in the slope direction (proportional, like real taxis).
  - **Random mover:** the *same push size* as the follower, in a random direction. This is the key control. The only difference from the
    follower is the *direction information*, so speed^2 costs match.
  - **Still:** no push. Compare it with the random mover to see the pure cost of moving.
- **Sense level:** use the creature's *real* slope each step (whatever it feels), not a fixed s. What you choose is the **gain**.
  Sweep it: for example 25%, 50%, 100% and 200% of full push at the typical sense. That gives a "payoff curve", and its peak tells you the
  response size worth evolving toward.
- **Setup:** start from a full world (a day-12 save), replace every creature's brain by one of the types at random positions, 50/50 per pair
  (follower vs random mover, random mover vs still), and tag each with a label (the founder-ID column). Also run a **neutral pair**: two
  identical random movers with different labels. The neutral pair shows the noise level of the measurement.
- **Read:** the log of the count ratio, ln(follower / mover), every hour for one sim day (~3 generations). The slope per generation is the
  **selection coefficient s**. "The sense pays" means s > 0, with its 95% CI across paired seeds (3-5 seeds) excluding 0 and clearly above
  the neutral pair's spread. Report s for each gain.
- **Cost:** short runs, one day each (~1/12 of a year). The whole sweep fits in about an hour of GPU time.

### 4. The in-world response index
**The twin copy on creatures from the saves is the right one.** It is an intervention (same creature, same memory, only the sense flipped),
so it measures cause and effect.
- **Regression of push on sense across creatures** is confounded. Creatures on steep ground differ in lineage, face and history, and a lineage's
  constant push can line up with where it lives. That is the same trap as sign agreement.
- **Use each creature's own memory and inputs** from the save (not a fresh warm-up), at its real slot-0 value. Report the twin response at its
  actual sense and also at fixed s = 24 and 64, so days can be compared.
- **Summaries per save:** the mean response (direction), the share with |r| >= 10, and, once founder ID exists, the same per lineage.
- **Add one outcome measure:** a **chemotactic index** = net movement up the slope / total distance moved, over the next few hundred steps.
  The response index says whether brains *can* follow; this says whether creatures *actually* get anywhere.

### 5. Poison trails: where they fit
Poison is exactly the kind of interaction that makes diversity last. The classic case is bacteria that make a toxin, bacteria that are
sensitive to it, and bacteria that resist it: each beats one and loses to another, so in a structured world all three coexist
(the colicin "rock-paper-scissors" experiments of Kerr and colleagues, 2002).

Recommended order:
1. **Chemistry-based poison first** (fixed by each creature's channel recipe, no brain needed). It works whether or not the sense ever
   pays, so it is the cheapest reliable source of variety. Two rules make it work:
   - **Making poison must cost the maker**, otherwise everyone does it and the effect is lost.
   - **Resistance must come from chemistry** (e.g. a recipe that tolerates a channel), so arms races can form.

   In the energy ledger, poison is a **sink**: absorbed poison destroys energy, and that loss must be counted so the ledger error stays 0.
2. **Brain-gated field writes** next, once the brains are shown to do anything useful. They turn writing (including poison) into a *behaviour*:
   creatures that poison only when rivals are near, or that leave trails.
3. **Bonding** last. It is the most complex, and it pays off most once there is something to cooperate against.

Keep poison out of Phase D. It changes the world, and Phase D's question is still "can the sense pay, and can selection find it?".
