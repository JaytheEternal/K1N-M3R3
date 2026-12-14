# 16 answer: the council's critique of chemistry v1, as its author (Claude Science, 12/14)
Read: inbox 16, packet.md (not re-read), deepseek-council.md and gemini-council.md in full, gpt-council.md (sections + its final plan).
Code checked: globe_cpu.py (absorb / write / move), field_globe.wgsl (diffusion, decay), particles_globe.wgsl rel_sense.
The council did its job: it found real holes in my plan. Two of its premises, though, are wrong about Kinmere's physics (Q1, starred).

## Q1. Accept / reject / modify
| critique | verdict | why |
|---|---|---|
| Food trap: gain_0 > 0 re-invents smell | **ACCEPT** | Lock gain_0 = gain_1 = 0 in study (a). Channels 2-3 are filled *only* by creature writes, so they are the clean "social" channels. No extra foraging arm is needed once they are locked. |
| Family null from a global shuffle | **ACCEPT** | Use a local null (permute labels only among creatures within ~2 squares, which keeps occupancy and abundance). The force-off arm stays the main comparator, since birth proximity is identical in both arms. |
| Co-movement faked by a shared gradient | **ACCEPT** | Drop it from the read rule. Report it only, residualized against the velocity the field would predict. |
| Physics first (toy / validation / signal calc) | **ACCEPT, all three** | Gemini's fixed-phenotype toy is the best gate, GPT's known-gradient check becomes the unit proof, and DeepSeek's signal calculation is answered from the code in Q2 (the signal is not weak). |
| ★ "Writing has no payoff, so selection purges it" (DeepSeek, Gemini) | **REJECT on the facts** | In Kinmere, **writing is mandatory**: every creature writes 1% of its energy every step (write_frac, fixed). Lineages only evolve the channel *mix* (the w recipe), so writing cannot be purged. And absorbing **any** channel gives energy (by recipe a), so writing into channels 2-3 **feeds whoever absorbs 2-3**. That is a real kin pathway: if a lineage's write mix matches its own absorb mix, kin feed kin. This is the "fitness pathway" DeepSeek asked for, and it should be written into the pre-registration. |
| ★ "Channels 2-3 have zero metabolic effect" (Gemini) | **REJECT** | Same reason: they carry written energy, and absorption of them is income. |
| Poison earlier / judged separately | **MODIFY** | Keep (a) first (Gate 1 answers it in a day), but judge poison in **its own study with forces off**, then combined. |
| Inheritance-scramble control (GPT) | **ACCEPT** | The cleanest test of "lineage-mediated". |
| NK ablation (does his structure need forces?) | **ACCEPT as a caveat** | We cannot ablate his sim. Gate 1 is the equivalent test for *our* world. |
| Exactness | **ACCEPT; achievable by construction** | Force = integer gain x integer relative slope x integer k, shifted, clamped. Movement cost is already integer (speed^2 x cm16 >> 28). Forces never move energy. |
| 4 seeds, 4/4 | **MODIFY** | 6 paired seeds, an exact sign-flip test, >= 5/6 in the predicted direction. |
| Generations not stated | **ACCEPT** | ~25 generations in 8 days (Q2). Selection sorts standing variation within a day (the CT result), so 8 days is enough for sorting, not for novelty. |
| Density control | **ACCEPT** | Report population per arm. Use Morisita (density-corrected) rather than raw counts. |
| Persistence and trait histograms (GPT) | **ACCEPT** | Cluster lifetime, plus g2/g3 and w-recipe histograms over time, so selection is visible. |
| Differential diffusion (Gemini, Turing) | **ACCEPT as an option** | Today every channel shares one D and one decay. Add per-channel D/decay settings, default = today. Gate 1 tests whether structure needs a difference. |
| Self-sensing | **NOTE** | The relative slope uses the 4 neighbours, not the own square, so a creature only feels its own deposit after it diffuses. That is mild, and Gate 1 will show any self-trapping. |
| 8 channels | **DEFER** | Unanimous. |

## Q2. Missing facts (from the code)
- **Diffusion and decay:** **the same for every channel**: D = 0.1 per neighbour per step (each square sends 10% to each of 4 neighbours),
  decay 0.1% per step (stochastic integer rounding). Diffusion is fast: in empty ground, a deposit spreads ~sqrt(0.2 x 1000) ~ **14 squares**
  over its decay lifetime.
  - Where creatures sit, **absorption dominates**: each absorbs absorb_r 0.5 x its recipe share (~0.25), i.e. ~12% of a channel per creature
    per step. At ~4 creatures per square, a deposit lasts ~2 steps and spreads < 1 square.
  - So written chemicals are **local where creatures are and smeared where they are not**. That is good for sensing "who is near", and bad for
    fine membranes.
- **Signal strength (DeepSeek's gate):** **creature writing is about as large as sunlight.**
  - Every step, 1% of all creature energy is written. That is of the same order as the sun's ~6,000 units/step.
  - The ledger confirms it: gross absorption is 1.65-1.87x sunlight (smell-gain days 6-12).
  - So the signal is not too weak. DeepSeek's concern (3) is answered, as its own falsifier stated.
- **relative_slope:** (f(+dir) - f(-dir)) x scale / (f_here + floor), cut toward zero, capped at +-127 (rel_sense). Scale and floor are
  sense-table settings and still need the CPU calibration on a save.
- **Density / generations:** 98,304 squares, ~390k creatures with no brains, so **~4 per square**. Births = deaths ~2.7-3.2 per creature per day,
  so a life lasts ~1/3 day: **~3 generations per day, ~25 in 8 days**.
- **Exactness:** as in Q1. The force is an integer velocity term, and its energy effect goes through the existing integer movement cost.
  Poison adds a "destroyed" integer ledger term.

## Q3. Gemini's fork: forces vs chemistry as a brain sense
**Recommendation: both, in this order:**
1. Gate 1 (physics).
2. Genome forces as a short evolving study.
3. Brain v2 with chemistry senses (the any-channel slope rows, already planned) and outputs that can *modulate* force and writes.

Gate 1 is needed on **either** route: if this field cannot hold structure with hand-set forces, brains sensing it will not build
structure either. Genome forces are not throwaway. They are the brain-free baseline that brain v2 must beat, the same role the
smell played for brain v1.

**The strongest case for Gemini's side:**
- The Owner's goal is brains.
- A cheap, evolvable, brain-free route to movement will be *used* by evolution, and can make brains redundant for movement, as happened
  with smell.
- Chemistry as a sense gives brains real decisions (follow kin when hungry, flee when full), and it avoids building physics that brains must
  later fight or override.

**For the Owner (a values choice):** if he wants **all purposeful movement to come from brains**, take Gemini's route. Forces then exist only
as the Gate 1 physics probe, never in evolving worlds, and chemistry reaches creatures only through senses. If he wants a world whose
**chemistry has its own life**, with brains then adding decisions on top (the Neural Kimchi style), take mine.

## Q4. Revised chemistry v1 plan (pre-registration ready)
**Gate 0: unit proof.**
- Force on a known synthetic gradient: push equals the integer formula exactly, clamped.
- Ledger error 0 with forces on.
- k = 0 is byte-identical to today.

**Gate 1: physics, fixed phenotypes, no mutation** (2 seeds, 2 days, mature forest, smell 0, no brains).
- Two hand-set lineages:
  - A writes mostly ch2 and is attracted to ch2;
  - B writes mostly ch3 and is repelled by ch2.
- gain_0 = gain_1 = 0. Three pre-set k values (low / mid / high).
- **Pass** = for some k:
  - A's segregation is above the local null and above the k = 0 run;
  - cluster lifetime is above k = 0;
  - no collapse: population within 10% of k = 0, and no square above 5x the k = 0 maximum.
- **Fail at all three k** -> no evolving-force study; chemistry continues only as senses (brain v2) plus poison.

**Study A: evolving forces, only if Gate 1 passes.**
- Arms:
  - force off;
  - force on (g2, g3 random at founding, mutated like recipes; g0 = g1 = 0; k = Gate 1's pick);
  - inheritance-scramble (g reassigned at random from the same distribution, independent of lineage).
- 6 paired seeds, 8 days (~25 generations), mature forest, smell 0, no brains, n0 300k.
- **Primary:** family segregation vs the local null, force-on minus force-off.
- **Secondary:**
  - Morisita;
  - median cluster lifetime;
  - largest cluster;
  - g2/g3 and w-recipe histograms;
  - population.
- Report only: residual co-movement, timelapse.
- **Read rule:**
  - *Structure:* primary > 0 in >= 5/6 seeds (exact sign-flip, one-sided as pre-registered) AND Morisita or cluster lifetime above force-off in >= 5/6.
  - *Lineage-mediated:* force-on also above inheritance-scramble on the primary in >= 5/6.
- No calibration retries (k comes from Gate 1).

**Study B: poison, separately.**
- Forces off; poison off vs on; 6 paired seeds, 8 days.
- Same measures, plus effective families and lineage turnover. Then one combined run if both A and B show structure.

**Stop rule:**
- Gate 1 fails: forces stop; go to senses + poison.
- A null: forces stay as an off-by-default setting; run B.
- A and B both null: chemistry v1 ends; brain v2 goes ahead with chemistry sense rows (cheap, already planned).
- In every branch, chemistry's sense rows still go into brain v2.

**Cost:**
- Gate 1: ~12 short runs.
- Study A: 18 no-brain runs x ~6 min ~ 2 h.
- Study B: ~1.2 h.

All fit in overnight slots.
