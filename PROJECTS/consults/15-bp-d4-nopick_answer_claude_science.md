# Consult 15 answer: D4 v1.4 NO PICK (Claude Science, 12/17)

Computed on Jay's PC (Claude Science, device kernel) from runs/bp-d4-v14/{seed02,seed1,spinup,hz*}.csv, d4.json and
branch.npz (day-0 save, 387,578 alive). One-step budgets recompute p_demand / p_grant / bp_harm (particles_globe.wgsl)
exactly on the save, per hz (fair share, energy-cap trim, linked immunity). Spec and code unchanged. One seed only.

## Short answer
The P2 vs P3 tension is real, but it is built in by two design choices, not by a threshold:
 - B2: in version B the only harm channels (1, 3) are exactly the consumers' food channels;
 - B3/B4: a harm grant is taken OUT OF THE FIELD at food scale by every non-immune creature.
So harm in BP-1 B is mostly "the other web destroys your consumer's food". No hz can give P3 (harm >= 10% of food)
without stripping consumers (P2). Pick: (d) a small design change (harm as EXPOSURE: debit the receiver, leave the field),
then rerun D4 only. Not (b), not (c). (a) is the fallback reading if consumers still collapse under exposure harm.

## Q1. Mechanism (why consumers, why g3 first)
One-step budget at day 0 (food granted vs harm, per guild; 'destroyed' = harm grants on the consumer's channel):
| hz16 | ch1 destroyed / g1 eats | g1 direct harm/food | ch3 destroyed / g3 eats | g3 direct harm/food | g0, g2 direct harm/food |
|---|---|---|---|---|---|
| 1024  | 0.063 | 0.035 | 0.093 | 0.019 | 0.076, 0.066 |
| 4096  | 0.256 | 0.144 | 0.384 | 0.079 | 0.294, 0.255 |
| 16384 | 1.060 | 0.600 | 1.630 | 0.333 | 0.999, 0.872 |
- Direct harm per unit food is NOT worse for consumers (sun guilds take more). What consumers alone suffer is food
  destruction: the whole other web (183k non-immune on ch1, 204k on ch3) asks harm from the waste stock that only the
  consumer eats. For g3 that loss is ~5x its direct harm; at 1/4 the other web destroys more ch3 than g3 eats.
- Sun channels (0, 2) are never harm (B2), so sun guilds never lose food this way. Harm therefore always lands on the
  consumer niche: webs simplify to sun guilds. This matches consult 13's check (reading b: harm wastes ch1/ch3 food).
- g3 first: ch3 has more destroyers (204k web A vs 183k web B), g3 is the smaller guild (52.5k vs 73.7k, so a bigger
  destroyed/eaten ratio), and g1 has a second food: every corpse's leftover energy goes to ch1 (move/death code), which
  is why g1 is facultative (D1 note). Asymmetry = g1's detritus + counts, not a bug.
- Acute: at 1/4 g3 falls 52.5k -> 4.3k and g1 73.7k -> 13.3k in the first 179 steps (sun guilds -18%).

## Q2. Is it the finding, or an artefact?
- P3: the 10% bar falls between 1/16 (7.1%) and 1/4 (20.8%); between those rungs the other web destroys
  26-38% (1/16) to 106-163% (1/4) as much waste as consumers eat. P2 for web B fails already at 1/64 (cons_B 0.038 vs 0.093 = 41% of hz 0). A finer ladder cannot help.
- P1 is weak evidence: the gap is negative everywhere (minority tiles out-breed majority 4-9x; expected, since the webs
  eat different sun channels). The 1/64 and 1/16 'passes' (+0.53 and +0.55 of the mean birth rate over hz 0) come only
  from web A (-0.00854 -> -0.00346 -> -0.00281), whose minority births are few (3,890 -> 1,847 -> 374); web B is flat
  (-0.00299, -0.00284, -0.00301). Direction is right (harm hurts the rare web), size is not trustworthy on one seed.
- Baseline is not steady: the spin-up (mutation off) was flat for 4 days (g3 ~53-59k), but in the hz 0 arm, once
  mutation is on, consumers fall too (g3 52.5k -> 11.5k, g1 73.7k -> 32.9k; median max absorb share 1.00 -> 0.68) while
  g0/g2 grow: sun guilds take over the waste niche with mixed diets and keep their sun label. P2 compares two
  transients. Labels hide this; a continuous measure would show it.
- So: the tension IS a result, but a result about the plumbing (harm = field destruction of consumer food), not about
  linked toxicity as such. Registering it as BP-1's answer would over-read it.
- (b) re-scoring the same runs with new P1/P3 after seeing them: not legitimate for the registered pick (forking paths);
  fine only as an exploratory note.

## Q3. Pick: (d) harm as exposure, rerun D4 only
Reason: it removes the confound (harm == destroying the consumer's food) and keeps the question the spec asks (does
linked harm structure two webs). Detect-first (D1-D3) ran at hz 0, so it stands; P1-P3 and the ladder stay as registered.
Proposed spec text (BP-1 v1.5, B4 replaces the harm part; Owner OK needed, it changes the physics of harm):
> B4 (v1.5) HARM IS EXPOSURE. The harm request rh (B3 formula, unchanged) is NOT added to the channel demand and NOT
> taken out of the field. Each step x loses min(rh_total, its energy) (harm_out). The food demand and fair share are
> today's (food only). Ledger: error = total_after - (total_before + sun_in - decay_out - metabolism_out - harm_out
> [+ forest terms]) = 0 every step. Why (CS 15): with field removal, harm on ch1/ch3 destroyed the consumers' food (at
> hz 1/16 the other web destroyed 26%/38% as much as g1/g3 ate), so no hz could pass P2 and P3 together.
Also add (report only, not a gate): per row, mean absorb weight on ch1 and on ch3 per web, so the consumer ROLE is seen
even when labels hide it; and report web-A and web-B P1 gaps separately with minority births.
Cost: BP-CODE patch in particles_globe.wgsl (p_demand / p_grant) + BP-PROOF ledger and harm checks updated (planted
bug: harm still removed from field) + D4 rerun from the same v1.4 save (branch.npz). One local batch.

What would change this pick:
- Under exposure harm, consumers still drop below 50% of hz 0 at the hz where P3 passes -> option (a): register
  "linked harm at a size that matters strips consumers" as the D4 finding, now without the food-destruction confound.
- Under exposure harm, P3 still needs hz >= 1/4 and sun guilds crash (mean n < 0.70 x hz 0) -> harm scale itself is
  too blunt; consider a per-guild P3 (harm / own food, median over non-immune guilds), registered BEFORE the rerun.
