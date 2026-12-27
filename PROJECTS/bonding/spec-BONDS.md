# Bonding: creatures that join into bodies (design, draft 9)

Claude, 12/25/2026. Design only: nothing is built and nothing ran on the PC. Draft 4 was adopted on 12/22 (consult 25). Draft 5 fitted the plan to the brain size and lowlands results. Draft 6 cut the study into short stages, because Jay said (12/25, 9:16 AM ET) that 15 hours is too long to watch and that we may be missing things nobody can see. Draft 7 added the fixes from its one independent review (12/25, `bonding-review-draft-6.md`, verdict: ready with fixes). Draft 8 (12/26) records Jay's two race choices and the new speed: a 16-day run now takes 12 minutes. Draft 9 (12/26, evening) puts in all eight fixes from the last soundness check, which Jay asked for (consult 28, verdict: build, with fixes).

**The study in one look**
| Stage | Question | Runs | GPU time | Goes ahead if |
|---|---|---|---|---|
| 0a. Can we see anything? | Does our reading find a gene we *know* helps? | 2 worlds, 16 days, no bonds | 24 min | The genes are built and Jay says go |
| 0. First look | Does bonding work, and what does it look like? | 1 world, 1 day | 1 min | Stage 0a worked and the bonds pass their tests |
| **1. The big one** | **Does evolution choose bonding, and in whom?** | 2 worlds, 16 days, each with sharing free and with sharing off | **48 min** | Jay has watched stage 0 |
| 2. Confirm | Does it hold in two more worlds? | The other 2 worlds, the same way | 48 min | Stage 1 shows a sign, or Jay wants more certainty |
| 3. The race | Why do bodies win or lose? | 16 runs of 1 day | 12 min | After stage 2, or straight after an unclear stage 1 |
| 4. Who dominates | Do sun eaters gain ground because of bonding? | 4 worlds, 16 days, plus 1 luck check | 1 h | Only if both one-food sun eaters choose bonding |

**About 2 hours of GPU time without stage 4, about 3 with it.** Times use the pace since 12/26 (12 minutes for 16 days, film included) and grow if bonds slow the world, which stage 0 will show. After every stage we stop, look, and Jay says go or no.

**Running in pairs (measured 12/26):** two worlds at once came out exactly the same as alone, and two 3-day worlds took 219 s instead of 304. If that holds for 16 days, it cuts these times by about a quarter. Nothing that long has been timed in pairs yet, so the table keeps the single-run times.

| Stage | Pairs | Estimate |
|---|---|---|
| 0a | Both worlds together | 18 min instead of 24 |
| 1 and 2 | Each world's *valve*-free run beside its valves-shut twin, so the first pair already gives a full comparison to watch | 37 min each instead of 48 |
| 3 | Two one-day races at a time. Loading takes a bigger part of short runs, so expect less gain | 9 to 12 min |
| 4 | Two pairs, and the luck check alone | 50 min instead of 1 h |

Rules: load the two worlds one after the other (loading both at once ran out of graphics memory), never more than two (2.9 GB of normal memory was left), and no local-model work alongside. Bonds need more memory, so pairs are only used once the speed test before stage 0 shows that two worlds *with bonds* fit and match their solo runs. Otherwise we run one at a time.

**Settled:** Jay confirmed the reading of the bet (12/25: "Thats a fair reading of my prediction"). The world is lowlands plus food regions, on Jay's condition that the study is split up or made shorter.

**Race choices, settled by Jay 12/26 (4:38 PM ET: "Agreed with your sixth kind of creature and body shared energy."), read as yes to both of Claude's picks:**
- **A. A sixth race kind: yes.** Loners that copy a living *loner*. Copying means moving blind, and this kind measures what that alone costs.
- **B. Valves in the race: shut.** Bodies don't share energy in stage 3, so the race is only about being attached. The price: if bonding was chosen because of sharing, the race can't confirm "whoever bonds wins". Stages 0 and 4 keep sharing on. Stages 1 and 2 run every world both ways.

**The map gets natural shapes (Jay said yes, 12/26, 4:42 PM ET).** A quarter stays lowland, with the same total sunlight. The four starting worlds were made again on it. All four share this one map, so a regional result is about this map.

**Checks on the four new starting worlds** (runs finished 12/26, arm `nat`, day 16 saves `runs/natural/nat-{mixed,spec}-s{1,7}-world.npz` on the PC; rules in `PROJECTS/lowlands/spec-NATURAL.md`). Tables are on main (a09b70a), in `runs/natural/`:

| Check | State |
|---|---|
| Waste eaters 5 % or more and one-food sun eaters 10 % or more on days 13 to 16, in all four | **Passed** (rules N1 and N2) |
| Waste eaters favour the lowlands (at least 1.5 times their share on land) | **Passed** (rule N3) |
| 4,000 creatures of every way of life | **Passed.** The smallest group has 13,468 (sun food plus own waste, mixed seed 1) |
| Runs valid | **Passed,** as reported |
| Same total sunlight | **In the map's own test:** within 0.5 % of the daily total. The land light factor is 1.3265, against 1.3261 on the square map |
| Saved map equals the rebuilt one | **Covered by a test:** `extend()` knows the arm, rebuilds the natural map and refuses a mismatch. The map also has a fixed checksum |
| 4,000 of every way of life *in the lowlands and on land separately* | **Passed for all but one group.** Sun food plus own waste has only 1,797 (mixed seed 1) and 2,589 (specialist seed 1) creatures in the lowlands. It gets no regional reading in those two worlds, so at most a sign from the two seed 7 worlds, never a verdict. The other four groups are readable on both sides everywhere, and nothing in Jay's bets on sun and waste eaters is affected |

Passing on two seeds is not ROBUST.

## Which world bonding runs in
**Lowlands plus food regions.** It is the only one of the three where Jay's whole bet can be tested. We need at least 4,000 creatures of a kind to read its genes.

| On day 16 | Waste eaters | One-food sun eaters | What bonding could show |
|---|---|---|---|
| Today's world | at most 882 g1 and 662 g3 | not counted this way; mixed eaters are 38-58 % (size locked) | Nothing on "g1 and g3 stay loners" |
| Lowlands only | 8-12 % | 0-1 % (under 4,000) | Nothing on "g0 and g2 bond": 88-92 % are broad eaters |
| Lowlands + food regions, square map | 8-12 % | 40-52 % | All of it |
| **Lowlands + food regions, natural map** (12/26, used here) | 8-10 % | 52-63 % | All of it. Every way of life had at least 13,000 creatures in all four runs |

It also makes sharing a real question: a body can lie across the border between bright land and a dark lowland, with members eating different things.

**The price:** it is the least settled world, tried on two seeds, and its mix was still moving on day 16. So nothing is compared with day 0. Stages 1 to 3 compare creatures living side by side in the same run, and stage 4 uses a no-bonding twin on the same day. And a result here holds for this world, not for Kinmere without lowlands.

**Starting worlds.** The four end worlds of the lowlands study with food regions, made again on the natural-shaped map, so nothing has to settle first. Stage 1 uses mixed seed 1 and specialist seed 7, stage 2 the other two, so a difference between the stages can't simply be the kind of start. **What that costs:** four worlds but only two seeds, so the strongest claim we can make is "in these worlds", not ROBUST (that needs three seeds or more). Seeds 8 and 9 come after stage 2, and only if something was chosen or rejected. They need their own starting worlds, about 2.4 hours in all. All starting worlds are made on the natural-shaped map.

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
The benefit is physical, not a bonus: damped bonds soak up wobble, so each member spends less on moving. In the small model that is about 4% (Claude Science's figure) of everything a creature spends. It is open to anyone who bonds.

**Overpowered check:** damping counts as overpowered if it alone decides the winner. The race (stage 3) tests that, and then we halve the damping. The share of loners is reported, but does not trigger anything.

## How it works
**Joining (B1).** Bonds form only at birth, parent to child, up to 6 per creature. In step 1 bodies are therefore always branching trees; touching creatures can join from step 1b.

**Breaking apart.** When a body breaks, each piece can live on as its own body. Every piece has one top ancestor, but that alone does not keep a body honest: what matters is how few births separate its members from that ancestor. So we record that number. A true egg stage would mean leaving home as a single creature.

**Moving as one (B6).** Each bond pulls its two creatures toward 1 square apart and snaps beyond 4 squares. Pushes stay per creature, brain and chemistry alike, and the bonds pass them on. This answers the docket's open question about chemistry forces on bodies.

**Sharing energy (B2).** Each creature has a valve, and a bond opens only as far as the smaller of its two valves. Energy flows from the richer to the poorer side, at most 1/8 of the difference per step. With 6 bonds nobody can go below zero or above the energy cap, and the ledger stays exact. Paying extra to push energy uphill is left out for now.

**Letting go (B5).** In step 1 a bond ends only when a creature dies or the bond snaps. Cutting off a parasite needs the brain, so it comes in step 2.

**Genes in step 1.** Two numbers, inherited with small changes: *stay* (chance that a newborn stays attached) and *valve* (how far it opens). Eight idle genes that do nothing travel along for comparison, shared by both. A newborn's own *stay*, after its mutation, decides whether it stays. If its parent already has 6 bonds, it is single. In the study all ten numbers start spread evenly from 0 to 1, because a gene starting at zero would be "never tried", not "rejected". The starting gene values come from their own seed, stored in the save, separate from the world's seed. So the same world can be run again with fresh genes. With bonds switched off, the world stays exactly as today.

**Brain size (settled).** 16 units, no upkeep. In the size study no brain that cost energy grew (0 of 8 cases), and free brains grew in g0 and g2 for reasons still open. Letting size change here would mix two questions. The lowlands runs also used 16.

**Brain control in step 2.** The brain already has outputs 8-11 set aside for bonds and 12-15 for messages:

- Outputs: keep the next child, open the valve, favour poorer or richer partners, drop the partner that takes the most.
- New senses: number of bonds, partner's energy compared with mine, who has been taking, direction of the body.
- Messages (B3) come after that, as step 3.

## What the small cloud model can and cannot tell us
**It cannot tell us who will bond.** My first version had its sun moving about 10 times too slowly for its tiny world. At Kinmere's real sun speed the result flips: damped bonders lose to loners on all four seeds, and creatures that barely move die out too. I repeated both checks with my own code. So "bonding wins by day and night" and "moving less wins" are both withdrawn.

What still holds:
- **Anything that changes movement can decide the result, in either direction.** So bodies must be compared with loners that move the same way.
- **Always-open valves cost births** where food is patchy: about half as many. Claude Science tested a gentler rule, which still lost, and advises keeping ours, because tuning the rule until sharing wins would be us choosing.
- **Damping lowers speed squared by about a fifth;** loose bonds save nothing.
- **How creatures steer matters far more than any bond number.** On consult 28's sun strip bodies lost with every setting tried, and by far the most when nobody had a steady push. Changing the four bond numbers now would be tuning, so they stay.
- **Bond strength matters.** At half the strength I picked, with a 3-square limit, bonds snapped about 20 times more often than at my pick with the same limit.
- **Cube edges are safe.** On the real globe's edge map, 696,516 test pairs across an edge pulled on each other exactly equally.

## Predictions, written before any real run
**Jay (12/22, 2:46 AM ET, own words):** "my bet is on the g1 and g3 staying loners, g0 and g2 bonding and dominating. I think whoever bonds likely wins, but preliminary evidence suggests the contrary."

**Jay, second prediction (12/26, 10:01 PM ET, after the stage 0a films and before any bonds had run; the first bet stands beside it):** "I predict both the moving sets of creatures and the static everything and waste eaters, all creatures will likely end up choosing boding over time, similar to neural kimchi. It will definitely apply when non-familial bonding is added, unless thats included with the current spec."

How it is read (Claude): the first half says bonding ends up "chosen" in every way of life, which goes against the first bet for waste eaters. It is read with the same words and bars as the table below. The second half is about bonds between non-relatives, which is step 1b and not part of this study, so stages 1 and 2 cannot score it.

**Claude (12/22, before the slow-loner result):** the sun eaters (g0, g2) evolve bonding, and the waste eaters (g1, g3) mostly stay single. Valves stay nearly shut until brains can control them.

**Claude Science (12/22):** sun eaters "chosen" in both guilds, 30%. At least one waste eater guild "rejected", 50%. If bodies win anywhere, movement explains at least half of it, 65%. *Valve* ends below its twin in 3 or more guilds, 55%.

**How a gene is read (consult 28's rule).** At the end of each day every creature gets a second ancestor label, set to itself, and its children inherit it. One day later we count its living descendants. Creatures that shared an ancestor one day earlier and have the same way of life are compared with each other: did those with a higher *stay* leave more descendants? This gives one number per way of life and world, summed over days 2 to 16. The same number for the eight idle genes shows the luck. Comparing close relatives cancels most of the luck of riding along with a lucky family.
- **Chosen / rejected (four worlds):** averaged over the worlds, *stay* lies at least 3.5 standard errors above / below the idle genes, and the plain gap on day 16 points the same way. The standard error comes from the idle genes, separately for each way of life: their spread x the square root of (9/8 / number of worlds).
- **A sign (stage 1):** the same rule with two worlds. A reason to go on, not a result.
- **Not settled:** the two readings point in opposite ways. If bonding mostly helps a creature's relatives and not itself, the new reading sees only part of that, so the plain day 16 gap (average gene minus average idle gene) is always shown beside it.
- **Not shown:** anything else. It never means "evolution doesn't care about bonding". Under 4,000 creatures: no test.
- **"Rejected" means** worse than staying single, in these worlds, for creatures whose brains grew up single.

**How much can we see?** In consult 28's gene model, with the review's four settings:

| Four worlds, day 16 | Old rule | New rule |
|---|---|---|
| 5 % advantage per birth, one-food sun eaters | 0-68 % | **40-100 %** |
| 5 % per birth, waste eaters (the smallest group) | 0-56 % | **13-98 %** |
| 10 % per birth, one-food sun eaters | 4-100 % | **98-100 %** |
| 10 % per birth, waste eaters | 4-100 % | **80-100 %** |
| Any false verdict | 0.3 % or less | about 1 % or less |

I reran the model with new random worlds (24 per case, three of the four settings). The new rule beat the old one in nearly every case, but found a little less than the table says: 23-99 % for a 5 % advantage in sun eaters, 8-84 % in waste eaters, with false verdicts in up to 3 %. The warning about sharing held too: when a fully open valve cost 30 %, a gene with a real 5 % advantage came out "rejected" in 28-51 % of cases for sun eaters.

These are model numbers, and the rule was picked after comparing several on that model. Stage 0a is its honest test.

**Ways of life** (the lowlands rules): waste eaters, one-food sun eaters (first food or second food), sun food plus own waste, broad eaters.

| Jay's bet | In this world | Held if |
|---|---|---|
| g0 and g2 bond | One-food eaters of the first and of the second sun food | *Stay* is "chosen" in both |
| g1 and g3 stay loners | Waste eaters. Here g1 and g3 have merged into one eater of both wastes, so this is one test, not two | *Stay* is "rejected"; failed if "chosen" |
| g0 and g2 dominate | One-food sun eaters together | Stage 4: their share of all creatures is at least 5 points higher with bonding than in the no-bonding twin, in all 4 worlds, with counts shown. If they don't choose bonding, this part fails without a run |
| Whoever bonds wins | Ways of life where bonding is "chosen" (Jay confirmed this reading 12/22, 3:00 AM ET: "I meant multiple things when I said that, but in our specific case; guilds where bonding evolves.") | Stage 3: damped bonders *win* against loners of that way of life (0.1 a day or more, the same as 60 % after four days) |
| Bonding groups by region (12/24: "potentially we observe distinct bonding groups and families depending on their topographical region") | Lowland against land | Within one way of life, the lowland-minus-land difference in *stay* differs from the same difference in the idle genes by at least 3.5 standard errors, averaged over the 4 worlds |

All bets above stay as written. The other forecasts (mine and Claude Science's) are read the same way: sun eaters are the one-food eaters, waste eaters are one group.

Jay's bet is judged in the worlds with sharing free, as before. The 5-point and 0.1-a-day bars are judgement calls. All bars are fixed before launch.

**Long-term hope (Jay):** bodies whose members take different roles but work as one, chosen by evolution and never enforced, or something nobody has seen before. So we record it without rewarding it: differences in diet, movement and sharing between members of one body, compared with equally related loners, and bodies that lie across a lowland or food border. Jay also expects bonds between non-relatives to matter once creatures can attack each other, which the order above is built to test.

## The stages
All runs: lowlands plus food regions, no harm, brains on and fixed at 16.

**Stage 0a, can we see anything?** Bonds off, two starting worlds, 16 days. Nine idle genes and one *test gene* that makes living up to 10 % cheaper. The new reading must find it. The same runs show the real luck, so we can then say how small an advantage we would still see, because finding a 10 % one does not prove we'd find a 5 % one. If the test gene is missed, we change the study before spending anything on bonding. This tests our instrument in a separate world and is no bonus for bodies.

**Stage 0, first look.** Everything on, one day. No claims. Jay watches it and says what looks wrong or odd.

**Stage 1, does evolution choose bonding?** *Stay* and *valve* start spread from 0 to 1 and evolve. Each starting world runs twice, with the same starting genes: once with *valve* free to evolve, once with all valves shut. Without that twin, the births that sharing costs would land on *stay* and could hide, or even reverse, a real benefit of being attached.

| Valves shut | Valves free | Meaning |
|---|---|---|
| chosen | chosen | Bonding pays, with or without sharing |
| chosen | not chosen | Being attached pays, sharing spoils it |
| not chosen | chosen | Bonding pays because of sharing. The race, with valves shut, can't test this |
| rejected | rejected | Being attached itself costs |

- **A sign in any way of life** (for or against): go to stage 2.
- **No sign:** run the race, show how big an advantage we could have missed, and Jay chooses between two more worlds (stage 2) and moving on.
- **Broken** (energy or bond books off, creatures collapse, one giant lump): stop and fix.

**Stage 2, confirm.** Same rules, the other two worlds. After it, "chosen" or "rejected" is final for these worlds.

**Stage 3, the race.** 16 runs of one day: each starting world four times, with the six kinds dealt out afresh, a sixth of every way of life each. Children keep their parent's kind. Valves are shut (Jay, 12/26). Short runs with fresh deals beat long ones here, because a kind that starts in a lucky family keeps growing, and that luck grows faster than the real difference.

| Kind | What it tells us |
|---|---|
| Loners | The baseline |
| Damped bonders | Does being attached pay? |
| Loose bonders | Against damped: what damping is worth |
| Bonders that pay their own way | Against damped: what all the cost differences are worth |
| Loners copying a body | They copy the speed of a living damped body member and pay for it |
| Loners copying a loner | They copy the speed of a living plain loner and pay for it. Their loss against plain loners is the price of moving blind |

For each comparison we take the log ratio of the two kinds in each run. **Wins** = the average is above 0.1 a day and more than 3 standard errors above zero. A steady 0.1 a day gives 60 % after four days, so this is the old 60 % bar.
- **Holding together** = (damped against loners) minus (copies a body against copies a loner). The price of moving blind cancels. It includes keeping relatives apart, and so off each other's food.
- **Overpowered** = damped wins against loners, *and* against loose bonders, *and* against those paying their own way. Then we halve the damping.
- **Read it for all creatures together first.** A real edge of about 0.5 a day shows 100 % of the time in calm settings and 11-100 % where families sweep hard, with 0-4 % false alarms. "Whoever bonds wins" is read per way of life and stays the weaker reading.
- **What it can't say:** anything about lasting gains (the daily numbers of stages 1 and 2 do that), or about bonding spreading when it is rare. Bodies need a few hours to form, so each quarter of the day is shown too.

**Stage 4, who dominates.** The four worlds again without bonds, with the same starting world, map and day. One of them runs twice with different gene seeds (12 minutes more): if those two differ by 5 points or more, the 5-point bar means nothing.

**If bonding is rejected everywhere,** the twins and the race say why. If being held together is the cost, touching bonds (1b) would probably fail too, so eating (B8) comes first. If movement or sharing is the cost, 1b is still worth trying.

**Copying loners, details:** the creature copied stands on the same cube face and the same kind of ground (lowland, first-food land or second-food land) and has the same way of life. It is redrawn when it dies, leaves that face or ground, or no longer fits. If none fits, take any living one of the right kind on the same face and ground, then on the same face, and count how often that happens. A child copies a different one from its parent, so families don't move in lockstep.

**Left out compared with draft 5:** a separate world for rare bonders. Extra seeds come after stage 2.

## Something to watch from every run
Jay caught things early on by eye that looked trivial in the numbers. So every run must leave:
1. **A time-lapse of the whole world,** 24 frames per sim day, so 385 frames or about 16 seconds for 16 days. The runs already read every creature at those moments, so it costs almost nothing extra.
2. **Close-ups in slow time,** one spot at a lowland border on days 1, 8 and 16, where single bodies can be seen growing and breaking.
3. **A picture strip,** one image per day, to skim in seconds.
4. **Odd moments,** a short list of days when something jumped (a crash, a giant body, a sudden new family), with the matching frame.

Bodies get their own colour, loners stay plain. **Jay watches before reading the numbers** and writes down what stands out. Anything spotted becomes a question for the next stage, not a result by itself.

The old time-lapse tool (`gpu/timelapse.py`) can already save pictures, GIFs and MP4s, but it does not know bodies. Since 12/26 every terrain run films itself (`gpu/film.py`, `gpu/closeup.py`, on main): whole world, a picture a day, odd moments and close-ups. Drawing bodies and bonds still has to be added. Steps are 3.2 times as fast on the PC with an identical world. Stages 1 and 2 always run the full 16 days: stopping early on a good-looking gene would raise false signs, because luck is larger in the first days.

We also record body size, births and deaths in and out of bodies, energy given and taken, and food crowding, per way of life and per region.

## Toy worlds as scouts
Settled 12/26 (consult 27, Jay agreed): the toy questions have stopped, because none of them changed a decision here. Two Reedbed runs showed tied creatures that share energy ending up fewer than tied ones that don't, in even light and with nothing evolving. That fits the warning about open valves above, but it can't predict Kinmere. A toy comes back only for step 1b, to find a joining rate and upkeep that keep crowds from setting into one lump, and only after stage 1. **The build and the stages do not wait for any toy.**

## Building it (local team, after your OK)
0. The review and the last soundness check are done. A PC thread takes over once Jay says go.
1. **Genes first:** the ten numbers with their own seed, the test gene, the second ancestor label and the new reading. Then stage 0a.
2. **Two answer keys.** `CpuGlobe` refuses BP worlds, forests, the energy cap, brain v2 and terrain, so "GPU equals CPU" can only be shown in a plain world. For the real world, take GPU snapshots around single steps and recompute springs, energy flow, snapping and bond clearing from them in numpy. Added by consult 28:
   - **On every table row of every run:** each bond is listed by both partners, none leads to a dead or empty slot, no pair is listed twice, and the number of bonds equals creatures minus bodies (loners count as bodies). The last one ends with step 1b, which allows loops.
   - **A bond book, like the energy book:** bonds now = bonds before + made at birth - ended by death - snapped. Exact.
   - **Hand-worked cases, noise and brains off:** two creatures at a known distance; a pair across each of the 12 cube edges; a chain whose middle dies; a parent with 6 bonds giving birth; a slot freed and reused in the same step.
   - **A forced snap,** with a pair placed 4.1 squares apart. Normal runs may never snap a bond.
   - **Pushes and flows cancel:** with the speed limit out of reach, spring forces in a pair add up to zero (turned at edges), and so do energy flows.
   - **With bonds off,** *stay* and *valve* must behave like idle genes.
   - **Planted bugs that must be caught:** a bond kept after a death, a speed not turned at an edge, the parent's *stay* used instead of the child's, the larger valve used instead of the smaller.
3. Bonds, springs and snapping on the GPU. With bonds off, the world must match today's bit for bit, both with and without lowlands.
4. Valves and energy flow, with the ledger still exact, and a switch that shuts all valves.
5. Saves (bonds and genes beside the terrain data) and body measurements by way of life and region, building on `gpu/bp_terrain.py`.
6. Bodies and bonds drawn in the films. The films themselves are done and on main since 12/26.
7. A short speed and memory test, one world with bonds and then two together, both checked against their solo runs. Then stage 0.
8. The six race kinds, stored per creature so they can share a world. Only after stage 1 is in.

Memory is small: about 24 MB for a million creatures' bonds, plus about as much again for flows and genes, next to 4.4 GB for brains. Speed is unknown until measured.

<details><summary>Technical notes for the build</summary>

- Bond table: 6 slot numbers per creature. Broken bonds are cleared after deaths and before births, so a reused slot can never inherit an old bond. This replaces the birth serial in the idea file.
- Step order: spring force into its own buffer; energy flow from one snapshot after `p_write`; force added in `p_move_death` at the place its push-order comment reserves, before the speed limit and the speed-squared cost; clear bonds; births add bonds.
- Spring 1/4, rest length 1, snap 4, damping 1/32. With speed damping 0.9 the linear step is stable while bond-graph eigenvalue x (spring + 2 x damping) < 3.8; a 6-bond tree stays under 10.47 x 0.3125 = 3.27. Once step 1b allows loops the bound is 12 x 0.3125 = 3.75, a thin margin: test it there or use damping 1/64.
- Force across an edge: unfold the partner into my face with the edge map. Two faces that touch share exactly one edge. Damping needs the partner's speed turned at the edge as well, not only its position.
- Genes: a new buffer of their own, ten numbers per creature, about 40 MB for a million. Not the chemistry glue word: it exists only with `chem_on`, and `savegame.py` refuses to save such worlds. Each number gets its own random stream, or a gene and the idle genes would mutate in step.
- The scrambled-senses control covers slots 1-2 and 4-19 only; the new bond senses must be added to it.
- Body sizes and shapes come from snapshots. Births and deaths in and out of bodies, and energy given and taken, need report-only counters inside the step, like the food and death counters per guild. Nothing in the world may read them.
- Copied speed: work out all speeds first and move in a second pass, or copy last step's speed. Reading a donor's new speed in the same pass depends on thread order and breaks bit-for-bit repeats.
- The GPU does not know ways of life (only the Python report does), so it needs a per-creature way label for choosing whom to copy, refreshed at a fixed interval.
- Pays own way: a second, spring-free speed per creature, turned at cube edges, sets the moving cost.
- Kind label: its own number. The runner overwrites the guild label at every table row.

</details>
