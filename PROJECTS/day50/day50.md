# Jay's 50-day world: is bonding evolving?

Claude, 12/29/2026. One world Jay ran in the viewer (lowlands, N 124, seed 2, sharing on), saved six times. Only read, never run on. There were no bets on this question before the numbers were opened.

**Short answer:** births do not explain the rise in tied creatures, the *stay* gene does. But that gene mostly climbed back from an early dip to where a gene that does nothing would sit. Only waste eaters went clearly past it, and even there it stays under our bar.

| Saved at step | Day | Alive | Tied | Largest body |
|---|---|---|---|---|
| 24,600 | 5.7 | 339,755 | 35.1 % | 247 |
| 32,800 | 7.6 | 333,469 | 41.3 % | 300 |
| 60,259 | 14.0 | 355,209 | 50.5 % | 530 |
| 94,369 | 21.9 | 354,719 | 58.4 % | 371 |
| 166,722 | 38.8 | 348,574 | 63.1 % | 818 |
| 212,710 | 49.5 (the viewer says day 50) | 353,926 | 64.1 % | 930 |

## Births or genes?
- **The chance of being tied, for a given *stay*, did not change in 44 days.** For *stay* 0 to 0.2 it was 18 to 20 % in every save, for 0.4 to 0.6 70 to 72 %, for 0.8 to 1 92 to 96 %.
- Of the 29 points gained since day 6, 26 come from the *stay* gene, 1.6 from the mix of ways of life, 1.3 from the rest.
- The number of creatures hardly moved either (334,000 to 355,000).

## Chosen, or drifting back?
*Stay* started spread evenly, average about 0.5. By day 6 it was at 0.20, lowest of all nine compared genes in every way of life. While an empty world fills up, tied creatures may lose out; few founder families (19 left on day 6) make luck possible too.

After that, mutation alone pulls any gene back towards the middle. Idle genes that were low on day 6 climbed as well, for example 0.26 to 0.51 and 0.33 to 0.61.

If *stay* were spread like an idle gene, 66 % would be tied on day 50 (61 to 70 % over the eight idle genes). The real figure is 64 %.

| Way of life | Average *stay*, day 6 / 22 / 39 / 50 | Against idle genes on day 50 (errors) | Tied on day 50: real / if *stay* did nothing |
|---|---|---|---|
| Waste | 0.22 / 0.55 / 0.71 / 0.78 | +0.27 (2.1) | 94 / 74 % |
| Grass | 0.22 / 0.36 / 0.38 / 0.35 | -0.13 (1.3) | 50 / 60 % |
| Plains | 0.17 / 0.33 / 0.32 / 0.38 | -0.15 (2.2) | 53 / 66 % |
| Own waste | 0.20 / 0.44 / 0.57 / 0.54 | +0.03 (0.4) | 69 / 63 % |
| Everything | 0.26 / 0.42 / 0.55 / 0.58 | +0.05 (0.5) | 78 / 71 % |

"Errors" = standard errors of the eight idle genes. The bar is 3.5.

- **Waste eaters:** above all eight idle genes on days 22, 39 and 50, never past the bar (largest: 2.3).
- **Grass and plains eaters:** below the idle genes in every save (one idle gene was lower in grass eaters on day 50). Averaged over all six saves they are 4.2 and 4.1 errors below, but that includes the early dip.
- **The same directions as stage 1** in two other worlds: waste eaters for, sun eaters against.

## The lowlands
Share of all creatures in the lowlands, %:

| Day | Waste | Grass | Plains | Own waste | Everything |
|---|---|---|---|---|---|
| 6 | 44.9 | 25.0 | 21.7 | 3.1 | 5.3 |
| 8 | 42.5 | 21.5 | 19.6 | 7.2 | 9.2 |
| 14 | 31.0 | 15.5 | 16.3 | 12.9 | 24.3 |
| 22 | 22.7 | 13.7 | 10.0 | 12.1 | 41.5 |
| 39 | 24.1 | 12.9 | 11.0 | 7.3 | 44.7 |
| 50 | 15.5 | 11.1 | 11.1 | 5.2 | 57.0 |

- **Jay saw it right:** everything eaters replaced waste eaters there (36,713 to 13,930 waste eaters; 4,358 to 51,059 everything eaters).
- **They are mostly the waste eaters' own family:** 96 % of the everything eaters in the lowlands on day 50 descend from founders that ate waste. Their diet broadened.
- The waste eaters that are left live mostly there: 80 % of them on day 50, 55 % on day 6.

## What this can and can't show
- **Can:** the tied share follows the gene, not the number of births. The directions fit stage 1.
- **Can't:** "evolution chose bonding here". This is one world, the six saves are one history and not six tests, and only 9 founder families were left at the end, so genes get carried along by lucky families.
- **The usual reading is not possible.** It counts each creature's descendants day by day. The viewer writes no daily gene files and never resets the ancestor labels. The plain gap used here is the weaker measure.
- Nothing here says that tied creatures live better, or that bodies are useful.

Commands: `python -B PROJECTS/day50/extract.py FOLDER saves/world_N124_seed2_step*.kin`, then `python -B PROJECTS/day50/report.py FOLDER`. No graphics card.
