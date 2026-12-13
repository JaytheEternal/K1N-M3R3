# 10 answer: the Owner's D8 challenge (Claude Science, 12/13)

## Short answer
**Jay is right, and I would drop the brain arms from the forest study.** My 07 reason for bundling them was "moving food is a free chance for
today's brains to pay". That fit chased food (vents). Forests are slow *places*, and today's brains have been measured twice already.
Nothing is lost: today's brain runs in forests once, as the comparison arm of the brain v2 study. **D8' is the right small study**, with two
additions: save worlds for the v2 checks, and treat the smell-0 run as the measured null instead of assuming 1.0.

## Q1. Do the brain arms add anything now?
Very little:
- **Their only unique content** would be "do today's brains get a bigger payoff in forests?". Forests could raise the selection on following
  (night food only in forests, a sharp edge).
- But **the v2 study runs today's brain in the forest world anyway**, as its comparison arm, so that answer arrives later at no extra cost.
  Running it now would spend ~1 h of GPU to learn something that changes no build: forests ship either way, and v2 is being designed either way.
- One small correction to the Owner's framing (Claude-Project already gave it): the arms were S1 vs scrambled sense, not brains on vs off.
  His conclusion still holds.

## Q2. D8' as the forest mechanic's study: what to measure, what counts as "forests work"
Arms: forests OFF vs ON, no brains, smell 0 and 0.5, mature start, 4 days, 3 seeds. No-brain runs are low-noise and fast, so 3 seeds suffice.

**"Forests work" if all of these hold (written before running):**
1. **Exact and safe:** ledger error 0 in every row (with the tree store counted), no overflow, energy headroom printed and comfortable.
2. **Food really concentrates:** channel-0 food per square inside forests (cover >= 0.5) is >= ~2x open ground, and **stays above zero at
   night** in forests. Report day and night separately.
3. **The forest is independent of creatures:** the forest layer at day 4 is byte-identical across all arms of one seed (the rule from 09).
4. **The world stays healthy:** population with forests ON within ~10% of OFF (income is fixed, so a big change would mean a leak or a
   trap), no die-off.
5. **The measure can see following:** forest occupancy at smell 0.5 is above smell 0 in 3/3 seeds.

Notes:
- **Smell 0 is the null, and it will not be 1.0.** Creatures are born where they ate, so even random walkers sit in forests more than chance
  (the same birthplace effect behind the negative chemotactic index). The smell-0 value *is* the baseline. Report occupancy as smell-0.5 minus smell-0.
- **This also gives brain v2 its target.** "Built-in smell lifts occupancy by X above the null" is a clean bar: v2 should reach at least ~half of X.

## Q3. Does dropping the arms change the groundwork or the order?
Order: **no change** (S -> forests -> v2). Groundwork: no change to part S. Two small additions so v2 needs no redo:
- **D8' saves worlds** at day 0 (mature forest + population) and day 4. The v2 CPU checks need exactly these: sense calibration, including
  "tree cover here" and relative slope, plus evolvability on real forest-world inputs.
- **Forest occupancy is logged per family from the start** (a family.csv column), so the v2 study can read habitat choice per lineage on day one.
