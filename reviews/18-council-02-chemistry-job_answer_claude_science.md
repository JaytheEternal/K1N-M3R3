# Council packet 02: Claude Science seat (12/14)
Read: packet.md, IDEA-bonds-eating.md (B1-B9). The docket copy was not re-read; I know it from earlier consults.
Physics facts come from my reading of the code in answers 16-17 (mandatory 1% writes, any absorbed channel = energy, D 0.1, decay 0.1%).
Own correction first: my 16/17 answers treated chemistry as the kin route and never used the bonds plan. That was a framing error, and the
Owner was right to catch it.

## 1. The strongest case AGAINST the current plan
1. **Study A is judged by the wrong job.** Bonds are the planned route to kin bodies: clonal, at birth, with sharing and messages. Judging
   chemistry by *family segregation*, and stopping it if none appears, asks chemistry to do the bonds' job. It would probably fail, because
   in today's world being near kin does not pay (crowding costs, and following lowers the group total). Then a mechanic that could matter
   later gets switched off for the wrong reason.
2. **Today's world gives chemistry no stakes.** With food and detritus gains locked, the forces act on channels 2-3. Those channels are
   only *other creatures' mandatory writes*, i.e. "where creatures are, weighted by how well-fed they are". An evolving gain on them is
   mostly **crowd-following or crowd-avoiding**, and the competition and taxis results say crowding costs. The likely Study A outcome is
   gains drifting toward ~0 or toward mild repulsion. That is a null that says "no stakes yet", not "chemistry is useless".
3. **Forces may impersonate structure.** Mandatory writes mean every creature is surrounded by its own diffusing cloud, and because creatures
   gather in forests, channels 2-3 also track *habitat*. Attraction to them can produce clumping (self-trapping) and A/B separation
   (A in forests, B pushed out) that are habitat or self effects, not social structure (Q4).
4. **The order builds the force before the reason for it.** Poison (a direct cost of absorbing someone else's writes), eating (prey and
   predators to find or flee) and bonds (kin worth finding) are what give a chemical *signal* value. Building and judging forces first
   tests them in the one world where they matter least.

## 2. My view
Chemistry and bonds do **different jobs**, and the plan should say so:
- **Bonds = touch-range, private, kin:** bodies, sharing, messages.
- **Chemistry = long-range, broadcast, anonymous information plus movement coupling.** It is how a creature or body knows what is *beyond
  touch*: where others have been, where strangers or poison are, where prey went, which ground is taken.

So chemistry is a **complement** to bonds, not a prerequisite. It becomes *essential* with poison (avoidance), eating (finding prey, fleeing
predators) and the optional B1 glue-match bonding (finding compatible partners). Its primary yardstick should be **"is chemistry under
selection?"**, not "does it make kin structure?". Gate 1 still makes sense: it asks whether this field can carry spatial information that moves
creatures at all, and that holds on every route.

## Q1. The right primary yardstick for Study A
**Primary: selection on the chemistry genes.** This is the same machinery as the brain gates, and it does not depend on bonds:
- per seed, the population-weighted mean of g2 and g3 over time, compared with the **gains-scrambled arm** (scrambled at birth, so no inheritance);
- plus a **self-attraction index** per lineage, sum over c of g_c x w_c (normalised): does a lineage come to follow or flee *its own kind's writes*?
- **Read:** chemistry is under selection if the force-on arm's gene means move away from their start in the same direction in >= 5/6 seeds,
  and beyond the scrambled arm's drift.

**Secondary, describing what chemistry is *doing*** (report all; none is the gate):
- trail response (twin-style: flip one channel's slope, measure the push);
- **segregation within forest squares only** (conditional on habitat, so habitat sorting does not count as social sorting);
- Morisita and cluster lifetime vs force-off;
- forest occupancy;
- dispersal (mean squared displacement per lineage);
- population.

## Q2. If Study A finds no kin structure: stop or wait?
**Wait, don't stop.** Under the yardstick above, a null means "no stakes yet". Keep forces as an **off-by-default setting** and re-test them
inside the first world that gives chemical signals a payoff: poison first, then eating, then bonds with the glue-match toggle. Chemistry is
**independent of clonal bonds** (B1 root), **a complement** to bodies (between-body information) and **a prerequisite only for glue-match
bonding** (finding a matching stranger needs a long-range signal).

## Q3. Order
| order | risk |
|---|---|
| current: Gate 1 -> Study A (forces) -> poison -> brain v2 -> bonds -> eating | Study A runs in a world with no stakes; the likely null gets misread |
| **recommended: Gate 1 -> poison study (forces off) -> Study A in the poison world -> brain v2 -> bonds -> eating** | two mechanics in one world (mitigated: poison is studied alone first); a harsh poison world could crash populations, so calibrate first |
| bonds before Study A | the biggest build; chemistry waits weeks; kin proximity pays only once sharing works |
| brain v2 first | brains studied in a world whose physics is still changing (the Owner already rejected this) |

Poison gives the force a reason: avoiding a stranger's writes now saves energy. Territory and segregation then have a **direct fitness
pathway**, with no kin selection needed.

## Q4. False structure from mandatory writing, and the control for each
| false structure | mechanism | control |
|---|---|---|
| **Self-trapping** | A creature attracted to its own write channel feels its own diffusing cloud (10% per neighbour per step) and sticks in place. Families clump by birth proximity + stickiness. | **Gate 1: an A-only preset** (one type, self-attracted) vs k = 0, comparing **dispersal (MSD)** and segregation. Study A: per-lineage MSD and the self-attraction index vs the scrambled arm. |
| **Self-repulsion runaway** | Negative self-gain: creatures flee their own cloud and disperse fast, lowering crowding | MSD and speed per lineage; population |
| **Habitat shadow** | Writes are highest where well-fed creatures crowd (forests), so channels 2-3 track habitat. A is pulled into forests and B (repelled by ch2) is pushed out: "segregation" by habitat. | **Segregation within forest squares only**, plus forest occupancy per type; the habitat-conditional local null |
| **Energy shadow** | Rich creatures write more (1% of energy), so gradients point to the well-fed, i.e. to food | Same as habitat; also compare with a food-gain-only reference (smell arm) |
| **Birth proximity** | Children are born next to parents | Local (block) null; the force-off arm |
| **Density change** | Forces change survival, and so crowding indices | Morisita (density-corrected); report population per arm |

## Q5. Conflicts and likely waste
- **Gene layout:** poison signs (Study B), glue types (B1 toggle) and maybe valve genes (B2 before brains) are all per-creature inherited
  numbers. Design CH1's gene buffer as **one "chemistry genome" block** with room for gains + poison signs + glue (versioned, ceil(F/4) words
  per field), so poison and bonds do not each force a re-layout.
- **B6 springs + chemistry forces:** both add to velocity. Fix one integration order now (brain/smell push + chem push + spring force, then
  one clamp) and write it into CH1's spec, so bonds don't have to reorder it.
- **Study A as specified around kin segregation:** don't build its analysis yet. Rewrite it around gene selection (Q1) and run it in the
  poison world (Q3).
- **Brain outputs 4-7** (modulating writes) stay as planned. Mandatory writing as the base "tax" plus brain modulation on top is consistent with bonds.
- No conflict with B8 eating ("who is in my square" is touch-range; chemistry is the longer-range layer).

**Falsifiers for my view:**
- Gate 1 shows no k moves A and B apart, or only via habitat/self effects. Then chemistry's spatial-information role is weak on this grid,
  and the poison-first order matters less.
- Study A in today's world shows strong consistent gene selection. Then my "no stakes" concern is wrong, and the current order is fine.
