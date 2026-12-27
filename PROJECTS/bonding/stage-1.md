# Stage 1: does evolution choose bonding, and in whom?

Written 12/27/2026, before the runs. Jay's go: 12/27, 1:50 AM ET ("Yes you may, then we check in with claude science for results."). Plan and bars: `spec-BONDS.md` (draft 9), unchanged. Exact reading: `spec-GENES.md`, "The reading".

**The runs.** Four, one after another, 16 days each, natural map, no harm, brains fixed at 16. *Stay* (gene 0) and *valve* (gene 1) start spread from 0 to 1; genes 2 to 9 do nothing. Everybody starts single.

| Run | Start | Gene seed | Valves (energy sharing) |
|---|---|---|---|
| s1-mixed-free | nat-mixed-s1 | 21 | free |
| s1-mixed-shut | nat-mixed-s1 | 21 | shut |
| s1-spec-free | nat-spec-s7 | 27 | free |
| s1-spec-shut | nat-spec-s7 | 27 | shut |

The gene seeds are new, because day 1 with seed 11 was already looked at in stage 0.

Each: `python -B gpu/bp_terrain.py --start runs/natural/<start>-world.npz --arm nat --days 16 --out <folder> --name <run> --genes <seed> --bonds <free|shut> --closeups 1,8,16`
Then, for free and for shut: `python -B gpu/gene_report.py <folder>/s1-mixed-<x> <folder>/s1-spec-<x> --gene 0 --idle 2-9`, and `--gene 1` for the free pair.

**What counts** (draft 9): a *sign* for or against is at least 3.5 standard errors from the idle genes over the two worlds, with the plain gap on day 16 pointing the same way. The plain gap is always shown. A sign is a reason to go on, not a result. Under 4,000 creatures: no test. "No sign" in own-waste eaters says little (stage 0a: only an effect like an 8 % cheaper step would be seen there).

| Valves shut | Valves free | Meaning |
|---|---|---|
| for | for | Bonding pays, with or without sharing |
| for | not for | Being attached pays, sharing spoils it |
| not for | for | Bonding pays because of sharing |
| against | against | Being attached itself costs |

**Broken, stop and fix:** a book is off or a run is invalid; fewer than 100,000 creatures at the end (they start with about 350,000); or one body holds more than a tenth of all creatures. The last two numbers were left open by draft 9 and are set here.

**Bets, unchanged, all written before any bond ran:** Jay's first (waste eaters stay loners, sun eaters bond) and second (all end up choosing bonding over time), Claude's (sun eaters evolve bonding, waste eaters mostly stay single, valves nearly shut) and Claude Science's. Wording in `spec-BONDS.md`.

What was already known when this was written: in stage 0, after one day, average *stay* had risen in waste eaters and fallen in the other four. That is one day of one world with sharing on.

**Order of reading:** Jay watches the films and says what stands out, and that is written down here. Then the numbers. Then Claude Science checks them.

## What Jay saw, before any gene number was opened
**First world (mixed start), both films, 12/27/2026, 2:58 AM ET, own words:** "Wow Heron, these latest videos are fucking AMAZING!! Im seeing the sun eaters break off from their normal waves and settle into little groups in s1-mixed-film-both !! Sharing on also seems to have a decent sized impact, visually its hard to tell right now what that is though. I hope this visual breakdown is a bit more useful than my normal ones."

Seen by both of us at that time: the shares of body sizes printed at the top of the bodies film.

**First world, 3:00 AM ET, with a capture of day 3.41 of the same film, own words:** "Take a look at this capture, in between the sun, the spots of yellow there, maybe im ignorant but i did not see those in our previous videos. They appear to be moving around. The close up showed many chains as expected, but these wide out views are where the interesting things are taking place, to me anyways."

How it is read (Claude): "in between the sun" is the dark side. Question to check on existing films: are there more plains eaters on the dark side, and are they more bunched up, than at the same time of day in the same world without bonds (stage 0a's `0a-mixed-s1`)?

**First world, 3:02 AM ET, on the same dark-side patches, own words:** "Yes I cant show without multiple captures, but we will get those later, the yellow specs in the dark appear to be moving. I suspect what you said, leftover food, or perhaps bonded groups can survive the night by outpacing how much starvation they experience? I have no clue, we need numbers for that."

**Second world (specialist start), 12/27/2026, 3:09 AM ET, with four captures** (day 2.25 and day 8.41 of the way-of-life film, day 5.54 of the bodies film, and the last-day close-up), **own words:** "First screencap film 1, yellow groups consistent over multiple days. Sharing off, that same spot, taken over by other creatures. Third screencap, Sharing on appears to have more creature movement across the world in general, Fourth screencap, sharing on appears to have better spacing for some reason."

Known to Jay by then: the first world's dark-side check, further down.

## The runs
All four finished on 12/27/2026, between 1:52 and 3:03 AM. None is broken: 0 invalid, bond book and body checks held at every table row, 370,000 to 376,000 creatures at the end, largest body ever 1,335.

## The dark-side check, first world only (the second waits until Jay has watched its films)
From existing recordings. "Dark" = well past sunset. "Without bonds" = stage 0a's `0a-mixed-s1`, the same start, which had a small built-in gene advantage. Day 1 of the clean day `c1`, without that advantage, agrees with it.

| Day | Plains eaters in the dark, % of all plains eaters: sharing on / off / without bonds | Patchiness there (0 = scattered at random): on / off / without bonds |
|---|---|---|
| 1 | 1.7 / 1.9 / 1.5 | 6.7 / 8.0 / 2.1 |
| 4 | 2.7 / 3.1 / 1.8 | 8.3 / 7.7 / 1.6 |
| 6 | 4.2 / 3.6 / 1.7 | 10.3 / 8.7 / 1.8 |
| 8 | 3.8 / 3.5 / 2.2 | 10.5 / 11.7 / 3.3 |
| 16 | 1.8 / 1.4 / 1.5 | 20.7 / 27.0 / 5.0 |

- **The patches are new, and they come with bonds, not with sharing.** Grass eaters show the same.
- **Tied more often in the dark:** plains eaters 66 % in the dark against 46 % in the light (sharing on), 67 against 57 % (off), all 16 days. Counted on squares with only that way of life. This fits tied creatures lasting longer *and* tied creatures being left behind by the sun; it cannot tell them apart.
- **Leftover food:** at the end of day 16 the squares under plains eaters in the dark hold about twice the food of those in the light (0.024 against 0.012 with sharing on, 0.028 against 0.011 off). The same is true without bonds (0.029 against 0.012), so food alone does not explain the new patches.
- **Not answerable from these recordings:** whether tied creatures live longer into the night than single ones. No recording follows the same creature through a night. That needs a short extra run from a saved world.

Scripts: `proofwork/night_groups.py`, `proofwork/night_state.py`.

## The numbers, opened 12/27/2026, 3:15 AM ET, after Jay's words on both worlds

*Stay* (gene 0): extra descendants a day for a gene of 1 against 0, measured against the eight idle genes, two worlds together. "Errors" = standard errors of the idle genes; the bar is 3.5. "Plain gap" = average *stay* minus average idle gene on day 16.

| Way of life | Sharing off: effect (errors), plain gap | Word | Sharing on: effect (errors), plain gap | Word |
|---|---|---|---|---|
| Waste | +0.66 (4.1), +0.20 | **sign for** | +0.60 (2.9), +0.17 | not shown |
| Grass (sun food 1) | -1.08 (2.9), -0.11 | not shown | -1.30 (5.0), -0.15 | **sign against** |
| Plains (sun food 2) | -0.45 (2.5), -0.11 | not shown | -1.46 (7.7), -0.21 | **sign against** |
| Own waste | -0.26 (1.5), +0.02 | not shown | -0.07 (0.2), -0.05 | not shown |
| Everything | +0.14 (1.1), +0.07 | not shown | -0.06 (0.4), +0.05 | not shown |

*Valve* (gene 1, higher = shares more), sharing on: against in all but one, and only plains eaters pass the bar.

| Waste | Grass | Plains | Own waste | Everything |
|---|---|---|---|---|
| -0.56 (2.7), -0.30 | -0.58 (2.2), -0.24 | **-0.93 (4.9), -0.17: sign against** | -0.22 (0.6), -0.09 | +0.05 (0.3), -0.15 |

With sharing off the valve does nothing, and it shows nothing (largest: 1.6 errors). That is the check that the reading doesn't invent signs.

**What it says**
- **Waste eaters: staying tied is favoured.** Passed with sharing off. With sharing on the effect is almost as large, but the idle genes scatter more and it misses the bar. Both worlds agree in both cases. This is no evidence that sharing spoils it.
- **Sun eaters: staying tied is selected against when energy is shared,** in both worlds and both foods. With sharing off it points the same way in both worlds but misses the bar; that does not mean it costs nothing there. This pattern (off: not shown, on: against) has no row in the table above. That sharing makes being tied cost *more* is supported for plains eaters only, not for grass eaters (corrected after consult 30).
- **Sharing less is favoured in plains eaters,** and points that way in three other ways of life.
- These are signs from two worlds, not verdicts. Ten tests of *stay* and five of *valve* were read.
- The averages did not move steadily: *stay* in plains eaters fell from 0.50 to 0.22-0.35 by day 4 and then partly came back in three of the four runs. The brains and the crowd changed over the same days, so the size of the effect may depend on the day.

**The bets**

| Who | Bet | Stage 1 |
|---|---|---|
| Jay, first | Sun eaters bond, waste eaters stay loners | Points the other way for both |
| Jay, second | All ways of life end up choosing bonding | Not supported: against in two, for in one, two show nothing |
| Claude | Sun eaters bond, waste eaters mostly single, valves nearly shut | First two point the other way. Valves: lower than idle genes in all five on the plain gap, not nearly shut (0.20 to 0.41 on day 16) |
| Claude Science | Sun eaters "chosen" in both, 30 %; a waste eater group "rejected", 50 %; valve below its twin in 3 or more, 55 % | First two point the other way. Valve: below the idle genes in all five (plain gap); the twin gene is no longer in the design |

Verdicts on bets wait for four worlds; a bet is not lost on a sign.

## Jay's four sightings, checked in the films and tables of both worlds
Script: `proofwork/sightings.py`. "No bonds" = stage 0a's runs from the same starts; their creatures had a small step-cost gene, so speed is not a fair comparison there.

| Sighting | World 1: on / off / no bonds | World 2: on / off / no bonds | Reading |
|---|---|---|---|
| Yellow groups at the same places: likeness of the plains eaters' night map to the next night's (1 = same) | 0.71 / 0.73 / 0.76 | 0.63 / 0.64 / 0.75 | **Yes, they return,** but without bonds too: the place matters |
| The same, 4 nights later | 0.29 / 0.30 / 0.42 | 0.30 / 0.28 / 0.47 | The places shift within days, faster with bonds |
| Others take the spot over with sharing off: plains eaters among all creatures in the patches of days 2-3, %: days 2-3, 5-8, 9-16 | 37, 34, 17 / 44, 30, 14 | 22, 20, 7 / 24, 7, 11 | **Yes on days 5-8 in world 2.** Not clearly in world 1. Later the patches fade either way |
| More movement with sharing on: mean speed, days 2-16 | 0.3021 / 0.3005 | 0.3047 / 0.3008 | **Right direction in both, tiny:** 0.5 and 1.3 % |
| Alone, % of all creatures, days 2-16 | 42.2 / 38.6 | 46.3 / 39.6 | With sharing on, bodies are smaller, which may be the reason |
| Better spacing: unevenness on the lit side (0 = random) | 0.210 / 0.221 / 0.176 | 0.200 / 0.212 / 0.176 | **Right direction in both, about 5 %.** No steady difference on the dark side |

One number per world and no measure of luck between worlds, so small differences here are observations, not findings.

## The dark-side check, second world
- **Patchiness repeats:** plains eaters in the dark 8 to 20 with bonds, 2.3 to 5.0 without, all days.
- **More of them in the dark does not clearly repeat:** day 6: 1.4 % with sharing on, 0.8 % off, 1.1 % without bonds.
- **More often tied in the dark repeats:** plains 63 against 43 % in the light (sharing on), 67 against 53 % (off).

A reading that fits, not tested: creatures that are tied keep up with the sun less well and are left behind in clumps. That would also be a cost of bonding for sun eaters. The night-following run (Jay's go: 12/27, 3:11 AM ET) tests the other half, whether tied ones last longer once they are in the dark.

## For Claude Science
1. Is "sign against" in both sun eaters with sharing on, and "sign for" in waste eaters with sharing off, sound under this reading? Can the way of counting descendants (by day-old ancestor, within one way of life) favour or punish *stay* without real selection, for example because a tied child sits next to its parent?
2. Does the difference between sharing on and off hold up for plains eaters (-1.46 against -0.45), or does it need four worlds?
3. *Stay* dropped fast and came partly back. Is one number over days 2 to 16 still the right summary?
4. Does anything here change what stage 2 should be?
