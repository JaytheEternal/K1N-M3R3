# Bonding: creatures that join into bodies (design, draft 4)

**REPLACED (12/26):** the plan is now `PROJECTS/bonding/spec-BONDS.md` (draft 9). This draft is kept as history only.

**STATUS (12/22): ADOPTED PLAN, WAITING.** Nothing gets built until the generalist takeover is fixed (consult 26, `PROJECTS/consults/26-generalist-takeover_answer_claude_science.md`), because that decides which world bonding starts from.

Claude, 12/22/2026. Design only: nothing is built and nothing ran on the PC. Builds on `specs/IDEA-bonds-eating.md` (B1-B7) and the docket's plan for bonds. Draft 4 folds in Claude Science's review (consult 25, 12/22). **Jay adopted all of its corrections, 12/22, 2:57 AM ET.** **[SIZE]** marks what waits for the brain size study.

## What you would see
A creature splits, and its child stays attached. That child splits too, and a branching body grows, like a tiny coral or snowflake yeast. The body is pulled along together. If a middle creature dies, the body breaks in two and both halves live on. Creatures that inherit "leave home" stay single, so both ways of living compete in the same world.

## The three choices (all settled 12/22)
| # | Choice | Settled | What changes otherwise |
|---|---|---|---|
| 1 | Who decides to bond at first: inherited genes, or the brain? | **Jay picked this, 12/22:** genes first, brain control as step 2 | Brain from day one is closer to the goal, but random young brains would drop and form bonds constantly, and we could not tell a bonding effect from a brain effect |
| 2 | How do joined creatures feel to move: loose springs, or damped like soft tissue? | **Jay picked this, 12/22:** damped | Loose bodies wobble, and each creature pays full price for the wobble. Damping cuts that cost, which is a small built-in reward for bonding, so we would test it with a control |
| 3 | What if evolution rejects bonding in some places? | **Jay picked this, 12/22:** accept it as a result, then add eating (B8) | We could give bodies a bonus instead, but then we would have chosen the winner ourselves |

**Jay's direction, 12/22 (after the picks):** parent-child bonds alone are too simple for the structured, multicellular creatures we hope for; moving as a group should have some built-in benefit, watched so it never becomes overpowered; and evolution decides, not us. Claude Science calls none of the three picks a mistake.

## From branches to tissue
Parent-child bonds can only ever make branches: no sheets, rings or solid lumps. So they are the first step, not the final form.

| Step | New bond rule | Shapes it allows |
|---|---|---|
| 1 | Parent to child, decided by genes | Branches and chains |
| 1b | Two touching creatures join when their inherited *glue* numbers match | Sheets, rings, solid tissue, layers sorted by glue type |
| 2 | The brain chooses when to join, share and let go | Bodies that react |
| 3 | Messages through bonds | Creatures in one body taking different jobs, like skin and gut |

Close relatives match naturally in 1b. A stranger can evolve a fake match, so cheating becomes possible and evolution has to deal with it. The bond table is built for any pair from the start, so 1b adds a rule and not a rebuild.

**Order (Claude Science's advice):** step 1b gets its own study after step 1, then eating (B8) runs with 1b on and off, which tests Jay's idea that bonds between non-relatives pay once creatures can attack. Crowds of relatives already share squares, so 1b needs a limited joining rate and probably a small upkeep per bond, or whole crowds could set into one lump.

## The benefit of moving as a group
The benefit is physical, not a bonus: damped bonds soak up wobble, so each member spends less on moving. In the small model that is about 4% of everything a creature spends. It is open to anyone who bonds.

**Overpowered check:** damping counts as overpowered if it decides the winner. That means bodies gain on all four seeds with damped bonds, but on no seed when bonds are loose, and on no seed when they pay their own way. Then we halve the damping. The share of loners is reported, but does not trigger anything.

## How it works
**Joining (B1).** Bonds form only at birth, parent to child, up to 6 per creature. In step 1 bodies are therefore always branching trees; touching creatures can join from step 1b.

**Breaking apart.** When a body breaks, each piece can live on as its own body. Every piece has one top ancestor, but that alone does not keep a body honest: what matters is how few births separate its members from that ancestor. So we record that number. A true egg stage would mean leaving home as a single creature.

**Moving as one (B6).** Each bond pulls its two creatures toward 1 square apart and snaps beyond 4 squares. Pushes stay per creature, brain and chemistry alike, and the bonds pass them on. This answers the docket's open question about chemistry forces on bodies.

**Sharing energy (B2).** Each creature has a valve, and a bond opens only as far as the smaller of its two valves. Energy flows from the richer to the poorer side, at most 1/8 of the difference per step. With 6 bonds nobody can go below zero or above the energy cap, and the ledger stays exact. Paying extra to push energy uphill is left out for now.

**Letting go (B5).** In step 1 a bond ends only when a creature dies or the bond snaps. Cutting off a parasite needs the brain, so it comes in step 2.

**Genes in step 1.** Two numbers, inherited with small changes: *stay* (chance that a newborn stays attached) and *valve* (how far it opens). Each has an idle twin that does nothing, for comparison. In the study all four start spread evenly from 0 to 1, because a gene starting at zero would be "never tried", not "rejected". With bonds switched off, the world stays exactly as today.

**Brain control in step 2 [SIZE].** The brain already has outputs 8-11 set aside for bonds and 12-15 for messages:

- Outputs: keep the next child, open the valve, favour poorer or richer partners, drop the partner that takes the most.
- New senses: number of bonds, partner's energy compared with mine, who has been taking, direction of the body.
- Messages (B3) come after that, as step 3.

## What the small cloud model can and cannot tell us
**It cannot tell us who will bond.** My first version had its sun moving about 10 times too slowly for its tiny world. At Kinmere's real sun speed the result flips: damped bonders lose to loners on all four seeds, and creatures that barely move die out too. I repeated both checks with my own code. So "bonding wins by day and night" and "moving less wins" are both withdrawn.

What still holds:
- **Anything that changes movement can decide the result, in either direction.** So bodies must be compared with loners that move the same way.
- **Always-open valves cost births** where food is patchy: about half as many. Claude Science tested a gentler rule, which still lost, and advises keeping ours, because tuning the rule until sharing wins would be us choosing.
- **Damping lowers speed squared by about a fifth;** loose bonds save nothing.
- **Bond strength matters.** At half the strength I picked, with a 3-square limit, bonds snapped about 20 times more often than at my pick with the same limit.
- **Cube edges are safe.** On the real globe's edge map, 696,516 test pairs across an edge pulled on each other exactly equally.

## Predictions, written before any real run
**Jay (12/22, 2:46 AM ET, own words):** "my bet is on the g1 and g3 staying loners, g0 and g2 bonding and dominating. I think whoever bonds likely wins, but preliminary evidence suggests the contrary."

**Claude (12/22, before the slow-loner result):** the sun eaters (g0, g2) evolve bonding, and the waste eaters (g1, g3) mostly stay single. Valves stay nearly shut until brains can control them.

**Claude Science (12/22):** sun eaters "chosen" in both guilds, 30%. At least one waste eater guild "rejected", 50%. If bodies win anywhere, movement explains at least half of it, 65%. *Valve* ends below its twin in 3 or more guilds, 55%.

**How a gene is read.** The *idle twin* is a second gene that mutates the same way and does nothing. The gap is the average gene minus the average twin, per guild, on the last day with 4,000 or more creatures.
- **Chosen:** gap of +0.10 or more on 4 of 4 seeds. **Rejected:** -0.10 or lower on 4 of 4. Anything else is "not shown", which does not mean "no effect".

| Jay's bet | Held if |
|---|---|
| g0 and g2 bond | *Stay* is "chosen" in both guilds |
| g1 and g3 stay loners | *Stay* is "rejected" in both; failed if "chosen" in either |
| g0 and g2 dominate | Their joint share of all creatures is at least 5 points higher in Evolving than in Today on 4 of 4 seeds, with counts shown |
| Whoever bonds wins | In the Tied world, bonders reach 60% or more on 4 of 4 seeds, judged only in guilds where bonding is "chosen" (**confirmed by Jay, 12/22, 3:00 AM ET:** "I meant multiple things when I said that, but in our specific case; guilds where bonding evolves.") |

The 5-point and 60% bars are judgement calls. All bars are fixed before launch.

**Long-term hope (Jay):** bodies whose members take different roles but work as one, chosen by evolution and never enforced, or something nobody has seen before. So we record it without rewarding it: differences in diet, movement and sharing between members of one body, compared with equally related loners. Jay also expects bonds between non-relatives to matter once creatures can attack each other, which the order above is built to test.

## How we would test it
Same saved worlds as the size study, seeds 1, 7, 8 and 9, no harm, brains on. **[SIZE]** The study decides whether brains stay at 16 or are free to grow; my default is fixed at 16.

| World | Bonds | Valves | Question |
|---|---|---|---|
| Calibration (one run, first) | off, genes still mutate | - | How far do genes and twins drift apart by chance? If any gap passes 0.05, the bar becomes twice the largest gap |
| Today | off | - | The baseline |
| Tied | half the creatures always stay | shut | Does being attached matter? |
| Yoked loners | body members against loners | shut | Each loner copies the speed and direction of a living body member and pays for it: does holding together add anything beyond movement? |
| Evolving | *stay* and *valve* spread from 0 to 1 | evolve | What does evolution choose? |
| Pays own way | as Tied | shut | How much comes from all the cost differences? |
| Tied, loose | as Tied, no damping | shut | How much comes from damping alone? |
| Tied and sharing | as Tied | open | Does sharing help or hurt? |
| Few bonders | 5% always stay | shut | Can bonding spread when it is rare? |

Each run lasts 16 days, because the slower guilds need about 35 births for a choice to show. With valves shut, a body is only a tie to relatives plus a change in moving cost, so the richer question starts once valves open.

**Yoked loners:** the member copied is in the same guild and on the same cube face, and is redrawn when it dies. A child copies a different member from its parent, so families don't move in lockstep.

We would record body size, births and deaths in and out of bodies, energy given and taken, and food crowding, per guild. That is 32 runs plus the calibration. At the size study's 25-34 minutes a run it would take about 14-19 hours of GPU time, or more if bonds slow the world down.

**My suggestion is two nights.** Night one: Calibration, Today, Tied, Yoked and Evolving (17 runs, about 7-10 hours). They answer the main questions and judge your bets. Night two: the four worlds that explain why (16 runs), which matter most if bodies win somewhere.

## Building it (local team, after your OK and the reviews)
1. A CPU answer key with its checks.
2. Bonds, springs and snapping on the GPU. With bonds off, the world must match today's bit for bit.
3. Valves and energy flow, with the ledger still exact.
4. Genes, saves, and body measurements (body colour is already reserved).
5. A short speed test, then the study.

Memory is small: about 24 MB for a million creatures' bonds, plus about as much again for flows and genes, next to 4.4 GB for brains. Speed is unknown until measured.

<details><summary>Technical notes for the build</summary>

- Bond table: 6 slot numbers per creature. Broken bonds are cleared after deaths and before births, so a reused slot can never inherit an old bond. This replaces the birth serial in the idea file.
- Step order: spring force into its own buffer; energy flow from one snapshot after `p_write`; force added in `p_move_death` at the place its push-order comment reserves, before the speed limit and the speed-squared cost; clear bonds; births add bonds.
- Spring 1/4, rest length 1, snap 4, damping 1/32. With speed damping 0.9 the linear step is stable while bond-graph eigenvalue x (spring + 2 x damping) < 3.8; a 6-bond tree stays under 10.47 x 0.3125 = 3.27. Once step 1b allows loops the bound is 12 x 0.3125 = 3.75, a thin margin: test it there or use damping 1/64.
- Force across an edge: unfold the partner into my face with the edge map. Two faces that touch share exactly one edge.
- Genes: the chemistry genome has a reserved glue word, but it is only allocated in chemistry worlds (`chem_on`), so BP worlds need it switched on or a separate word.
- The scrambled-senses control covers slots 1-2 and 4-19 only; the new bond senses must be added to it.
- Body numbers come from snapshots, never from inside the step.

</details>
