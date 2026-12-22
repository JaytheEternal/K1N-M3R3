# Neural Kimchi, read again (12/22/2026)

Claude's notes on Fraser Price's posts ([@fraserpricee](https://x.com/fraserpricee)), read against the size study's early result: specialist waste eaters (g1, g3) fade while waste eating stays. Posts are paraphrased. Fraser's code is not public, so none of it can be checked. Nothing here is decided: the ideas at the end are Jay's to pick or drop.

**How it was read:** keyword searches of the account plus threads from July to December, and stills from two videos (the July predator clip and the E. coli clip). This was not all 2,209 posts, and videos were sampled, not watched through. The sim changed between July and December, so a July rule may not hold in December.

## What Fraser says

| Topic | Fraser's statement | Post |
|---|---|---|
| Eating | "Chemistry" is a mutated rule per creature: absorbing the field can add or remove energy and push or pull. What feeds one may harm another, so it is a tradeoff | [Nov 7](https://x.com/fraserpricee/status/2119045063170744786) |
| Food | Sunlight enters from random, shifting sources | [Nov 7](https://x.com/fraserpricee/status/2119045018296222163) |
| Contact | Creatures never touch directly; everything goes through a 1000 x 1000 x 32 field | [Nov 7](https://x.com/fraserpricee/status/2119044972389216331) |
| Eating others | Absorbing can be + or - depending on the cell, and cells can eat each other. Aging rates evolve. Food can be seasonal | [Dec 7](https://x.com/fraserpricee/status/2130063565889667287) |
| Predators (July version) | "Organisms" give off heat that kills the weaker swarms under them, and harvest more than by feeding on the field directly | [Jul 9](https://x.com/fraserpricee/status/2075243083579445331) |
| Brain size | Creatures start at about 1k-30k parameters; the size varies widely and settles near 10k on average | [Nov 7](https://x.com/fraserpricee/status/2119045200131801370) |
| Brain size, later | 10k-50k, 20k on average, and the architecture evolves | [Nov 29](https://x.com/fraserpricee/status/2127175114878062938) |
| Brain shape | Mutation can add memory, layers and parameters, and change the senses | [Dec 6](https://x.com/fraserpricee/status/2129599283108483424) |
| Copying | A creature can spend energy to copy itself with fewer mutations | [Dec 6](https://x.com/fraserpricee/status/2129598532319654324) |
| Body size (July version) | With a high upkeep relative to size and small shifting food patches, small creatures, lattices and sharing won | [Jul 8 thread](https://x.com/fraserpricee/status/2074902543553929266) |
| Bonding (September version) | Bonding, sharing and fighting were listed as actions | [Sep 16](https://x.com/fraserpricee/status/2100357688613908707) |
| Multicellular "fish" | Not coded; they appear because they help their cells persist | [Dec 7](https://x.com/fraserpricee/status/2129943442667262031) |
| Different cells together | Different behaviours mix and quickly form lasting symbiotic structure | [Dec 7](https://x.com/fraserpricee/status/2130012477933179139) |
| Control | Without selection, or without heredity, the structures do not appear | [Oct 16](https://x.com/fraserpricee/status/2111035939560587321) |
| Harder strips | Ten strips, each costlier to live in; the last needs 10x better energy efficiency. The jump from 1x to 10x is too big in one step, so the population climbs strip by strip | [Dec 22 thread](https://x.com/fraserpricee/status/2135431880346615949) |
| Variety | Tried "diversity regularization" and got more variety. The post does not say how it works | [Nov 12](https://x.com/fraserpricee/status/2120817875539689550) |

**Not found:** any count of food specialists over time, any claim that they last or vanish, any trait that was lost and came back, or whether a bigger brain costs energy by itself.

## Compared with Kinmere (Claude's inference)

1. **Specialists.** In Fraser's world a wrong food can hurt. In Kinmere with harm off, a mixed diet only splits a fixed eating budget. Consult 14 found that selection, not random drift, made our mixed eaters, because nothing makes a pure diet pay. That fits the size study, but it does not show that Fraser's specialists last.
   - Harm alone is not the fix. In our D4 runs, harm at 1/4 cut g3 further, and mixed eaters rose at 1/64 and 1/16. That rise was mostly g1 creatures losing the label, and a mixed diet gave no net protection at any one place. Fraser's harm is tied to what a creature absorbs; ours falls on creatures for the wastes around them, by diet.
2. **Different places.** In the E. coli clip, different colours hold different strips. If colour means behaviour there, as Fraser said of another clip, places of different difficulty may keep different types alive. Kinmere has forests and day and night, but no lasting ladder of harder places.
3. **Traits coming back.** Fraser's creatures "spawn randomly" as well as divide. If that goes on all run, lost types can re-enter from outside. Ours can only return by mutation from what is alive. Jay already approved a "random new life" dial for controlled use (docket, 12/12). It would be a different route from a great-grandparent's trait resurfacing.
4. **Brain size.** Fraser's average did not fall to the bottom of its range. In our study some guilds average 4-5 units at the 20% cost, where 4 is the floor. The two are not directly comparable: Fraser does not state a brain cost, and the 10k and 20k averages come from different set-ups.
5. **Bonding.** Grouping can appear without bonds, through field forces. Our bond study compares bonds with no bonds in worlds where chemistry forces are off, so it will not tell us whether bonds beat field-made groups. The July result (sharing won when upkeep was high and food was patchy) differs from our small model, where always-open valves cost births.

## Ideas for Jay to decide
Jay decided on 12/22 to fix the takeover by mixed eaters before bonding, so A and B matter first.
- **A. A price for mixed diets.** Same saved worlds, one new dial: eating many foods is less efficient. Question: do g1 and g3 then last? This is the most direct test of the clue. It changes the science, so it would go to Claude Science first.
- **B. A ladder of harder places.** Bands with rising upkeep. Question: do different types hold different bands?
- **C. A field-forces world beside bonding.** Question: do bonds add anything beyond field-made groups?
- **D. Paying for careful copying.** Creatures choose how much to mutate. Interesting, but the least connected to today's question.
