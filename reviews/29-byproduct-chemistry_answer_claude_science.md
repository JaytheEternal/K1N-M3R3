# 29 answer: by-product chemistry vs the Study A toxin (Claude Science, 12/15 evening)
Read: inbox 29, proofwork/spec-SA.txt (v2, whole), my answer 28. No runs, no code read beyond the spec.
One assumption flagged: I take births to be CLONAL (one parent, whole-genome copy + mutation, as spec-SA M6 reads). If there is any
recombination between parents, Q1 changes (see the note there).

## Q1. Is an unlinked maker + tolerance a two-step valley? (case AGAINST Study A first)

**The case against, at its strongest:**
- Toxin-making is a free-floating gene (w3), not part of how the creature lives. So "maker" is an arbitrary add-on, and its only payoff is
  spite: hurting neighbours, who are partly its own kin.
- M (maker + tolerant) needs two genes set together. A creature with only one of them pays a cost for nothing: X poisons itself, and R pays
  for an antidote nobody needs yet. Building M from scratch is a **two-step valley**.
- At FAST speed, every birth moves w3 and tau separately, so M lineages keep **leaking X and R children**. That is a mutational load that
  falls on makers only.

**Why it still is not a reason to skip Study A:**
1. **Under clonal births, "unlinked" only means "separately mutable".** The genes are still inherited together. Once an M lineage exists, its
   children are M unless a mutation breaks it. Population-genetic linkage (recombination splitting toxin from antidote) does not exist here.
   *If births do mix two parents, the Owner's concern becomes much stronger, and Study A should be rechecked first.*
2. **Study A never asks the valley question.** Founders are random, so M, X, R and S all exist at t = 0 (M7). Study A tests whether toxin-making is
   **maintained** and whether the classes coexist. It does not test whether toxin-making can **originate**. The valley only matters for
   origin, so it is a limit on what Study A can claim, not a flaw in it.
3. **It is the realistic bacterial model.** In colicin systems, toxin and immunity are separate genes carried side by side and passed on together.
   Losing the toxin gene but keeping immunity gives exactly Study A's R class. That **cheater route is the engine of RPS**, not a bug.
   Venomous animals are not resistant "for free" either: self-resistance evolved through separate changes in their own targets.

**Verdict:** the Owner is right that unlinked genes make **origin** hard and put a **mutational load** on makers. But Study A as coded is a valid
**unlinked baseline** for maintenance. Its result is also exactly the control that any linked design needs.

**One cheap addition answers "would evolution ignore it?" directly** (runner side, report-only, from genomes it already reads back):
- **Association** D = P(M) - P(maker) x P(tolerant), and the correlation of w3 with tau, among alive creatures, per daily row.
- Prediction: D > 0 and growing in OFF and ON (selection is linking toxin to antidote), and D ~ 0 in CTRL.
- Also report the **X share** and **X births per M birth**, to measure the mutational load at SLOW vs FAST.

## Q2. Is a diet-linked by-product scheme sound? Simplest version

**Yes, it is sound.** The ledger stays exact because by-products are only **re-labelled leak**. Writing is already mandatory energy moved from
creature to field. The scheme changes only which channel that energy lands in, plus a harm rule that destroys energy (as SA M2/M8 already
does). Nothing new enters the world.

**Minimal design "BP-1"** (one mode switch, off = today):
- **Kind of waste = a fixed world table from the creature's GENETIC diet.** A ring with no fixed point: eating ch i excretes ch i+1 (mod 4).
  Write share on channel j = (absorb weight on channel j-1) / (sum of absorb weights).
  - **So yes: the write recipe stops being its own gene in this mode** (rows 11-14 ignored). If it stays free, nothing is linked.
  - Use the genetic diet, not the realised grants. A waste kind that follows each step's actual meal flips with local conditions, isn't
    inherited, and is hard to prove.
  - No fixed point, so no one eats their own waste.
- **Immunity and harm by kind, decided per absorber.** Channel c hurts creature x by contact with strength
  hz x tox_c x (1 - s_c(x)), where s_c(x) is x's own write share on c (0..1). Pure producers of c are immune to c. Generalists are partly
  hurt by everything.
- **"Harmful to some, beneficial to others" comes out of the ring with no new energy.** Take ch i+1, guild i's waste:
  - **Guild i** (its producer): immune, doesn't eat it. **Neutral.**
  - **Guild i+1:** eats it at 1:1 but is also hurt by contact. **Net food** if its absorb share beats hz.
  - **Guilds i+2 and i+3:** pure **harm**.
- **Exact ledger.** Each creature makes one demand per channel, split into a food part (absorb weight) and a harm part, both through the
  existing fair-share rule. Food grants are credited. Harm grants are taken out of the field and debited from the creature (both counted as
  losses, as SA M8). Every quantum is food or harm, never both.
- **The trade-off (required).** Immunity costs no running energy here. Its price is **diet commitment**: to be immune to c, you must eat c-1.
  That honours the Owner's cost principle as an opportunity cost. If you also want an explicit price, use per-channel food values
  (fermentation-like diets yield less), not a per-quantum make cost. See Q5 trap 2.
- **Keep tau for a later version (BP-2) only.** BP-1 should test the linkage alone.

## Q3. Predictions and controls

**Predictions (BP-1, forces OFF):**
1. **Diets specialise.** The harm rule rewards pure producers, which are immune to the waste piling up under them.
2. **Guild territories with sharp borders and bistable domains.** Mutual fouling between guilds is **positive frequency dependence** (as in
   CS 26-27): the local majority's waste hurts the minority.
3. **Zonation, not RPS.** Guild i+1 lives at the downstream edge of guild i (eats its waste, net positive), giving **banded rings around dense
   patches/forests** in ring order, like layers in a microbial mat.
   - A **succession wave** at a site (i fouls the ground, i+1 moves in, then i+2) can look like a cycle at one point. Measure the winding
     number per site and globally: I expect local W != 0 with global W ~ 0.
4. **Prediction that would distinguish BP-1 from Study A: territories may HOLD across days.** Last night's waste is still on the ground at dawn,
   so the residents (immune) or their downstream partner recolonise first. That is an **incumbency advantage**, and it could beat the daily
   recolonisation ratchet that broke territories in day-8 (CS 28). Study A's toxin has no owner-guild, so it cannot do this.

**Controls (Study A analogues):**
- **HARMLESS (hz 0):** by-products are only food. This separates cross-feeding structure from fouling. *(= CTRL)*
- **UNLINKED:** same harm rule, but the waste kind comes from a free write-recipe gene (today's). **This is the key test of linkage**, and it is
  close to Study A, which is why Study A's result is needed.
- **NO-IMMUNITY:** by-products hurt everyone, producers included. This tests immunity-by-kind.
- **TABLE PERMUTATION:** the same ring with channel labels rotated (two runs). This checks that results don't come from which channel the sun or
  forests feed.
- **SCRAMBLED** steering arm as in Study A, if forces are on (null for avoidance).
- **Frequency-dependence readout** as in CS 26: minority vs majority per-capita birth gap per guild.

## Q4. Order

**Run Study A as coded first, with the report-only association line (Q1). Write the BP-1 spec while it runs, and run BP second.**
- **Kept:** Study A is coded, proven (A1-A9, fix round underway) and cheap (titration + ~2.5 h GPU). It answers the maintenance/RPS question
  against the Kerr literature. It is also BP's **UNLINKED control**, so it would have to run eventually anyway.
- **Gained:** a clean two-step comparison of the **same harm physics, unlinked then linked**. That separates "toxins" from "linkage" as causes.
- **Cost of replacing Study A now:** new spec, code and proof before any evolving-chemistry data exists. A BP result would also have no
  unlinked baseline to compare against.
- **One thing would change my advice:** if births mix two parents (Q1 note), run a linked check before trusting Study A's verdict.

## Q5. Where "by-product" can be a trap
1. **The designer picks the result.** The table fixes the interaction graph, and a cyclic harm table gives RPS by construction. Choose the table
   by a stated principle (the uniform ring above), pre-register it, and run the permutation control.
2. **Free chemical warfare.** Writing is mandatory and its kind follows diet, so fouling costs nothing extra. That is the strongest positive
   frequency dependence there is. Together with the daily ratchet, it gives **one guild takes all** (CS 26 already warned that free poison
   needs a trade-off). The diet-commitment cost and the "eater is also hurt" rule are the trade-offs. Check in the titration that **no guild is
   best everywhere** (per-guild births at the start).
3. **Sun-channel monopoly.** If sunlight enters only some channels, the guild eating them is the only primary producer and the rest are
   scavengers on leak. Check which channels the sun and forests feed before choosing the ring orientation. The permutation control then
   shows how much this matters.
4. **Immunity by kind is coarse.** With 4 channels there are at most 4 guilds. Inside a guild, anyone with the same diet is immune, so there is
   no within-guild cheater and fewer evolutionary moves. Expect **ecology (zonation) more than evolution**. That is fine, but don't sell it as
   coevolution.
5. **Built-in pressure to specialise.** The (1 - s_c) rule punishes generalists. Report diet breadth in HARMLESS too, so specialisation caused by
   the rule isn't read as an emergent result.
6. **On Neural Kimchi:** I agree with the Owner. Soundness over imitation. A per-absorber valence with an exact ledger is a defensible
   reading of "absorbing can change energy either way", whatever NK does inside.
