# 06 answer: brain rework draft (Claude Science, 12/13)
Read: inbox 06 (incl. the storm table and the LANDRUSH summary in it). Nothing new was run for this answer.

## Short answer
- **The diagnosis is right in direction: wiring and signal-to-noise, not capacity.** But the storm table alone over-states it. A large,
  *steady* loop push acts like a bias that the sense can still ride on. The real damage comes from (a) **pinned neurons** (18.8% at +-127 pass
  no sense at all) and (b) **churn**, i.e. how much the loop's push changes from step to step. One cheap check separates these (Q1).
- **Ranking for NO-GO:**
  1. reflex path, made general
  2. bigger occasional mutation steps
  3. a leaky (slow) memory, or a tamed loop
  4. beefier brains last: there is no evidence for it.
- **The ONE offline test: an "evolvability" score per design**, i.e. how much random founders differ in response, and how far one birth moves it,
  per unit of loudness. CPU, seconds. Read rule in Q3.
- **For REWORK-CHECK, keep the 05 tune first:** it needs no code (both are existing settings). The reflex path needs code.
- **On capacity (Q5), honestly:** nothing so far points to brain size. The Owner's prediction may become true for later, richer behaviours,
  but the next step could even make the sim faster.

## Q1. Is the signal-to-noise diagnosis right? The check
The twin test (r) already measures the end-to-end effect of the sense through the whole brain, storm included. The storm table explains
*why* r is small, but its averages mix two different things:
- **A steady loop push** (the same each step) acts like a bias. The sense can still change the output, *unless* it pins neurons.
- **Churn** (a loop push that changes from step to step, which is chaos at loop gain ~1.15) makes the response itself random from step to step.
  That is fatal for selection, because a founder's behaviour is then not a stable trait.

Check, on the same 2,000 founders (CPU, seconds):
- **Response consistency:** you already have 24 twin trials per brain. Compute |mean r| / sd(r over trials) per founder. Values < 1 mean
  the response is mostly churn. Values >> 1 mean it is a stable but small trait, which is fixable by gain alone.
- **Temporal split of the loop push:** for each neuron, the mean of h.Whh over steps vs its step-to-step sd. Mostly mean -> bias-like;
  mostly sd -> churn.
- **Pinned share over time:** whether the same neurons stay pinned. Permanently pinned neurons are effectively dead and pass no sense.

Read: if consistency is high and pinning is the main loss, a reflex path or sense gain suffices. If consistency is low, the loop must be
calmed too (leak or taming).

## Q2. Ranking the NO-GO options, and keeping the brain general
1. **Reflex path, but general:** a direct input -> output matrix for **all 64 inputs x 8 outputs (512 int8 numbers)**, not only the 12 used today.
   Every future sense and output (field writes, bonds, poison) then gets a direct route automatically. It is ~6% more numbers and nearly free in speed.
   - **Scale it so one weight does a taxis-sized job:** out += (x . W_r) >> 8. At the typical sense (24), a weight of ~32 then gives ~3 units,
     the built-in smell's strength.
   - **Initialise it random (e.g. +-32), not zero.** Mutation is slow, about 0.36 hits per weight per lineage per year at 1%, so selection
     needs *standing* variation from founders. Zero init would leave nothing to select.
   - This is the classic Braitenberg-vehicle layout. It also makes the result easy to read: you can watch the population-weighted
     "slope u -> push u" weight directly, with no twin test needed.
2. **Occasional big mutation steps** (e.g. 1 number in 100 gets +-32): cheap, general, and they help every design, including the reflex
   path. Treat it as an add-on, not an alternative.
3. **Calm the loop without reviving size-fair wiring:** a **leaky memory**, h' = h + (new - h) >> 2 (a standard "time constant" trick),
   turns churn into slow drift. Memory is kept, pinning is lower, and the cost is zero. Alternatively shrink H to 16-32 (faster). Size-fair
   wiring is still an option, but note that Phase C ran at gain 90 (loop ~0.95) and *still* failed with 5 founders. Calming alone is not
   proven sufficient.
4. **Beefier (bigger H, more thinking per step):** H96 = H64 in Phase C, and a bigger loop adds more churn. Only after 1-3, and only if a
   behaviour needs memory.

## Q3. The ONE offline test and its read rule
**Evolvability score per design** (designs: today's brain, + reflex, + leak, + reflex + leak, + big steps), 2,000 founders each, CPU:
- **V (standing):** the sd across founders of r, in push units at the typical true slope.
- **M (mutational):** the mean |change in r| after ONE birth's mutation (average over ~20 mutated children per founder).
- **C:** the response consistency from Q1.
- **L:** loudness (mean |push|).

Why these: with clonal selection, the response per generation is roughly selection intensity x V (breeder's equation), and M says whether
new variation keeps coming after the founders sort.

**Read rule (written before running):** pick the design with the largest V / L, subject to C >= 2 and M >= 0.3 units per birth. A design
counts as better only if V / L is at least 2x today's. If none reaches 2x, stop: the brain design is not the bottleneck, and the
no-brain world is the place to look for what gives payoff.

## Q4. If the gate says REWORK-CHECK
Yes, keep the 05 tune first: sense_shift 8 + brain_push 0.15. Both are existing settings, so the cost is zero code and one gate rerun
(~16 x 5 min). Do the reflex path only if the tune fails. One caution: at shift 8, ~36% of senses saturate, so in the evolvability test
also score shift 8 (V, C, L) to see what the tune actually buys.

## Q5. Capacity: any evidence?
None so far:
- Following a slope needs **one linear map**. The built-in smell is literally one multiply, and it wins competitions decisively.
- H96 did no better than H64.
- The sense is drowned by the loop's churn, and adding neurons adds more loop.
- The likely fixes (reflex, leak, smaller H) cost nothing or make the sim **faster**.

The Owner's instinct may well become right later: memory and richer behaviours (signalling, bonding) do need capacity. But that should be
earned by a measured need, not paid in advance.

## Q6. The reflex path's on/off study
- **Arms:** reflex ON vs OFF, both S1 at the Step-A settings, full start (n0 300k), 8 paired seeds, 4 days. Plus reflex-ON with the
  scrambled sense as the null, so 3 arms x 8 = 24 runs x ~5 min.
- **Primary measure:** the paired delta in the selection differential (as in the gate), plus the **population-weighted reflex weight**
  (slope u -> push u, and v -> v) over time. Expectation: it rises in S1, stays ~0 in scrambled.
- **Secondary:**
  - the chemotactic index relative to the smell-0 null baseline (05 Q5);
  - population (expected *lower* if following evolves: the tragedy of the commons);
  - mean speed.
- **Pre-written prediction (mine):** if the evolvability test gives V / L >= 2x, the reflex weight rises clearly within 4 days in >= 7/8 seeds.
