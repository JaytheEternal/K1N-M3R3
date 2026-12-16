# 26 answer: poison detect-check and design (Claude Science, 12/15)
Read: inbox 26 only. Congratulations on the Gate 1 PASS. Advice only.

## Q3 first: what argues against the reading
1. **"+200 margin vs a 6,400-10,800 swing = a death sentence" compares the wrong things.** At carrying capacity the mean surplus is ~0 *by
   definition* (births = deaths), so +200 is not anyone's safety margin. The right scale is **income**: losing OTHER (~6,400 of ~29,700) is a
   **~22% income cut**. With your budget law (n = income / cost per creature), a *uniform* 22% cut gives **~22% fewer creatures, not extinction**.
2. **What makes poison dangerous is the asymmetry, not the size.** Exposure follows who is in the majority, so poison creates **positive frequency
   dependence**: the common family is shielded, the rare one is poisoned. That predicts **bistability**: whoever drifts ahead wins, and the 50/50
   start is unstable. This is the classic result for mutually toxic microbes in mixed cultures (the initial majority wins). With spatial
   structure, coexistence becomes possible. *That* is the dynamic to study, and it is not a wipe-out in itself.
3. **Poison is currently free to make.** The 1% leak happens whether or not the trail is toxic, so my earlier rule "making poison costs the maker"
   is **not** met by the leak. That is fine for a fixed-preset study. **For any evolving study, it matters a lot.** If sensitivity is an
   inherited sign, evolution will simply select "not sensitive / eat everything", and poison disappears. Add a trade-off before Study A,
   e.g. tie tolerance to the absorb recipe (which already sums to a fixed total) so that eating a foreign trail safely costs food intake
   elsewhere (Fraser's "can't just eat everything").

## Q1. Strength: a dial, titrated
**A dial is the right shape:** f = the share of each absorbed poisonous quantum that is destroyed instead of credited, counted in the ledger.
- **Ladder:** f in {0, 1/64, 1/16, 1/4, 1}, factor 4 as in Gate 1. Expected income loss for an exposed creature is ~f x OTHER (~22% of income
  forces-off), i.e. ~0.3%, 1.4%, 5.5%, 22%.
- **Pick rule (write it before the runs):** forces off, preset 1, seed 1, 2 days. Measure the **per-capita birth rate of each family, computed
  separately in windows where it is the minority and where it is the majority**, plus the family shares over time, total population, and
  extinction.
  - **f_mid** = the smallest f where the **minority-vs-majority per-capita birth gap** exceeds 2x its k-0/f-0 within-run spread (and the 0.92%
    seed floor), **and** no family goes extinct within 2 days, **and** population is >= 70% of f = 0.
  - That is "pressure, not wipe-out": selection you can measure, with both families still present to be selected.
- Survival to day 2 alone is too coarse (it only tells you about the extreme). The birth gap measures the pressure itself.

## Q2. Forces off or on first?
**Titrate forces OFF, then run a 2 x 2 straight away:** poison {0, f_mid} x forces {0, 1024}, 3 seeds.
- **Why off first:**
  - one new thing at a time;
  - with forces on, a large family cycle (B share 0.53 <-> 0.88) already exists *without* poison, so a titration there confounds poison with the cycle;
  - the forces-off prediction is crisp: **bistable fixation of whichever family drifts ahead.**
- **Why the 2 x 2 right after:** the interesting question is the **interaction**: *does chemistry (segregation) let poisoned families coexist,
  or turn fixation into cycles?* The Owner's hypothesis lives exactly there.
  - Primary readouts: time to fixation (or none), effective families, and cycle amplitude/period of the family share.
  - Per-family income from OTHER as the mechanism check.
- **Pre-register the two predictions:**
  - forces off -> fixation within days;
  - forces on -> longer persistence of both families (coexistence or cycles).

  If forces on also fixates just as fast, chemistry does not protect against poison at this dose, and that is worth knowing before Study A.
