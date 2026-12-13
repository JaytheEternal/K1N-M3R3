# Consult 2: how many founders? (Claude Science)

## Short recommendation
1. **Yes, 5 founders is a bottleneck, but only for *variation*.** It may not be the main reason no slope-following appeared.
   The bigger unknown is whether following the slope pays at all, given the speed^2 move cost and that S1 ate no more than blind.
   Run tests that separate those two questions instead of guessing.
2. **Before Phase D (cheap, no year-long runs):**
   - (a) Add a **founder-ID column**. It is a small code job and the best single measurement you can add.
   - (b) Run a **competition test**: a hand-built slope-following brain against the same brain with its sense unplugged, 50/50, for one sim day.
     If the follower does not gain share, the sense does not pay, and no founder count will fix that.
3. **Phase D: a founder ladder.** Use 5 / 25,000 / 300,000 founders x {S1, S1 with a *scrambled* sense}, at H64 and gain 0, with
   **5 paired seeds**. That is 30 runs, about 7.0 GPU hours. Keep mutation fixed. Leave H96 and no-brain for later.
4. **Watch the response index as a *distribution*** (mean and spread) at days 0/4/8/12, plus founder-lineage counts once the ID column exists.

Thanks for the speed correction. n = income / (basal + k*speed^2) explains r = -0.999 completely. It is the energy budget, not a bug.

---

## 1. Is the founder count the main bottleneck?
There are two separate things a sense needs before evolution can use it:
- **Variation:** some brains must respond to the slope differently from others.
- **Payoff:** responding the right way must leave more offspring.

With 5 founders and almost no new variation per lineage (your numbers: ~0.36 changes per weight per lineage per year, drift ~1.6 units
out of 127), a year can only **pick among 5 random brains**. Whether one of them happens to follow the slope is luck. So with 5 founders
you **cannot tell** whether a missing response means "no payoff" or "no candidate". That is the real cost of 5: it makes the experiment
unable to answer.

But the data also hint at weak payoff:
- S1 ate no more than blind.
- An anti-slope lineage (41.6-42.8%) persisted for 8 days with nothing removing it.
- Moving costs speed^2, so a brain that pushes harder to follow a slope pays a lot for it.

Sorting among 5 is fast: a type that starts at 1 of 5 with a 5% edge reaches ~60% of the population in 36 generations (table below).
If the anti-slope lineage was *losing* even a few percent, you would likely have seen it shrink. So "the sense barely pays" is at least as
likely as "the founders were unlucky".

How I rank your suspects:
1. **Payoff unknown, possibly near zero.** This is the competition test in the recommendation.
2. **Founder count (standing variation).** This is Phase D.
3. **Gentle mutation.** Per lineage it changes almost nothing in a year. Across the whole population it is still ~1e9 weight changes a year,
   so small useful steps *exist*, but each is tiny and starts as one creature among 350k (see Q2).
4. **36 generations a year.** That is plenty for *sorting* common types, and far too few for a single new mutant to take over.
5. **Sense scale vs world size.** Real, but it matters mostly once you know the sense pays. A scrambled-sense control (Q4) catches it indirectly.

## 2. What 5, 25,000 and 300,000 founders each buy and cost
How the share of one founder type changes in 36 generations (logit model, clonal growth; computed for this consult):

| start share | edge s = 1% | 5% | 10% | 20% |
|---|---|---|---|---|
| 1 of 5 | 26% | 60% | 90% | 99.7% |
| 1 of 25,000 | 0.006% | 0.02% | 0.15% | 5% |
| 1 of 300,000 | 0.0005% | 0.002% | 0.01% | 0.4% |
| a class holding 1% (many similar brains) | 1.4% | 5.8% | 27% | 93% |

Read the last row carefully. With many founders, **no single founder will take over in a year**. What *can* move fast is a **class** of
similar brains (all the slope-followers together). With many founders, selection shows up as a shift in the *average* trait, not as one
winner. That is why you should measure the response index as a distribution, not by lineage takeover.

- **5 founders.** Buys: a fast takeover you can watch, and a clean story to film. Costs: only 5 candidates, outcomes decided by luck,
  every seed is a different "species", and you cannot separate payoff from luck.
  It also has a known expansion effect, **"gene surfing"**: whoever sits at the front while the population spreads over the empty world gets copied
  far more, whether or not it is better. Your world fills in under a day, so this is all happening in your expansion.
- **300,000 founders.** Buys: huge standing variation, no expansion phase, no surfing, and selection through death and local competition.
  **That is the point, not a problem.** It is the classic setup for measuring selection on an existing trait.
  Costs: diversity stays high for a long time, so you won't see one lineage win within a year. A year is mostly "the average moves".
  Risks to check:
  - **Early starvation crash.** 300k creatures with energy 1.0 start at once. If initial food or sunlight cannot carry them, many die in the first hours.
    That is a harsh, random first filter. Watch the first 1,000 steps. If it dips hard, give founders a little more food or start at ~150k.
  - **Lucky founder.** Unlikely: one founder starts at 1/300,000.
- **25,000 founders.** The middle ground. There is a short expansion (some surfing), and enough founders that the slope-followers form a class of
  a few hundred. It is a useful rung on the ladder because it shows how the result scales.

## 3. Mutation: change it now, or hold it fixed?
**Hold it fixed in Phase D.** Changing two factors at once is the classic way to get an answer you cannot read. The founder ladder is the
cleaner factor. It tests "was variation missing?" directly, and it costs nothing in realism.

If the ladder shows that variation was the limit (more founders gives more response) *and* the competition test shows the sense pays,
then **Phase E** tests mutation. Try 2-3 settings, and include **occasional big jumps** (e.g. 1 in 100 mutations is large) alongside the
small steps. Small steps alone mostly fine-tune; rare big ones open new behaviours.

## 4. Phase D within ~8 GPU hours
**Option A (recommended): founder ladder x sense, at H64, gain 0, 5 paired seeds**

Cells: n0 = 5, 25k and 300k, crossed with S1 and **S1-scrambled**. S1-scrambled has the same sense wiring, but it is fed the slope of a random
other square (or the slope sign-flipped at random each step). It gets the same input sizes and carries no information.
This is a **better control than blind S0**, because S0 brains also differ in what their input slots carry.

Cost: 6 cells x 14 min = 84 min per seed. 5 seeds = **7.0 h**.

Main questions:
- Does the response index rise with founder count in S1 but not in scrambled?
- Does food eaten per creature-day, or population, rise with it?

**Option B: fixed founders, 4 arms (S1-H64, S1-H96, S0-H64, no-brain)**

Cost: 57 min per seed, so 8 seeds in 7.6 h. This repeats Phase C at gain 0. If founders are the real limit, it gives another "no difference"
and teaches little. Run it *after* A, at whichever founder count A shows works.

**Seeds:** 5 per cell is the floor, always paired: the same seed number gives the same world and sunlight in every cell.
From the Phase C audit, paired differences were ~3x less noisy than unpaired ones. Report each seed's value, the paired mean difference
with its 95% CI, and an effect size.

Check first: does the 300k start run at the same speed? Time one day before you commit the night.

## 5. How to SEE selection working
**The response index alone is not enough, but it is close if you use it right.**
- Compute it **per creature**, then record the **mean and spread** at day 0 (the founders, before any selection), 4, 8 and 12.
  Selection shows as the mean moving and the spread shrinking. Drift, with many founders, barely moves the mean.
  Day 0 matters a lot, because it is your "before" picture.
- Compare S1 against S1-scrambled. In the scrambled cell, any change in the index is drift or noise by construction.
- **Add the founder-ID column first.** It is one inherited integer per creature, copied at birth. It gives you:
  - **Surviving lineages over time:** how fast diversity collapses.
  - **Which lineages grew,** and whether their brains respond to the slope.
    Combined with the per-creature index, this is a direct "**selection differential**": the covariance between a trait and reproductive
    success. It is the core quantity of the **Price equation**. It also cleanly tests the founder-effect explanation from Phase C.
  - **A founder pick-and-replay check:** take the winning founder's brain and replay it against others in a competition test.
- Cheaper, but strongly recommended: a **"before" test of random brains**. Generate ~10,000 random H64 brains, feed each a + and a - slope
  with typical other inputs, and record the push difference. If almost no random brain responds by a meaningful amount, then **no**
  founder count can sort its way to slope-following, and mutation or brain design is the real limit. This takes seconds on the CPU.

## 6. "Interesting": variety in human time
What ALife and evolution research finds tends to produce variety quickly:
- **Different places, different pressures.** Patches or bands where different food channels are richest (you have 4 channels),
  or a slow moving "season". A single uniform resource tends to give one winner. Structured, uneven environments split populations into
  specialists quickly. The best-known lab example is bacteria in an unshaken flask diversifying within days, because the surface,
  middle and bottom are different worlds.
- **Limited movement.** If neighbours compete mostly with neighbours, different regions keep different winners. Your globe already has this;
  stronger push costs (speed^2) make it stronger.
- **Interactions between creatures.** Eating others, cross-feeding (one creature's waste is another's food), or crowding effects that favour
  whatever is rare. These make "being different" pay by itself. That is the fastest known engine of variety.
  Your `IDEA-bonds-eating.md` is in exactly this direction.
- **Rare big mutations** on top of small ones (see Q3).
- **Measures** worth recording:
  - Number of surviving lineages (needs founder ID).
  - Diversity of brains and chemistries, e.g. how spread out the a/w recipes are, measured as variance or a cluster count.
  - **"Evolutionary activity"**: which traits stay common for longer than chance would allow. This is the standard ALife way to separate real
    adaptations from noise.
  - Novelty: how often a cluster appears that was not there at day 0.

Practical order for the Owner:
1. Founder ID and the day-0 random-brain test.
2. The competition test.
3. The Phase D ladder.
4. Then, for "interesting", food patches plus creature interactions. Those will give more visible variety than any tuning of founders or mutation.
