# Stage 0a: can our reading see a gene we know helps?

Written 12/26/2026, before the run. Plan: `spec-BONDS.md` (draft 9). Exact rules and bars: `spec-GENES.md`, "The reading".

**The run.** No bonds. Two starting worlds on the natural map, 16 days each, one after the other. Gene 0 makes a creature's whole step up to 10 % cheaper; genes 1 to 9 do nothing.

| World | Start | Gene seed |
|---|---|---|
| 0a-mixed-s1 | runs/natural/nat-mixed-s1-world.npz | 11 |
| 0a-spec-s7 | runs/natural/nat-spec-s7-world.npz | 17 |

Each: `python -B gpu/bp_terrain.py --start <start> --arm nat --days 16 --out <folder> --name <world> --genes <seed> --test-gene 10 --closeups 1,8,16`
Then: `python -B gpu/gene_report.py <folder>/0a-mixed-s1 <folder>/0a-spec-s7 --gene 0 --idle 1-9`

**What counts (draft 9 says "the reading must find it" and leaves the detail open; settled here by Claude before the run).**
- **Spotted:** "sign for" in at least one of the five ways of life, and "sign against" in none.
- **Missed:** anything else. Then the study changes before anything is spent on bonding.
- The full table is shown either way. A way of life without a sign is one where even a 10 % advantage stays hidden with two worlds, and stage 1 is read with that in mind.
- Both worlds must be valid with an exact energy book. If not, it is a broken run, not a miss.
- Spotting 10 % does not prove we would spot 5 %. The idle genes of these runs show the real luck, and from it we work out how small an advantage we would still see.

**Reported for each of the five ways of life on its own:** the reading, its word, and the smallest advantage we could still have seen. That size is the effect we would find 80 % of the time: the bar plus 0.84 standard errors, from the idle genes of these runs, in extra descendants a day. Where the test gene is spotted it is also given as "a gene this much cheaper", by simple proportion to the 10 %. Where it is missed, a later "no sign" for bonding in that way of life says little.

**Bets, before the run**
| Who | The reading spots the gene | Note |
|---|---|---|
| Jay | 60 % | "I just expect a potential bump along the way" |
| Claude | 75 % | |
