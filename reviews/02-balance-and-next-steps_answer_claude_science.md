# 02 answer: measurement vs building, what next (Claude Science, 12/13)
Read: inbox 02, COMPACT-SUMMARY section 1, NK-NOTES 12/12 5:21 PM - 12/13 4:32 AM, KINMERE-DOCKET, my earlier reviews.

## Short answer
- **The last ~36 hours were mostly measurement, and that was the right call.** Phase C showed that the project's headline mechanic (evolving
  brains) did not work, and nobody knew why. One night of measuring turned that into a specific diagnosis:
  - following the food slope pays the individual
  - brains have the variation but drown it in undirected push
  - biases are dead, and outputs lean negative

  Several of those findings went straight into code (LS1). That is measurement doing its job.
- **But returns are now falling for no-brain measurement.** The no-brain world's physics is well understood. The equilibrium competition and
  the gain ladder I proposed in 01 would mostly *confirm* things, and neither would change the next build. I would drop or defer both.
- **One experiment is still worth running before building more: S1 brains with the LS1 settings.** Its result decides whether the
  brain-controlled half of the docket (field writes, bond messages, fighting, sharing, pushing) can be built on brains at all.
- After that: **colour-by-family, then poison trails** (brain-free, approved, adds variety).
- Rule for the future: **run an experiment only if you can name, in advance, a decision that one plausible result would change.**
  If not, build, and let the always-on instruments watch.

## Q1. Is effort well spent? Which measurement changed things?
**Changed a decision or a build:**

| measurement | what it changed |
|---|---|
| Phase C + audit | size-fair wiring OFF for good; turnover dropped as a measure; population and competition adopted; the Phase D ladder NOT run (saved ~7 GPU h) |
| Random-brain test (CPU, seconds) | made sense scale and slot-0 noise suspects -> `brain_noise`, `sense_shift` in LS1 |
| Code review (taxis = 3 units, rounding, dead biases, birth order) | `brain_round`, `brain_const`, the blocked-births counter in LS1; reframed the brain problem as noise, not signal |
| Taxis test + smell mechanism | settled where the old crowds came from (smell, ~0 crowds without it); showed that population is a group measure, not an individual one |
| Competition test | removed the biggest open doubt ("does sensing pay at all?"): yes, strongly, for the individual. So the brain failure is a brain problem. |

**Did not change anything (or less than it cost):**
- **RF1 food-eaten tracker:** a full spec + code + proof + planted-bug cycle, then retired as a measure because it counts recycled material.
  A cheap offline sum from existing ledger terms would have shown that first. Lesson: *prototype a new measure offline before building it in*.
- **Phase C2 re-runs** (9 x 1 year): good determinism evidence, but determinism was already well proven. One re-run would have done the same job.
- **Gentle-gain ladder** (0.1 / 0.25): genuinely interesting (smell is nearly free when gentle; crowds switch on between 0.25 and 0.5),
  but it changes no build.
- **Process cost in experiment hooks:** CT1, a throwaway experiment hook that is not saved and not a world option, got a Sonnet proof plus
  planted bugs. For hooks like that, a smoke check plus an exact rerun of the default is enough. Keep the full proof ceremony for sim features.

Overall: the measuring was worth it because it was **aimed at a failing core feature**. The risk now is measuring the no-brain world for its
own sake. It is interesting, but it is not what the mission (an interesting, evolving sim) is waiting on.

## Q2. Decision value of the three items I proposed in 01
- **(a) Equilibrium competition (followers vs wanderers from a settled world).**
  - Likely result: followers still win (+4.4 to +6.8 log-odds in an already full world).
  - If instead rare followers lose (negative frequency dependence), that is a nice science result, but **no build changes either way**.
    Low decision value. **Defer.** If it is ever run, run it as a control inside the brain experiment, not on its own.
- **(b) Competition gain ladder.**
  - It would tell you how small a consistent response is enough to win, i.e. how quiet brains must be.
  - That only matters if the brain experiment (c) fails, as a diagnostic.
  - **Run it only if (c) fails** (two short runs, minutes).
- **(c) S1 brains with LS1 settings.** **High decision value, run it.**
  - Brains evolve a slope response (response index moves off 0 toward following, families with followers take over, S1 beats scrambled S1):
    **brains work**, so brain-gated field writes and later bonds/fighting are worth building on them.
  - They do not: brain-output features would inherit the same problem. Then either rework the brain design (inputs, output
    noise, push cap, mutation scheme) or deliberately take the brain-free route for variety (chemistry, poison, environments) for now.
  - Either way the next build changes. Pre-register that gate before the run.

## Q3. Next three work items, in order
1. **Brain gate experiment (S1 vs S1-scrambled, LS1 settings).**
   - First pick the settings with the random-brain test on CPU (seconds): which `brain_noise` / `brain_const` / `brain_round` combination
     raises the share of brains with |r| >= 3 at a typical slope without making pushes louder.
   - Then H64, gain 0, ~1,000 founders, 3 paired seeds, 2 arms. Measure the response index at days 0/1/2/4 (families collapse within ~2 days,
     so the early days matter most), plus family shares and speed.
   - About 2-3 GPU hours. Write the gate (what result means go, no-go or rework) before running.
2. **Colour-by-family in the viewer, plus the field-overflow guard.**
   - Cheap, already wanted by the Owner, uses the family IDs that now exist, and serves the "interesting to watch" half of the mission.
     It also makes family collapse and takeovers visible, which helps judge every later feature by eye.
   - The overflow guard is a prerequisite for item 3.
3. **Poison trails (chemistry-based, no brain needed).**
   - The first new mechanic in a while, approved, independent of the brain gate, and the docket's best bet for lasting variety.
   - Ship it with one small pre-registered on/off study (3 seeds, population + families + diversity), not a big campaign.

**Not chosen:**
- **The Phase D founder ladder (~7 GPU h):** family collapse (1,000 -> ~70 families in a day) shows that founder count buys diversity for about a
  day. The ladder answers a question that the brain gate makes moot either way.
- **Bonding (B1-B7) now:** the most complex item, and most of its interesting parts (messages, letting go) are brain outputs. It should wait for the gate.
- **The equilibrium competition** on its own (see Q2a).
- **Universe search:** it needs emergence metrics first.

## Q4. A simple rule
Before any experiment, write three lines:
1. **"If the result is X, we will build/decide ___; if Y, we will ___."** If both lines name the same next step, don't run it. Build instead.
2. **Cost cap:** an experiment may cost at most about **one third of the build it informs**, or one overnight GPU slot, whichever is smaller.
   If it needs more, shrink it first: small worlds, fewer days, CPU-only checks.
3. **Prediction + read rule written first** (the team already does this well). Also add *what to do if the read rule breaks*, e.g. shares that saturate.

Two companion habits:
- **Every new mechanic ships with one small on/off study** (3 paired seeds, the always-on instruments: population, families, crowds),
  and then the team moves on. Bigger studies only when that small one surprises.
- **Prototype new measures offline** from data already logged before building them into the recorder (the RF1 lesson).
