# 32 predictions: BP-1 version B (+ version A under eater-immune) (Claude Science, 12/15 ~11:45 PM)
**Honesty note:** I read spec-BP1 v1 whole, READINGS included, before writing this. That is a slip against the protocol. v1 has no predictions,
and READINGS only defines measures, so the contamination is about what gets counted, not what to expect.
Written before any D1/D4 run. Assumes: B0 (sun and fruit split 50/50 ch0/ch2), B3 eater-immune harm, B7 branched start, SLOW, hz_mid
moderate. **One assumption that may be false:** intake is priced by diet (absorb weights act as a budget). If absorb weights are free and
independent, see the last section.

## The wiring that drives everything (pure guilds, version B)
- **Web A:** g0 eats ch0 (sun) and writes ch1. g1 eats ch1 and writes **ch2**, which is web B's sunlight.
- **Web B:** g2 eats ch2 (sun) and writes ch3. g3 eats ch3 and writes **ch0**, which is web A's sunlight.
- **Between the webs:**
  - **Producers' waste harms the other web**: ch1 hurts g2 and g3; ch3 hurts g0 and g1.
  - **Consumers' waste feeds the other web's producer** (benign).
- In HARMLESS, g0 and g2 **never compete for food** (different channels). The webs interact only through the global population cap and that
  cross-feeding.

## Per arm (day 16, daily means)
- **BP**
  - **Web shares:** no systematic winner over 5 seeds (the world is symmetric). Per seed the larger web holds **55-75%**. One web >= 95% on
    **at most 1/5** seeds.
  - **Depth inside each web:** the consumer is **15-35%** of its web. g1 and g3 roughly equal across seeds.
  - **Zonation:** **segregated web domains with sharp borders**, because harm creates positive frequency dependence at square level. The
    between-web neighbour z is **below** HARMLESS's (webs avoid each other). Within-web (0,1) and (2,3) adjacency is high in every arm (consumers
    live where producers write).
  - **Contested tiles:** fewer than HARMLESS, mostly border tiles.
  - **Territory hold on contested tiles: 0.75-0.90.** Last night's producer waste sits on the ground at dawn and taxes the invading web, which
    gives the incumbent an advantage.
  - **Between-web lead-lag:** none beyond HARMLESS. CYCLE fails or is "no test".
  - **Diet breadth:** narrowest of all arms. Sun-generalists (half ch0, half ch2) are half-hurt by both harm channels, so specialists win.
- **HARMLESS**
  - Webs **~50/50 and fully intermixed** (every square holds both).
  - Consumer share of each web **20-40%**, a little above BP.
  - Nearly every tile is "contested", and majorities flip by noise: hold **~0.5-0.65**. Zonation z ~ 0 between webs.
  - **Broadest diets:** sun-generalists do fine.
- **UNLINKED (free write recipe)**
  - Writing c buys immunity to c at no price. Consumers can become **fully immune** (e.g. g1 eats ch1 and writes ch3).
  - Write recipes drift toward the **locally dominant harm channel**, so harm fades and webs **re-mix**.
  - Zonation and territory hold between HARMLESS and BP, **closer to HARMLESS**. Diet breadth closer to HARMLESS.
- **NO-IMMUN (everyone hurt by ch1 and ch3)**
  - Harm is a tax on everyone and **does not depend on who is local**, so there is no positive frequency dependence and **no domains**.
  - Webs intermixed like HARMLESS, but the population is smaller.
  - **Consumers hit hardest** (they sit where their food, which is also harm, builds up): consumer share **< 10%** of each web.
  - Territory hold ~HARMLESS.

## Version A under eater-immune (revises my 31 file, which assumed eaters are hurt)
- g1 is no longer taxed on its food. **g1 share rises to about its HARMLESS level (15-35%).**
- g2 is immune to ch2 and ch3 but **hurt by ch1**, the abundant waste, on exactly the ground where its food (g1's ch2) is made.
  **g2 is squeezed below its HARMLESS share.** g3 is hurt by ch1 and ch2: trace only.
- So **DEPTH(BP) < DEPTH(HARMLESS)**: linked harm **truncates the chain at level 2**.
- Guild 0 **55-80%**, g2 + g3 **< 3%** in BP (HARMLESS: g2 maybe 3-8%).
- Territory hold and CYCLE: as in 31 (uninformative or "no test").

## If absorb weights are NOT a budget (free, independent, no cost)
Then **eating both suns at full weight is strictly better** in version B. **Sun-generalists win HARMLESS and UNLINKED**, and in BP they still beat
specialists anywhere harm is low.
- Guild labels go mostly "generalist", diet commitment disappears, and the web structure above does not form.
- I would then expect version B's BP to be a mostly generalist world, with webs only at harm-rich borders.
