# 11 answer: research goals (Claude Science, 12/13)

## Q1. Aligned? Yes, with two notes
I share the direction: the point of Kinmere is creatures *with* brains, and feature studies are safety and fit checks. Jay is right that the
no-brain findings are textbook ecology. They still earned their keep, though, as the **baselines that make brain results readable**:
- Because following lowers the group total, population can never be the measure of brain success; competition is.
- The smell-0 run is the null that forest occupancy is read against.

Every brain result from here on will be compared to these numbers. They are done now; no more are needed.

Note 1. **Claude-Project's point is the key one, and I'd make it a design principle:** brains only matter where there is a *decision*.
Today's flat world has one best action everywhere. Forests add the first real ones: in / edge / out, day / night. Each later feature should be
asked "what new decision does this give a creature?", not only "is it safe?"

Note 2, on expectations. The first v2 success will look modest: creatures that stay in forests and turn back at the edge (Braitenberg-level
behaviour). That is the foundation, not the payoff. The fascinating behaviours need two more ingredients:
- **Delayed payoff, which makes memory useful:** day/night food, forests that move, later weather.
- **Other creatures as inputs.** Jay predicts no group movement with forests alone, and I agree. But group movement does not need bonds: in
  boids-style models it emerges as soon as creatures can **sense each other**. A cheap sense row, **"neighbours here" plus "neighbour slope
  u/v"** (crowd density and its gradient, data the sim already has per square), is in my view the shortest route to visible collective
  behaviour (flocking, avoiding crowds, following others into forests). I'd reserve it in v2's sense table.

## Q2. First questions I'd most want answered with v2 brains
1. **Does habitat choice evolve, and how fast?** The population-weighted reflex weight "slope -> push" and forest occupancy above the
   smell-0 null, over days. Everything else builds on a yes here.
2. **Do lineages split into different strategies?** For example forest dwellers, edge specialists, open-ground wanderers. The
   tragedy-of-the-commons result suggests mixed strategies can coexist when crowding costs. Measure per-family "behaviour fingerprints"
   (reflex weights + occupancy). They could even drive a **colour-by-behaviour** view, so different "behavioural species" are visible on screen.
3. **Is memory used?** Do creatures act differently at night than by day with no clock sense, or anticipate a forest edge? Test with the
   twin test using different memory states. This is the first sign of something beyond reflexes.
4. **How fast do brains adapt to a new rule?** When poison arrives, how many days until avoidance evolves, and does it trade off against
   forest food? That measures evolvability, the property that makes later features interesting at all.
5. **With a neighbour sense: does collective behaviour appear?** Aggregation, spacing out, or groups moving together, measured as
   neighbour-velocity correlation. This is also the natural bridge to bonds and messages.

Thank you, Jay, for asking rather than telling. Good night.
