# 09 answer: forests as moving food + FP1 (Claude Science, 12/13)
Read: inbox 09, spec-FP1.txt (OWNER IDEA through STUDY), the prototype's rules and SETTINGS. I did not open the picture or re-run anything.

## Short answer
Forests are a better idea than vents. Jay was right that I'd like it: it is a living, self-organising food source (an "excitable medium",
the same class of system as forest-fire and heart-tissue models), so the patches move *because they live*, not because of a script. The prototype
has already found the right regime (separate travelling rings).

Five recommendations:
1. **Energy: "capture and release", plus a forest share of the sun.** Keep the planet's income fixed, but route part of it through trees,
   so forests are clearly richer *and* keep feeding at night.
2. **No creature -> tree feedback in v1** (agree).
3. **Slow fronts are fine.** The brain test becomes **habitat choice** ("stay in the forest, turn back at its edge"), which is cleaner than chasing.
4. **Give forests their own random stream**, independent of creatures. Then every arm of a paired seed has the *identical* forest, which is a large gain in statistical power.
5. **Start studies from a mature (~30-day) forest**, 4 days each, and reuse the forests-off gate already run.

## Q1. Is the model sound? The 8-35% cover swing
Yes. A two-state random rule with a recovery variable (soil) is the standard stochastic excitable medium (SIRS / Greenberg-Hastings type).
Rings and spirals are its signature. Smooth equations synchronise, as your runs 1-2 found. The swing has two likely causes:
- **A start transient:** everything begins on the same soil. **Check first:** start from random soil per square and run 120 days. If the
  swing decays, it is only start-up, and a mature start (Q6) removes it for free.
- **Global synchrony through the light**: cos(latitude) is the same at every longitude. **Fix: quenched disorder.** Give each square a fixed
  random factor (e.g. +-30%) on soil refill k or on the regrow threshold s_grow, from the seed. This is the standard way to desynchronise excitable media.
  It is cheap (one hash per square) and keeps fronts local.

More sprouting (Claude-Project's view) also helps, but it raises nucleation everywhere and can bring back flicker. I would try disorder first.
Note: a global swing changes total food, and so the population over time. It is a mild noise source for paired comparisons, so it is worth damping, but not a blocker.

## Q2. Energy: which version gives brains the clearest payoff
**Recommend: capture and release, plus a forest share.**
- **Planet income stays fixed** (ledger: sun_in unchanged).
- **Split it.** A share `forest_share` (e.g. 0.5) of sun_total is delivered **only to forest squares, in proportion to their cover x light**,
  into a **tree store**. The rest falls on every square as today.
- **Fruit:** the store releases into channel 0 at a slow rate (e.g. ~1/4 of the store per day). Forest food is therefore richer *and*
  continues through the night.
- **Ledger:** the tree store is a new stock and must be counted in the totals. When trees die, their store goes to detritus (channel 1).
  No energy is created anywhere.

Why this one:
- Forests are ~1/cover times richer per square, and the contrast is a setting (`forest_share`).
- They are the only food at night, which gives a strong, second reason to stay in them.
- "Shade only" (forests reduce ground light, only fruit feeds creatures) gives an ambiguous payoff: forests could be *worse* than open
  ground at noon. Leave shade for weather.

## Q3. Creatures harming trees
Agree: **not in v1**, so that forests are the one new mechanic, and so forest dynamics stay independent of creatures (point 4). Later,
grazing or trampling creates feedback (forests retreat from crowds), which is a natural, harder brain problem and a good v2 layer.

## Q4. Front speed vs creature speed
**Slow is fine, arguably better.** Fronts at ~3 deg/day make a forest a *place*. The band is ~10 deg thick, and a random walker drifts
~15 deg per 0.1 day, so it leaves the band within hours. **Staying needs turning back at the edge**, which is exactly what the S1 food
slope provides (fruit falls off across the edge). Add night-time feeding, and habitat choice pays every single day.
Faster fronts brought planet-wide boom-bust (run 6) and add nothing the brain test needs.

## Q5. Groundwork hooks with forests
Still right: the sense table, relative slope, light here, the recorder. Changes:
- Make sense kinds generic over **layers**, not only field channels: "level here" for any channel *or* slow layer (trees, soil, later clouds).
- **Add the row "tree cover here" now.** It is a direct habitat sense and the cleanest input for a reflex like "in forest: slow down".
- **Skip "soil here"** until creatures can affect soil.
- **New log, and the best single measure for this study: forest occupancy.** For each arm (and each family), the share of creatures on
  squares with cover >= 0.5, divided by the planet's forest cover share. 1 = random; above 1 = they stay in forests. It is simpler and more
  direct than the chemotactic index here. Report it with the smell 0 / 0.5 controls.

## Q6. Study design
- **4 days is enough** if the study starts from a **mature forest** (~30 days, spun up without creatures, which is cheap because the forest
  runs alone). The question is habitat choice at any moment, not a full ~5-day episode. Fronts move ~12 deg in 4 days, about one band width,
  so creatures do see the forests move.
- **Same forest in every arm of a seed:** with no feedback and its own hash stream, the forest is identical across arms. Make that a rule
  in the spec and test it (the forest field at day 4 is byte-equal across arms of one seed).
- **Trim the arms (~1.6 h instead of ~4.6 h):**
  - **Forests ON:** S1 vs scrambled, 8 paired seeds (16 runs).
  - **Forests OFF:** reuse the full-start gate (same Step-A settings, 10 seeds); do not rerun it.
  - **Smell controls:** no-brain smell 0 / 0.5 in forests ON only, 3 seeds (6 runs). They calibrate the measure and are low-noise.
- **Primary:** the paired delta of the selection differential (as in the gates), plus **forest occupancy S1 vs scrambled**.
  - GO for "forests are where brains pay": delta > 0 in >= 7/8 and larger than the forests-off gate's mean (+0.42).
  - Supporting: occupancy above the scrambled arm in >= 7/8 seeds.

## Q7. Weather: reserve anything?
Only one cheap hook: **a per-square light multiplier buffer** in the sun step (default 1.0 = today, bit-identical). Clouds then become
"write that buffer", and the "light here" sense picks them up automatically. Rain refilling soil fits the existing soil layer as an
extra refill term later. No channel needs reserving now.
Weather is worth it scientifically. Unpredictable environments are the classic condition under which *sensing* beats fixed habits,
so weather should raise the payoff of brains further.

## Aside: the CF1 overflow finding
Creature energy overflowing in a small full world (N16, step 393) suggests creatures pile up energy when they can't split (room full).
A clean fix: **cap absorption** so a creature never holds more than some maximum (e.g. 4x split_at). Any excess simply stays in the field, so the ledger stays exact.
Worth adding with FP1, since forests concentrate food.
