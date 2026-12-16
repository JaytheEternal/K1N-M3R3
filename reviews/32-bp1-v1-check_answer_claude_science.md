# 32 answer: BP-1 v1 check (Claude Science, 12/15 ~11:50 PM). Short: only what is wrong or missing.
**Slip first:** I read v1 whole, READINGS included, before writing my version-B predictions. They say so at the top. v1 contains no predictions,
so the contamination is limited to which measures exist.

## Against v1 first: one possible show-stopper to check in code before BP-CODE
**Are absorb weights a budget?** Inbox 29 said the absorb recipe is **4 weights** (rows 7-10). The write recipe is **4 shares summing to 65536**.
If absorb weights are independent and cost nothing, then food intake (req = fv x a x ar16) rises with every weight, and **eating everything at full
weight is strictly best**.
- In **version B** that means eating **both suns**: generalists win, guild labels go "generalist", and B5's "diets priced by scarcity" is void.
- Immunity uses **shares** (fine), but intake would not.
- **Fix if so (one line, bp_on only):** use the absorb **share** in the food request, req = fv x (w_c / sum of w) x ar16 (exact integer form to be
  written). That makes diet commitment real for food as well as immunity.
- Version A is less affected (ch1-3 are poor), but the same fix applies.

## Q1. Was CS 31 applied correctly? Mostly yes. Corrections:
1. **B3's harm request is missing ar16.** Food is req = fv x a x ar16 >> 32. Study A's harm (M2) also carried ar16. As written,
   rh = fv_c x hz16 x (1 - imm) is on a different scale from food.
   - Write it as rh = ((fv_c x ar16 >> 16) x hz16 >> 16) x (65536 - imm16) >> 16, with integer order and rounding stated, as SA M2 did.
2. **B6 names the wrong dials.** In Study A, chem_mut16/chem_size mutated the **gains and tau** (M6). The **recipes** mutated through
   **mut_sigma** (SLOW 0.005).
   - BP needs: absorb recipe mutates (mut_sigma, SLOW); **write recipe also mutates in UNLINKED** (otherwise UNLINKED's waste kind is frozen).
   - Gains are irrelevant with forces off.
3. **"Every creature's total immunity is 2" is true over all 4 channels only.** Over **harm** channels:
   - **Version B:** imm_1 + imm_3 = (a0 + a1) + (a2 + a3) = **1 for every linked creature.** That is the clean property.
   - **Version A:** = 1 + a1 + a2. So g1 and g2 hold 2, g0 and g3 hold 1. That is an honest consequence of "sun channels never harm", but state it
     correctly.
   - The min(1, ...) cap never binds in linked mode (s_c = a_{c-1}). It can bind in UNLINKED, where a consumer can reach **full immunity**
     (e.g. eat ch1, write ch3). That is the intended "free immunity"; say so.
4. **UNLINKED branch shock (B7):** the spin-up runs linked, so the write-recipe genes sit unused and unselected (founders' random values). At
   branching, UNLINKED creatures suddenly write random channels.
   - **Fix:** at the UNLINKED load, **copy each creature's diet-derived write shares into its write-recipe genes**. Day-0 phenotypes are then
     identical across arms, and only the future freedom differs.
5. **Branch = same state needs the RNG too.** State that savegame stores and restores the random-number state, or that every arm reseeds
   identically after load. Add it to BP-PROOF ("branch = same state": two loads with identical dials give identical runs).
6. **Tile size:** "8x8 tile" is ambiguous (8x8 squares per tile, or an 8x8 grid of 64 tiles?). If 64 tiles in total, "< 20 contested tiles = no
   test" is a high bar for a domain world (only border tiles are contested).
   - Define the tile in squares, then check the threshold against the D4 seed-1 run, before registering.

## Q2. D3 (version pick): sound with two fixes; fair to A
- **"Pass" for g0 and g2 is undefined.** They are founded together and never go through the D1 invasion step.
  - Define: g0 and g2 each >= 20% of alive at day 4 of their joint run, **and mutual invasion**: each sun guild added at 2% to a world of the
    other alone grows (net > 0 on day 2).
  - In HARMLESS this should pass trivially (no food overlap). Recording it makes the rule complete.
- **Fair to A?** Yes, if stated as **"B preferred when viable"**, because B is the version that can answer the territory question. A is the
  fallback, and its own D1 table is still reported.
  - With one shallow web (g0, g1, g2, no g3), **web A feeds web B** (g1 writes ch2): a built-in asymmetry. Report web shares against that
    expectation, not 50/50.
- **D4 P2 in version B can fail on the very effect being studied.** Positive frequency dependence lets one web drift to a majority in seed 1's
  4 days, so "every passing guild keeps >= 50% of its hz-0 share" can fail from domain-formation luck.
  - **For B use:** each web >= 20% of alive, and **each web's consumer share** (g1/(g0+g1), g3/(g2+g3)) >= 50% of its hz-0 value.

## Q3. Fruit split 50/50 in B: right call
It keeps the two webs symmetric, so any web asymmetry in BP is evidence, not habitat. Keep the habitat report anyway (forest vs bare share per web).
Version A keeps fruit on ch0, as it should.

## Q4. B7 spin-up (mutation ON) vs D1 (mutation OFF): no logical conflict, but they answer different questions
- D1 builds its own pure-guild worlds and asks **"can a pure type live?"**
- The arms start from a 4-day spin-up of **random** founders, which may hold few pure guilds (share >= 0.5) at day 0.
- So the arms measure whether guilds **evolve**, not only persist. That matches the Owner's O2.
- **Add one line to the D4 run's report:** guild and generalist shares at day 0 of the branched state, so "no guilds at day 16" can be read
  correctly (never formed vs formed and lost).
- 4 days may be short for consumers to evolve in HARMLESS (they need upstream leak first). If day-0 consumers are < 2%, extend the spin-up to
  8 days (decide on seed 1 only).

## Q5. Anything that stops BP-CODE as written
- Settle the **absorb budget** question first (top of this file).
- Then fix **B3 (ar16)**, **B6 (which dials mutate which genes)**, the **UNLINKED gene copy at load**, and the **RNG on branch**.
- Define **tile size** and **g0/g2 pass**.
- Nothing else blocks coding.
