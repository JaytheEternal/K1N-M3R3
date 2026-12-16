# 31 predictions: BP-1 (Claude Science, 12/15 ~11:25 PM), written BEFORE reading proofwork/spec-BP1.txt
Read before writing: inbox 31 only (sun on ch0 only; ~1% of energy written per step), plus my own answers 29 and 30.
Assumed design (my consult-29 BP-1): ring eat i -> excrete i+1; harm from c on x ~ hz x tox_c x (1 - s_c(x)); eaters of c are also hurt;
sunlight itself is NOT toxic (whatever F1 picks). Guild g = argmax absorb weight. hz at a middling value.

## The structure I expect: a trophic pyramid, not a ring of equals
Only guild 0 (eats ch0) gets sunlight. Guild 1 lives on guild 0's leak (ch1), guild 2 on guild 1's leak, and guild 3 on guild 2's leak, which goes
back into ch0. Each link passes on only the leak, minus decay and diffusion losses, so each guild is much smaller than the one feeding it.

## Per arm (day 16, daily means, SLOW)
- **BP**:
  - Guild 0 holds **60-85%**, guild 1 **10-30%**, guilds 2+3 together **< 5%** (near the mutation floor).
  - ch1, the abundant by-product, harms guilds 2 and 3, so they are shut out of guild-0 ground.
  - Guild 1 persists only while its ch1 food beats its ch1 contact harm. **Guild 1's share falls as hz rises.**
  - **Diet breadth: narrowest of all arms** (immunity rewards pure producers).
- **HARMLESS (hz 0)**:
  - The **largest guild 1** (no harm cost), guild 2 small, guild 3 trace. Guild 0 still the majority.
  - **Broadest diets**: generalists eating ch0 + ch1 do well.
- **UNLINKED (free write recipe, same harm rule)**:
  - Writing channel c gives immunity to c at no extra price, so write recipes converge on the **locally dominant harmful channel**. Harm then fades.
  - Diet guilds end up close to HARMLESS, with **weaker zonation and territory hold than BP**.
- **NO-IMMUN (everyone harmed by everything)**:
  - Harm acts as a density tax. **Guild 0 >= 90%**; guilds 1-3 near the floor (guild 1 pays twice). Lower population than BP.
- **PERMUTED ring (0->2->1->3->0)**:
  - The same graph with labels moved, so **shares by trophic position match BP within seed noise**.
  - Any difference measures channel-specific physics (decay, diffusion, chemistry gains), not the ring.

## Space and time
- **Zonation:** guild 1 lives **inside** guild-0 areas, densest where guild 0 is densest (forests, lit core): nested, not banded rings.
  - The adjacency of guild i+1 to guild i beats a label shuffle for the pair (0,1) in BP and HARMLESS. That is trivially true because guild 1 can only
    eat where guild 0 writes.
  - For pairs (1,2), (2,3), (3,0): too few creatures to test.
- **Territory hold:** **high in every arm and not informative.** Guild 0 is the majority on almost every tile at every dawn.
  - Only on tiles where >= 2 guilds are each >= 20% would hold tell the arms apart. I expect few such tiles.
  - **My consult-29 prediction 4 (BP territories beat the daily ratchet) probably fails** with sun on ch0 only. There are no balanced guild-vs-guild
    territories to hold.
- **Cycles:** no global ring cycle. CYCLE (>= 3 of 4 pairs lagging in ring order) **fails in every arm**.
  - **Guild 1 lags guild 0 by hours each day** (dawn boom of guild 0, then leak builds, then guild 1 grows). This is a **diurnal lead-lag present in
    HARMLESS too**, an artifact of the sun, not of chemistry.
- **Sun tide:** guild 1's share swings within the day, opposite to guild 0's, peaking in late day or early night.

## What would surprise me (and would mean the ring matters)
- Guild 2 or guild 3 >= 10% on any seed.
- Guild 1 >= guild 0 anywhere at tile scale for more than a day.
- A lead-lag beyond the pair (0,1) that HARMLESS does not show.
