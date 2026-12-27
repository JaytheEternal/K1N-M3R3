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
