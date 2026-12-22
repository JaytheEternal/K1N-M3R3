# Consult 25 answer: bonding design (Claude Science, 12/22)
**Read:** the question (items 1-9), draft 3, toy-results.md, bond-toy.py, IDEA-bonds-eating.md, WALK-results.md, BV2-S-design.md,
F5-results.md, the sun and world settings in gpu/ (N = 128, 4,300 steps a day).
**Computed** (cloud CPU): 144 toy worlds, 36 cells x seeds 1-4, 1 day each, with controls the toy lacked
(25-toy-controls.py, -jobs.json, .jsonl); a small gene simulation (25-gene-sim.py); the spring limit of 6-bond trees.
**Not run:** anything on the GPU or in Kinmere. A toy result here can sink an argument; it cannot predict Kinmere.

"Selection" below = change per day of ln(tagged / other) while both sides have 50 or more; + means the tagged half gains. Four numbers = four seeds.

## Short answer
1. **Do not use the toy to predict who bonds.** Its sun is about 10 x too slow, and at the real speed the result flips.
   Bodies win at the toy's speed and lose at Kinmere's, 4 of 4 seeds each.
2. **"Slow loners win" flips as well.** At the real sun speed they die out on 4 of 4 seeds. So the lesson is not "staying put
   wins", it is "whatever changes movement decides the result, in either direction".
3. **Build it.** The design is sound to build and none of Jay's three choices is a mistake. The study's controls and bars need the changes below first.
4. **The biggest fix is the Evolving world:** start *stay* spread out, not at zero, and judge it only against its idle twin.
   The 25 % and 10 % bars do not work: drift alone can pass the first and break the second.

## Q8 and Q2. Movement, and what the toy really shows
The toy world is 48 squares around, so its light moves 48 / 4,300 = 0.011 squares a step. Kinmere is 4 x 128 = 512 around: 0.119.
A steady inherited push settles at about 0.1. In the toy a loner outruns the light and falls off its edge; at the real speed the
same loner can nearly ride it. I reran on a 512 x 12 strip.

| Tagged half, against ordinary loners | Toy sun speed | Real sun speed |
|---|---|---|
| no difference (check) | +0.15 -0.09 +0.23 -0.10 | -0.19 0.00 -0.09 -0.03 |
| loose bonds | +7.1 +8.0 +7.1 +7.0 | **-2.0 -2.1 -2.0 -2.0** |
| damped bonds | +11.3 +10.8 +11.4 +11.0 | **-1.3 -1.2 -1.3 -1.1** |
| damped, pays own way | +9.5 +10.1 +9.5 +9.0 | -1.8 -1.8 -1.8 -1.7 |
| no bonds, no steady push | +3.1 +3.0 +2.9 +2.9 | -7.6 -8.2 -8.3 -8.4 |
| no bonds, pushes 1/5 | won (your runs) | -7.1 -7.5 -8.0 -8.1 |

- **It was never about day and night.** With the light standing still, loose bonds win just the same (+7.2 +7.3 +6.6 +6.7).
  The win is "not wandering off the lit side" of a very small world.
- With every square on the same hour (no edge to wander off) bonds lose: -2.0 on all four.
- **Patches:** the loss is mostly the steady push. Loose bonds: -4.8 to -5.4; with nobody pushing steadily: -0.5 to -1.2. Damped bonds: -0.9 to -1.3.
- **The strip is not the truth either.** It makes a steady push vital. In real Kinmere the sun eaters hold up without one
  (WALK-results: g0 109 / 132 % and g2 146 / 159 % with no push, against 93 / 92 and 116 / 130 with drift). Those are separate worlds, not a
  head-to-head, but they warn against betting on either toy.
- Cheapest check, done: the strip. No more toy work is worth it; the next honest answer comes from the real world.

**The matched control: "yoked loners".** A fixed push cut cannot match bodies that grow and break. Instead:
- Each control loner copies the finished velocity of one living body member (its donor) every step, unbonded, and pays for it.
  Speed, cost and persistence then match at every moment, whatever size bodies reach.
- The donor should be in the same guild and on the same cube face, so it has about the same hour and the same axes. When it dies, draw a
  new one. The scrambled-senses arm already uses one donor per creature, so the pattern exists.
- Bodies against yoked loners in one world = what holding together adds beyond movement.

| Bodies against yoked loners (toy) | selection |
|---|---|
| toy sun, loose | -1.7 -2.3 -1.7 -1.7 |
| toy sun, damped | -1.8 -1.7 -2.2 -1.5 |
| real sun speed, damped | +1.1 +0.8 +1.2 +0.6 |
| patches, damped | +9.2 +9.3 +8.3 +8.6 |

At the toy's own speed bodies LOSE to loners that move the same way, so that win was all movement. At the real speed holding together may help
a little, though not enough to beat ordinary loners.
**Flaw in my version:** a child inherited its parent's donor, so families moved in lockstep and never spread. That probably
inflates the patch row. In the build, give a child a different member of the donor's body, and keep the 1/5 slow loners only as a rough extra.

## Q1. Controls
- With valves shut, a step-1 body IS a tether to kin plus a change in moving cost. There is nothing else in it yet. So "body or just
  staying near kin?" only becomes a real question once valves open (or members take roles). Say this in the draft.
- **Pays own way is needed but is not a test of damping.** Its shadow speed leaves out the springs as well, so it removes the wobble bill and the
  damping saving together. Add one world: **Tied, loose** (damping 0). Damped minus loose = damping. Damped minus own way = all cost effects.
- Keep both halves in one world and report selection per day. Add one **5 % bonders** start: in the toy bonders gained
  +1.2 to +2.5 a day from 5 %, against +7 to +8 from half, so a half-and-half start overstates how easily bonding spreads.

Worlds, in order of value: Tied (damped), Yoked, Evolving, Pays own way, Tied loose, Tied and sharing, 5 % start.

## Q3. Sharing
Tested with everyone bonded and only the valves differing:

| Rule | Toy day and night | Patches | Births per head, open / shut (patches) |
|---|---|---|---|
| open (yours) | -0.2 -0.5 -0.5 -0.6 | -7.0 -6.8 -6.0 -7.0 | 0.49 |
| rescue: only fill a partner up to 0.5 energy | 0.0 -0.1 +0.2 -0.6 | -5.1 -5.5 -4.5 -6.0 | 0.71 |

- The rescue rule returns under half of the lost births and still loses in patches. So the split level is only part of the cost: in patches, giving food away to a
  partner in a bad spot does not pay, whatever the rule.
- **Keep your rule.** It is simple, exact and favours nobody. A rule tuned until sharing wins would be us choosing. Let *valve* evolve, with its own idle twin.
- *Valve* does nothing without bonds, so read it only among bonded creatures.

## Q4. Genes
Started at zero, the gene is close to "never tried". Simulated mean *stay* (step 0.05 per birth, s = selection per birth):

| Births | s = 0 | s = 0.1 | s = 0.3 |
|---|---|---|---|
| 9 (g0, g2, g3 in 4 days) | 0.10 | 0.10 | 0.11 |
| 35 (the same guilds in about 16 days; g1 in 4) | 0.21 | 0.26 | 0.44 |

It rises with NO selection because it cannot go below zero, and after 9 births even strong selection is invisible.
- **Main start: *stay* drawn evenly from 0 to 1 for every creature, the twin drawn separately, step 0.05 per birth.** Same for *valve*.
- Keep a from-zero run as a side question ("can it arise?") on 1-2 seeds, no verdict.
- The path up is open in the toy: at its sun speed even *stay* 0.1 gained (+1.3 to +2.2). No valley to cross there; Kinmere may differ.

## Q5. Reading rule
**Measure:** gap = mean *stay* minus mean twin, per guild and seed, on the last day the guild has 4,000 or more creatures.
- **Chosen:** gap at least +0.10 on 4 of 4 seeds. **Rejected:** -0.10 or lower on 4 of 4. Anything else: **not shown**. Under 4,000 on day 4: no test.
- **Length: 16 days**, about 35 births per head in the slow guilds if the day 2-4 rate holds.
- What it can see (4,000 creatures, 35 births, 24 trials): chance alone stayed within 0.05; s = 0.05 passed +0.10 in 92 % of single runs, s = 0.03 in 17 %. Four out of
  four then happens about 7 times in 10 for a 5 % edge per birth, and almost never for 3 %. 'Not shown' therefore does not mean 'no effect'.
- g1 makes about 140 births in 16 days and chance then wandered as far as 0.14. Read g1 at about 35 births (day 4) as well.
- My simulation has no space. Neighbours share ancestors, so real chance gaps will be wider. **Calibrate first:** one run with the genes mutating but bonds switched off. If any
  guild's gap passes 0.05 there, raise the bar to twice the largest gap seen.

## Q6. What waits for the size study
Waits: fixed or free brain size, which saved worlds to start from, step 2 (brain control). Does not wait: the CPU answer key, springs, bond table, genes, twin, yoked control, calibration.

## Q7. Jay's comments
**(a) Tissue (step 1b).** Jay is right that trees alone never make sheets. Still, make 1b the second study, not part of the first. Relatives
already sit about 5-10 to a square in the toy, so a match-and-stick rule could glue whole crowds into one lump within hours. It needs a limited
joining rate and probably a small upkeep per bond. If both arrive together and a lump forms, we will not know which rule did it. Build the table for any pair now, as planned.
**(b) Damping as the group benefit: fair.** It is open to everyone, comes from the motion itself, and is small. In the toy it was worth +0.7 to +0.9 a day at the real sun speed and
did not change who won. Your 7-8 % is of living plus moving only; writing costs about as much again, so it is nearer 4 % of all spending.
**(c) The overpowered check misfires.** In the toy, loners fell below 5 % with loose bonds and with bodies paying their own way. It would have
called that "evolution's answer" when it was the small world's edge. "Disappears" is also undefined. Replace it with:
- **Overpowered = damping decides the winner:** bodies gain on 4 of 4 seeds when damped, and do not gain (0 or below on 4 of 4) both when loose and when paying
  their own way. Then halve the damping. The loner share is reported, not used as a trigger.

**Jay's three choices:** none is a mistake. Genes first is right. Damped is fine once the loose world is added. Accepting "not chosen" is right, but only with the spread-out start; from zero it would mean "not tried".

## Q9. Jay's prediction and the judging rules
| Part | Problem | Use instead |
|---|---|---|
| g0, g2 bond | "Above its twin" has no size, and 25 % in bodies is reachable by drift: in the toy *stay* 0.1 already puts 22-26 % in bodies, and drift alone reaches 0.21 | "Chosen" by the Q5 rule in both guilds; body share is report only |
| g1, g3 stay loners | Under 10 % in bodies fails by drift even if bonding is mildly harmful | HELD if "rejected" in both; FAILED if "chosen" in either; otherwise not shown |
| g0, g2 dominate | Compared across separate worlds, where near-identical runs already differ by up to 54 % in a guild | Joint share up by at least 5 points on 4 of 4 seeds, with the counts shown, so a fall in g1 and g3 is not mistaken for a rise |
| Whoever bonds wins | "In every guild" contradicts the first bet: if bonding wins in g1 and g3 they should not stay loners | Judge it only in guilds where bonding is "chosen": bonders reach 60 % or more of the Tied world on 4 of 4 seeds. Jay should confirm that this is what they meant |

The 5-point and 60 % bars are my judgement, not computed. With a spread-out start most creatures begin in bodies, which is one more reason to drop the body-share bars.

**Order of 1b and eating.** Jay's instinct is good: ties between strangers have little reason to pay until there is something to defend against. Suggested order: step 1, then 1b with
its own study, then eating (B8) run with 1b on and off. That last pair tests Jay's idea directly.

**Claude Science's own bets, before any real run:** the sun eaters come out "chosen" in both guilds: 30 %. At least one of the waste eaters is "rejected": 50 %. If bodies win anywhere, yoked loners
explain at least half of it: 65 %. *Valve* ends below its twin in 3 or more guilds: 55 %. These are gut numbers; the toys do not support anything sharper.

## Smaller corrections
- **The "free egg stage" is overstated.** Every connected piece of a family tree has one top ancestor, cut or not, so that alone guarantees nothing. Honesty comes from how FEW births lie between
  a piece's members and that ancestor. Large toy bodies were 8-12 generations deep, and every birth mutates. Record generations below the root; a real egg stage means leaving as a single creature.
- **Spring safety is better than stated for trees and worse for tissue.** A 6-bond tree cannot exceed 6 + 2 x sqrt(5) = 10.47, so the load is at most 3.27 of 3.8, not 3.75. The 12 (3.75) bound applies once 1b
  allows loops, so test there or use damping 1/64 (3.38).
- Draft 3 should drop "simply moving less wins in both worlds" as a general lesson, and the line that ties sun eaters to bonding through the toy.

## Limits
One day per toy world, no brains, one food, flat strips. The strip is 12 wide, so large bodies may feel its sides. The steady push never turns in the toy; real pushes come from brains. The yoked control has the lockstep flaw above.
