# BP-RUN-D detect-first results (12/17, seed 1, HARMLESS hz 0, mutation off, energy_cap 4, Python 3.15)

All 16 runs valid (ledger error 0, no overflow). Runner: gpu/bp_detect.py; CSVs + detect.json in runs/bp-detect/.

## Raw counts of the added guild (start -> day 1 -> day 2), invasion vs starved control
| version | guild | INV start | INV day 1 | INV day 2 | share day 4 | STARVED day 1 | STARVED day 2 |
|---|---|---|---|---|---|---|---|
| A | g1 | 4,367 | 110,628 | 112,774 | 34% | 12,020 | 11,204 |
| A | g2 | 6,588 | 36,365 | 36,640 | 9.9% | 0 | 0 |
| A | g3 | 7,273 | 14,708 | 14,753 | 3.7% | 0 | 0 |
| B | g1 | 4,408 | 61,960 | 64,428 | 21% | 9,730 | 9,077 |
| B | g3 | 6,050 | 53,032 | 52,835 | 13.6% | 0 | 0 |
B sun guilds: g0/g2 = 50.0%/50.0% at day 4 of B02; mutual invasion: each grows from 2,205 to ~110,000 in a day.
D2 (births per capita, rare days 1-2 vs common days 3-4): rare > common for EVERY added guild (A g1 9.4 vs 7.7,
A g2 6.9 vs 5.0, A g3 6.6 vs 4.6, B g1 13.9 vs 11.8, B g3 4.7 vs 3.5).

## Why the coded D1 verdict is not trustworthy
Invasion finishes inside day 1 (10-25x growth), then counts overshoot and settle. Day-2 growth is ~0: with the
endpoint reading it passes/fails on row noise (counts swing +-20% between 179-step rows); with day means it is
NEGATIVE for every guild (-6% to -10%), mutual-invasion runs too. "growth > 0 on day 2" was written for slow invasions.
Coded verdict (endpoint reading): A g1 FAIL, g2 PASS, g3 PASS; B g0/g2 PASS, g1 PASS, g3 FAIL -> D3 "B-shallow".

## Decision for Jay
1. (Claude's pick) Judge D1 on the invasion phase: PASS = day-1 growth > 0 AND day-2 mean count above the starved
   control's. Then every guild passes D1; D2 passes for A g1, B g1, B g3 (A g2 9.9% and A g3 3.7% = "no test", share
   < 10%). D3 = B (full two webs).
2. Keep the coded verdict: D3 = B-shallow (web B's consumer g3 counted as failing on a -0.3% wobble).
3. Ask Claude Science to reword D1 first.
Either way version B is picked; the choice changes only whether web B counts as full (affects how web shares are read).
