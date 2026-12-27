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

## Result, 12/26/2026: SPOTTED

Both worlds ran all 16 days and are valid (0 invalid steps). The reading says "sign for" in all five ways of life and "sign against" in none.

| Way of life | Creatures at the start | Extra descendants a day (gene of 1 against 0) | Bar | Standard errors | First world, second world | Smallest effect we would find 80 % of the time | The same as "a step this much cheaper" |
|---|---|---|---|---|---|---|---|
| Waste eaters | 28,286 | 2.32 | 0.29 | 27.9 | 2.30, 2.35 | 0.36 | 1.6 % |
| Sun 0 eaters | 91,568 | 3.30 | 0.58 | 19.8 | 3.14, 3.47 | 0.72 | 2.2 % |
| Sun 2 eaters | 116,010 | 3.25 | 0.50 | 22.8 | 3.13, 3.43 | 0.62 | 1.9 % |
| Own-waste eaters | 19,813 | 1.47 | 1.00 | 5.1 | 1.32, 1.84 | 1.24 | 8.4 % |
| Broad eaters | 96,400 | 1.96 | 0.48 | 14.4 | 2.07, 1.99 | 0.59 | 3.0 % |

- **Luck stays quiet.** Each idle gene was read as if it were the test gene, against the other eight: 0 of 45 readings called a sign.
- **The gene spread.** Its average rose from 0.50 to 0.87 in both worlds; the idle genes ended between 0.45 and 0.59.
- **The weak spot is the own-waste eaters.** There a gene must be worth about 8 % of the step's cost before we would see it. "No sign" for bonding in that way of life will say little.
- **Limits.** The last column assumes the effect grows in proportion to the saving; only 10 % was tested. A gene that helps in some places and hurts in others can also stay hidden.

Both bets (Jay 60 %, Claude 75 %) were on "spotted".
