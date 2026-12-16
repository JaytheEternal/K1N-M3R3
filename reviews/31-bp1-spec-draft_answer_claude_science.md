# 31 answer: BP-1 spec v0 review (Claude Science, 12/15 ~11:40 PM)
Order: wrote reviews/31-bp1-predictions_claude_science.md first, from inbox 31 alone. Then read proofwork/spec-BP1.txt (whole). No runs.
FACTS block taken as true. One rough number below is my own estimate from Study A titration values and is marked as such.

## Against the draft first: as written, BP-1 tests a food chain, not guild competition
Sun (and forest fruit) feed **only ch0**, so the ring is a **pyramid**: sun -> g0 -> g1 -> g2 -> g3.
- Downstream guilds don't compete with g0 for food. They live on its 1% leak.
- **GUILDS (>= 2 guilds >= 10%) can pass on g0 + g1 alone, and probably passes in HARMLESS too.**
- **TERRITORY-HOLD** will read "g0 holds every tile" in every arm.
- **CYCLE**'s precondition (every guild >= 5%) will almost surely fail, giving "degenerate".
- So the draft could run cleanly and say nothing about the question in its PURPOSE ("do diet guilds form and hold?").
- Also, my own consult-29 predictions 2-4 (bistable guild territories, banded zonation, territories that beat the ratchet) assumed several primary
  niches. With ch0-only sun they mostly don't apply. My 31 predictions say so.

**So decide the question first.** Two honest versions:
- **(A) Trophic version (world unchanged, F1a):** "Does linked harm reshape a food chain (depth, guild-1 share, where guilds sit)?" Readings must be
  pyramid readings (Q6).
- **(B) Competition version, my new option F1e:** **split sunlight equally between ch0 and ch2**, with both sun channels pure food (the F1a rule
  applied to both).
  - This gives **two food webs**: web A = g0 (sun, writes ch1) + g1 (eats ch1); web B = g2 (sun, writes ch3) + g3 (eats ch3).
  - g1's waste (ch2) is web B's sunlight and g3's waste (ch0) is web A's sunlight: benign links.
  - The harmful links run **between webs**: ch1 hurts web B, ch3 hurts web A.
  - Prediction: **bistable web A / web B domains with cross-feeding inside each**. That is the territory question (CS 27), with no tolerance gene.
  - Costs: one world change (sun split in globe_cpu step 1). Forest fruit still drips into ch0, so web A has a forest edge advantage. Either split
    fruit the same way or report it as a known asymmetry.

**My pick:** if the Owner's interest is territories and guild interaction (as CS 27-28 suggests), **F1e for the main study**. Use F1a only if the
question is "what does linkage do to a food chain". Detect-first (Q2) can run both cheaply before the Owner chooses.

## Q1. F1, the sun channel
- **F1b: reject.** Sunlight would poison the sun-eaters and make g3 the only guild immune to the main energy source. Absurd.
- **F1d:** most faithful (harm only from written waste), but a provenance layer per channel is too much code for BP-1. Agreed.
- **F1c (split sun over all 4 channels, harm on all 4): reject.** Each guild's sunlight becomes poison to the others, so the lit world is toxic to
  everyone in proportion to light. Harm then measures "sun everywhere", not by-products.
- **F1a (ch0 pure food): honest and simple. Accept within version (A)**, and use its rule (sun channels are never harm) in F1e.
  - Effect on the ring: the benign link (3->0) is still a feeding link, so the **4-pair lead-lag test still fits mechanically**.
  - But **every pair is a feeding link**, so lead-lag in ring order is expected from feeding alone (HARMLESS has it too). CYCLE must be read
    **against HARMLESS** (Q6).
- **A second rule question the draft doesn't list (call it F5): should eaters of c be hurt by c?** My consult-29 rule hurt them. In a pyramid that
  **taxes the food chain itself**: g1's net gain on ch1 is about 1 - hz. At the ladder top (hz = 1), g1 starves **by construction**, and hz then
  confounds "harm between guilds" with "a tax on eating".
  - **Recommend eater-immune:** immunity_c(x) = min(1, s_c(x) + a_c(x)), using x's own write share and absorb share. A channel then harms **only the
    guilds that neither make nor eat it**.
  - It has a nice property: **every creature's total immunity is 2** (the sum of s plus the sum of a). Specialists concentrate it on two channels,
    generalists spread it thin. **No free defence, no free lunch.**
  - Pure guilds under F1a: ch1 hurts g2 and g3, ch2 hurts g3 and g0, ch3 hurts g0 and g1. Under F1e: ch1 hurts g2 and g3, ch3 hurts g0 and g1.

## Q2. F2, can guilds 1-3 live?
**Rough bound (my estimate):** Study A's titration gives a maker's toxin output of Wm ~2,529 per step and basal ~10,500 per step (from H and tc16).
Makers wrote a quarter or more of their leak as toxin, so total leak L is ~0.24-0.96 of basal B. A downstream guild must earn B + L per creature
from an upstream supply of ~L per creature, with no losses. So:
- N1/N0 <= L/(B + L), about **0.2-0.5**.
- N2 is about that fraction again of N1, and N3 again of N2: g2 <= ~4-25%, g3 <= ~1-12% of g0, **before** decay, diffusion and fair-share losses.
- **g1 probably lives. g2 is marginal. g3 is likely not viable.**

**The draft's detect-first check is the wrong one for a pyramid:**
- **"Every guild >= 5% at day 4" from an equal start** puts 25% of creatures in each of g1-g3 while their food channels are still **empty**. They
  starve during the first hours even if they could persist at steady state. That is a test of the start transient, not viability.
- **"No guild has the highest per-capita births in every habitat"** is the CS 29 trap-2 check **misapplied**. In a pyramid g0 is best everywhere
  by necessity, and that is fine, because downstream guilds aren't its competitors. Coexistence here comes from **separate niches**, not equal
  fitness.

**Replace with an invasion test**, the standard ecological viability criterion. Run it in HARMLESS, mutation off, seed 1:
1. Spin up guild 0 alone for 4 days.
2. For each g = 1, 2, 3 in turn: add guild g at 2% of n, with all upstream guilds already established from step g-1. Measure the daily-mean
   per-capita net growth of guild g over 2 days.
3. **PASS for guild g:** net growth > 0 on day 2, **and** above a starved control (the same guild added with its food channel's writers removed).
4. Separately, the **niche check:** each passing guild has **higher per-capita births when rare than when common** (negative frequency dependence,
   the CS 26 tool turned round).

**If it fails:**
- g1 passes, g2/g3 fail (my expectation): **accept a 2-level study.** Readings use only passing guilds, and the ring test becomes the (0,1) pair
  against HARMLESS.
- g1 fails: prefer **F1e** over a bigger wf16. Raising wf16 changes every creature's economy and Gate 1's calibration. F1e changes only where
  sunlight lands.
- Run the same invasion test in F1e (webs A and B each with sun) before the Owner picks.

## Q3. F3 (diet price) and F4 (start)
- **F3: none.** In a pyramid, diets are already priced by scarcity (downstream channels are poor). A per-channel value v_c is a designer knob that
  could set the winner. Add one later only if a guild wins everywhere by construction.
- **F4: neither option as drafted. Use common-garden branching**, which is Study A's main lesson:
  1. Per seed: random founders, HARMLESS, **mutation on**, 4-day spin-up (lineage sorting finishes in ~2-3 days, CS 30).
  2. **Save the state** and **branch every arm from that same state**.
  3. The founder lottery then cancels exactly between arms of a seed. That keeps the Owner's "no presets in measured arms".
  - If the sim can't save and restore state, the fallback is random founders + mutation-on spin-up per arm, measured from day 4.
  - An equal pure-guild start is the worst choice in a pyramid: mass die-off of g1-g3 at hour 0.

## Q4. hz ladder and pick rule (register before any run)
- **Ladder:** {0 (reference), 1/64, 1/16, 1/4, 1/2}. Drop 1: under the eater-hurt rule it starves eaters by construction, and it is the top case in
  the eater-immune rule. Run on the branched state of seed 1, 4 days, for the chosen version (A or B).
- **Pick rule:**
  - **P1, harm reshapes interaction:** the pooled **majority-minus-minority per-capita birth gap** (8x8 tiles; majority tile = guild share > 0.5,
    minority = < 0.2; guilds that passed Q2) exceeds hz 0's gap by >= 5% of the mean per-capita birth rate. That is ~0.22 births per creature per day
    at the ~4.4/day seen in Study A.
  - **P2, no collapse:** every passing guild keeps >= 50% of its hz-0 share, and mean n >= 0.70 x hz 0.
  - **P3, harm is real:** harm received by non-immune guilds >= 10% of the food they receive.
  - hz_mid = the **smallest** hz passing P1-P3. None passes: NO PICK, report, the Owner decides.
  - Gate on seeds 2-6 only.
- **Logging needed:** per-guild births per tile.

## Q5. Controls
- **UNLINKED = reuse of Study A: not valid.** Study A differs in at least five ways besides linkage: a ch3-only toxin, the toxin not food, the tau
  gene and its cost, a make cost mk16, the (127 - tau) harm form, and no harm on eaters.
  - Any BP vs UNLINKED difference would be confounded.
  - **Proper UNLINKED:** bp_on 1, identical B2/B3 harm, but s_c taken from the **free, mutating write recipe** (rows 11-14) instead of the diet.
    That is one switch (bp_link 0/1). Keep Study A as background only.
  - Expect UNLINKED to be a **"free immunity" world**: writing c is cheap immunity to c. That is exactly what the link removes, so the contrast is
    the right one.
- **PERMUTED 0->2->1->3->0: not a structural control.** With sun fixed on ch0, swapping the labels of ch1 and ch2 maps it exactly onto the original
  ring. Every directed 4-cycle through the 4 channels is the same graph once ch1-3 are relabelled. It only tests whether ch1/ch2/ch3 differ in
  **physics** (decay, diffusion, chemistry-force gains, any leftover channel-specific code).
  - Check that from code. If the channels are identical, **drop PERMUTED** (it saves 5 runs). If not, keep it as a 1-seed check.
  - No other ring makes a useful structural control here: the only other derangement type (two 2-cycles) leaves two guilds with no energy source.

## Q6. Readings: registrable versions, exact nulls, and how BP-1 could fool us
- **GUILD label:** a creature counts in guild g only if its max absorb share is >= 0.5. Report the rest as **generalists**. Argmax alone labels
  0.3/0.3/0.2/0.2 diets as guilds.
- **DEPTH (replaces GUILDS):** the effective number of guilds 1 / sum(p_g^2) at day 16 (passing guilds + generalists). BP vs HARMLESS **and** BP vs
  UNLINKED, paired by seed, same sign on >= 4/5 seeds.
  - Keep "each counted guild >= 10%" as a floor.
  - Say plainly that 4/5 is weak evidence (one-sided sign test p = 0.19; 5/5 gives p = 0.03).
- **ZONATION:**
  - Statistic: the count of occupied neighbour-square pairs (8-neighbour) with guilds (i, i+1), as an observed/expected z-score.
  - **Null: random rotations of guild i+1's map in longitude** (200, fixed seed). This keeps each guild's own clumping and the sun's latitude bands.
    A plain label shuffle breaks clonal clumping and inflates z.
  - Reading: **z(BP) - z(HARMLESS) > 0** on >= 4/5 seeds, for pairs where both guilds pass. (0,1) adjacency is trivially high in any arm with
    feeding, so only the difference means anything.
- **TERRITORY-HOLD:**
  - Only on **contested tiles**: >= 30 creatures, >= 2 guilds (or webs, F1e) each >= 20% at the previous dusk.
  - Statistic: the share of contested tiles whose majority survives the dawn. BP vs HARMLESS and BP vs UNLINKED, paired, >= 4/5 seeds.
  - < 20 contested tiles per run: "no test". Under version (A) I expect this, which is itself informative.
- **CYCLE:** as drafted, plus: **lead-lag pair count in BP > in HARMLESS** (same seed). The 1-day smoothing removes sub-day lags, so the daily tide
  cannot pass as a cycle. With F1a, keep all 4 pairs. With F1e, use the 2 between-web pairs.
- **Missing logs:**
  - A **harm matrix**: source channel x receiving guild (who fouls whom).
  - **Transfer efficiency**: food received by guild g+1 divided by leak written onto its channel.
  - Diet breadth registered as a reading (prediction: BP narrower than HARMLESS).
- **Ways BP-1 could fool us:**
  1. A pyramid read as coexistence (handled by DEPTH against HARMLESS).
  2. The sun's lead-lag read as a cycle.
  3. The founder lottery (handled by common-garden branching).
  4. Mutation-floor guilds at 1-3% counted as niches (handled by the 10% floor and the >= 0.5 label rule).
  5. Generalists labelled as guilds.
  6. The eater-hurt rule starving the chain at high hz (F5).
  7. UNLINKED confounded with Study A's other rules.
  8. Forest fruit on ch0 favouring guild 0 / web A (report habitat splits).
