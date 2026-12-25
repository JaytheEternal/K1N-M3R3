# TR1, the lowlands test: what the 12 runs gave (12/25/2026)

All 12 runs finished with exit 0 and valid energy books, on the final code (46c6ba0). No run met the rule for going on to day 24.
This page gives the numbers. The official verdict against section 6 of [the spec](spec-TR1.md) belongs to the thread that wrote it.
Everything here can be rebuilt with `python -B PROJECTS/terrain_report.py --out runs/tr1`; its output is in runs/tr1/report.txt.

## The bars (days 13 to 16)

| Rule | What it asks | specialist s1 | specialist s7 | mixed s1 | mixed s7 | Result |
|---|---|---|---|---|---|---|
| R1 | LOW waste eaters at least 5 %, lowest day | 7.9 % | 7.7 % | 11.1 % | 9.8 % | PASS |
| R2 | SHAM mean below half of LOW mean | 2.7 vs 8.2 % | 1.7 vs 7.8 % | 5.5 vs 11.6 % | 1.5 vs 9.9 % | PASS, mixed s1 only just |
| R3 | LOW: share in lowlands at least 1.5 x land | 4.5 x | 4.8 x | 4.2 x | 3.5 x | PASS |
| R4 | FOOD waste eaters at least 5 %, lowest day | 7.5 % | 11.6 % | 9.4 % | 11.7 % | PASS |
| R4 | FOOD one-food sun eaters at least 10 %, lowest day | 37 % | 44 % | 51 % | 49 % | PASS |
| R5 | LOW family gap at least 0.20 and 1.5 x SHAM, day 16 | 0.29 vs 0.09 | 0.26 vs 0.09 | 0.30 vs 0.13 | 0.30 vs 0.12 | PASS |

EARLY die-off (waste eaters under 0.5 % before day 4 in a specialist start): never.

## Who is alive on day 16 (share of all creatures)

| Run | Waste eaters | One-food sun eaters | Own-waste and sun | Broad eaters |
|---|---|---|---|---|
| SHAM, four runs | 1 to 6 % | 0 % | 0 % | 94 to 98 % |
| LOW, four runs | 8 to 12 % | 0 to 1 % | 0 to 1 % | 88 to 92 % |
| LOW+FOOD, four runs | 8 to 12 % | 40 to 52 % | 10 to 26 % | 20 to 29 % |

"Own-waste and sun" is the spec's "sun food plus own waste": its two top foods are one sun food and the waste that food makes.

## Read with care

- **R2 in mixed s1 is close.** The bar is 5.8 % and SHAM reached 5.5 %. That world grows some waste eaters without lowlands.
- **Two SHAM runs were not settled.** Mixed s7 was still rising (1.3 % on day 12, 2.0 % on day 16). Specialist s7 was still falling (2.0 % on day 13, 1.3 % on day 16).
- **Lowlands alone do not stop the generalist takeover.** Broad eaters are still about 90 % in LOW. The food regions bring them down to 20 to 29 %.
- **Two seeds only (1 and 7).** The spec asks for seeds 8 and 9 and a run with 25 % carried before anyone says ROBUST.
- **The family gap** shows regions with different families, not that terrain alone caused it.

## Build notes

- Qwen4 wrote the map, field and carrying code; Muse wrote the tests, runner and report. Planted bugs: 14 of 14 caught.
- One bug got past the team and was fixed on reading: the report paired a SHAM run with the wrong days when only its FOOD twin went on. The job text was partly at fault.
- skills/kinmere-code-rules/SKILL.md was opened in all seven coding jobs. The finished code keeps what it asks for (energy error 0, no overflow). Nothing here shows whether it would have done so without the skill, because no job ran without it.
- Older failing checks, the same before this change: test_bp, test_cross_globe, test_fp1s.
- Known gap, viewer only: rewind empties the waste pools, so a rewound terrain world loses that waste without a message.
