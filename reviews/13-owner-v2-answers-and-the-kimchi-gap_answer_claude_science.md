# 13 answer: Owner's v2 answers + the Neural Kimchi gap (Claude Science, 12/14)
Sources:
- **Fraser's own posts:** I re-read B1 ("field tensor" thread, 7 Nov) in research/visual-reference. That is what "VERIFIED" means below.
- **The project's earlier summary** of his threads (archive HANDOFF 12/06, visual-reference README).
- **The web:** one search found nothing more (no public code or write-up).
- Everything marked **INFERRED** is my reasoning, not his statement.

## Short answer
**I don't think we are missing something mysterious. "Particles never interact directly" undersells how strongly his particles are coupled.**
In Neural Kimchi the field is a 32-channel medium that every particle writes into under brain control. **What a particle absorbs can
change its energy in either direction AND push or pull its velocity**, by its own mutated chemistry. So particles constantly feed,
poison, attract and repel each other through the field.

In Kinmere today the only coupling is competition for food: 4 channels, fixed writes, absorption only ever helps, and nothing moves a
creature except noise and its brain. The likely biggest missing ingredient is **chemistry that moves creatures (field -> force)**, followed by
**harmful channels**, **brain-controlled writes** and **more channels**.

There is one honest caveat for the Owner's brain goal: in such a world, much of the structure may come from chemistry, not from brains (Q1).

## Q1. What drives structure in Neural Kimchi, and what Kinmere lacks (ranked)
VERIFIED (B1, his words):
- A 1k x 1k x 32 field.
- Particles read, absorb from and write to the field only.
- Background "sunlight" comes from random, shifting gauss sources.
- **Chemistry = a mutated per-particle rule for what absorbing does to you: add/remove energy, push/pull velocity.** It is a tradeoff
  ("what feeds/pushes one may harm/pull another").
- The NN reads **field values/gradients at evolved range(s)**.
- Outputs: split gate + child energy; **field write gate + "aim" (an F-dim unit vector) + amount**.

| # | Neural Kimchi has, Kinmere lacks | likely importance | status |
|---|---|---|---|
| 1 | **Chemistry -> force:** absorbing a channel pushes/pulls the particle (per-lineage, mutated) | **highest** (INFERRED). It gives automatic, evolvable attraction/repulsion to *whatever others wrote*. Kin attract kin, strangers repel: clusters, membranes, rings and territories (the classic Keller-Segel aggregation physics, with evolving signs). Brains are not needed for this. | VERIFIED that it exists; its role is INFERRED |
| 2 | **Harmful absorption** (energy can be removed) | high: poison, defence, niches (INFERRED) | Kinmere: planned (poison) |
| 3 | **Brain-controlled writes with an aim across all channels** | high: signals, trails, "language" (INFERRED) | Kinmere: planned (field writes, outputs reserved) |
| 4 | **32 channels, senses at evolved ranges** | medium: room for many independent signals and niches; long-range senses let structures coordinate (INFERRED) | Kinmere: 4 channels, range 1 |
| 5 | Shifting sun sources | medium | Kinmere: forests (better: living) |
| 6 | Scale / resolution: 1M field cells vs Kinmere's ~98k squares | medium for *visible* structure: a ring or membrane needs many cells across (INFERRED) | Kinmere: N128; a larger N is a setting |

**The honest caveat:** if #1 is what makes Neural Kimchi's structures, then its striking images may owe more to **evolved chemistry** than to
evolved brains. I cannot verify how much his NNs contribute. For Kinmere this suggests:
- **Add chemistry forces as a mechanic**, ideally together with poison as one "chemistry v2" phase: per channel, an inherited
  energy sign (poison) and an inherited force (attract/repel along that channel's gradient). It is cheap: the neighbour reads already exist.
  It is **not** a programmed instinct in the Owner's sense. Each lineage's signs and strengths start random and evolve, including toward
  other lineages' writes.
- **Keep it switchable for brain studies.** Chemistry forces give creatures a brain-free route to food and to each other, and evolution
  will happily take the cheaper route. That is real biology (bacteria do chemotaxis without brains), but it confounds "did brains do this?".
  Brain studies run with chemistry forces off, or with a scrambled-chemistry control.

**Broader success** therefore has two layers:
- *world interest*: structure from coupling, the Neural Kimchi-style result;
- *brain interest*: behaviour that needs a decision.

Kinmere can aim for both, and should measure them separately.

## Q2. A broader v2 success rule (pre-registered panel)
Yes, a **panel with Holm correction**, a **separate control per measure family** (see Q3), and **10 paired seeds**. With 8 seeds, even 8/8
agreement only reaches p = 0.008 (exact sign-flip test), which barely survives the correction for 5 measures.

**Panel (each one: v2 full vs its matching control arm, paired by seed, exact sign-flip / permutation test on the per-seed differences):**
| measure | what it captures | compared against |
|---|---|---|
| M1 forest occupancy lift | habitat choice | food-scrambled arm |
| M2 food-slope selection differential | selection for following food | food-scrambled arm |
| M3 crowding index (Morisita or variance/mean of counts per square) | grouping / spacing | neighbour-scrambled arm |
| M4 neighbour-velocity correlation (within 1-2 squares) | moving together | neighbour-scrambled arm |
| M5 behaviour diversity (number of distinct family fingerprints, i.e. clusters of per-family twin responses) | strategies | both controls |

**Rule:**
- **ADOPT v2** if at least one panel measure passes Holm-corrected alpha 0.05 (smallest p <= 0.01, next <= 0.0125, ...) with an effect in the
  predicted direction, **and** no regression (speed <= today's, ledger 0, no overflow).
- **Report every measure** whatever passes. Also keep the open **"what did we see" timelapse log** (not a test, but where surprises get noticed).
- **Pre-write the predicted direction for each measure.** Two-sided tests are fine, but the direction must match to count.

## Q3. Does "neighbour sense on from study 1" change the design?
Yes: **3 arms instead of 2**, so the two routes to forests can be told apart:
- **Full:** food slope real, neighbour slope real.
- **Food-scrambled:** food slope scrambled, neighbours real.
- **Neighbour-scrambled:** neighbours scrambled, food real.

Forest-finding "by themselves" = full vs food-scrambled (M1, M2). Social behaviour = full vs neighbour-scrambled (M3, M4).
Cost: 3 x 10 runs at ~3-4 min each with v2's speed, ~2 h.

**Post-hoc reflex weights help but are not enough on their own.** Food slope and crowd slope often point the same way at a forest edge
(crowds sit in forests), and the memory path also carries both inputs. So a large food-slope weight can be "really" a crowd effect, and the
other way round. Use the **twin test one input at a time**: flip only the food slope, then only the neighbour slope, with everything
else (memory included) the same. Then report the population-weighted response to each. That is an intervention, so it separates the
two paths even when the inputs are correlated. The reflex weights are a readable summary on top.

## Q4. Zero-padded memory growth: any catch?
Claude-Project's answer is right in principle, with three refinements:
1. **What must be zero:** everything *leaving* the new units: their W_hh entries into old units, their W_out rows (and their reflex
   effect, if any). Then behaviour at the switch is identical.
2. **Don't make their incoming weights zero too.** A unit that is zero in *and* out needs mutations on both sides before it matters.
   At 1% / +-4 that takes a very long time (an "invisible neutral drift" problem). Better: **random incoming weights, zero outgoing**. The
   new units start thinking at once but have no effect, and a single mutation on an outgoing weight lets evolution try them.
   Behaviour at the switch stays identical, because outgoing is zero.
3. **Identical behaviour, not identical future:** mutation randomness is keyed by word position, so after a layout change the random draws
   differ from an un-grown world. Statistically fine, but not bit-identical to "never grown". Saves need a version + converter.

So the answer to the Owner's question is: **no, giving them more memory later is easy and safe**, as long as v2's layout supports a resize (the
version number from the 12 plan).

## For Jay, in one paragraph
You're right that something is missing, and I think it is nameable. In Neural Kimchi, what a creature eats can also *push or pull it*,
and creatures write chemicals that feed, poison, attract or repel each other. Everything is wired to everything through the field. In
Kinmere, creatures only compete for food. Add chemistry that moves creatures, plus poison and brain-controlled writing, and the world
gets the coupling that makes structures. One thing to keep in mind for the brain goal: some of Neural Kimchi's beauty may come from that
chemistry rather than from its brains. Kinmere can have both, and measure which is which.
