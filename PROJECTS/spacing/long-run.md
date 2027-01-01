# Sixteen days with bodies: do ties come back, and does feeling touch matter?

Written 1/1/2027, before any run. Part E2 of `spec-SPACING.md`, rules unchanged. Jay's yes, 1/1/2027, 2:26 AM ET: "I think we should do a mix of both, finding the rest of the cause AND if time shows us something different both matter no?" What is known already: `day-check.md` and `ties-why.md` (two days: ties fall by a third, and a tied newborn has 11 to 13 % fewer children).

**The runs.** Four, one after another, 16 more days each (day 17 to 32), from the ends of the bonding study's stage 1. Bodies grow on the first day, which never counts.

| Run | Start | Touch |
|---|---|---|
| room-mixed-real | `s1-mixed-free` | its own |
| room-mixed-borrowed | `s1-mixed-free` | that of a random other creature |
| room-spec-real | `s1-spec-free` | its own |
| room-spec-borrowed | `s1-spec-free` | that of a random other creature |

Each: `python -B PROJECTS/spacing/long_run.py <real|borrowed> --from <stage 1 folder>/<start> --days 16 --out <folder> --name <run> --compass --closeups 17,24,32 --study PROJECTS/spacing/long-run.md`
Afterwards two more days from the end of each, counted by the coin toss: `tie_count.py gpu <end world> <folder> saved`, read with `tie_checks.py`.

**First, a test:** one day of mixed-real must end with 457,494 creatures, the number `tie_count.py` found for the same day.

**Same directions everywhere (added 1/1/2027, 5:55 AM ET, before any run).** Until now brains steered by each cube face's own directions, so creatures piled up at some edges (`PROJECTS/lines/lines.md`). Jay agreed to run the 16 days after the fix. All four runs have the switch `compass` on from their first step (`long_run.py ... --compass`), and their saves keep it. The one-day test runs with it off, because its number comes from the old rule. What this means for the reading:
- **Early against late, and real against borrowed, stay fair:** all four runs have the same rule from step one.
- **The start worlds evolved without the switch.** On some faces their old steering habits now point elsewhere, so the first days hold two shocks, bodies and directions, and a slow recovery from either could look like "time helps". A rise counts as ties coming back, not as proof that bodies alone were behind the fall.
- **The -11.0 and -12.7 % and all two-day numbers come from worlds without the switch.** So the same two-day count is made once more with it, from both starts (`tie_count.py ... real --compass`, 15 more minutes). That is the "now" of rule 2 and of Claude's second bet.
- Jay's bets stay as they are.
- **Known leftover:** a small knot of creatures at the north pole. It stays in, and is looked at beside the results.

**Reading, fixed now.** "End" = the mean of days 29 to 32, "early" = days 19 to 22.

1. **Time and ties** (the two *real* worlds):

| Share tied, end against early | Meaning |
|---|---|
| at least 5 points higher in both | Ties come back with time |
| at least 5 points lower in both | They keep losing |
| anything else | Settled, or different from world to world |

   **In certain areas** (added for Jay's bet, before any run): the same, for lowlands and land apart and within each of the five ways of life, from `-bodies.csv`. Ties come back in an area when the same one of these ten groups gains at least 5 points in both worlds, with at least 4,000 creatures in it each time. Ten groups give ten chances, so one alone is a hint.
2. **Does a tie still cost?** The child's own children after half a day, tied against single, same *stay* gene, births of the second day after the end (the one `tie_checks.py` reads). Now -11.0 and -12.7 %. In both *real* worlds: above +2 % = it pays now; within 2 points of zero = no cost left; below -2 % = it still costs. The worlds disagree = not settled.
3. **Is *stay* chosen against?** `gene_report.py`, *stay* against the idle genes, days 18 to 32, over the two *real* worlds: 3.5 standard errors and the plain gap on the last day pointing the same way, as in stage 1; anything less = no sign. *Valve* the same way: a falling valve would be evolution switching sharing off by itself.
4. **Does feeling matter?** Real against borrowed at the end. A sign only when both worlds differ the same way in the same number, each by at least 3 % in number alive, or 3 points in the share tied or in the share of waste eaters. There is no second set of dice, so this stays a sign.

**Broken, stop:** a book is off, a run is invalid, fewer than 100,000 creatures, or one body with more than a tenth of them. Checked after every run, before the next one starts.

Two worlds give signs, not a claim. The stage 1 runs without bodies are background only.

**Order:** Jay watches the films and says what stands out, then the numbers are opened.

## Bets, before the run

| Who | Bet | Note |
|---|---|---|
| Jay | "I think ties may come back in certain areas (50%), I think a tie will cost more for children than it did before the changes (65%). And real touch makes some clear difference on how many stayed tied (70%)." | 1/1/2027, 2:39 AM ET, before any run, after reading Claude's. Earlier, 12:51 AM, about the two days: "maybe bonding is successful just needs more time now to show it" |
| Claude | Ties settle lower and do not come back (65 %). A tie still costs children in both worlds, but less than now (70 %). Real against borrowed touch: no sign in the share tied (70 %). | 1/1/2027, before any run |

The second bets compare with different things, so both can come true. Jay: with the world before bodies, where a tied newborn had 12 to 16 % *more* children (`ties-why.md`). Claude: with the first two days with bodies, -11 and -13 %. The third bets are opposites.

## What Jay saw, before any measurement was opened

1/1/2027, 3:47 PM ET, after watching the films: "From what I can tell, bonding falls, and the percentage of alone creatures hovers around 58-75%, can also more easily tell when the sun crowd is changing colours, thats fascinating."

Jay did not say which films each part is about.

3:51 PM ET: "For some reason, self waste eaters seem to thrive even more than before, and I dont know why." Jay had seen no numbers then, but Claude had already opened them when this arrived.

## Result

Opened 1/1/2027, after Jay's words above. All four runs are whole: every look written, no draw and no move bill that doesn't fit, no problem in the after-run checks except that the results lie outside `runs/`, which was intended. The one-day test before them ended with exactly 457,494 creatures. Numbers from `long_read.py`, `tie_checks.py` and `gene_report.py`.

**In short: ties drop by about half within four days and then stay there. Time does not bring them back, and a tie still costs children.**

**1. Time and ties: settled.**

| % tied | start | day 17 | day 18 | early (19 to 22) | end (29 to 32) | end against early |
|---|---|---|---|---|---|---|
| mixed, real | 60.6 | 56.8 | 42.7 | 33.2 | 31.1 | -2.1 |
| specialists, real | 56.1 | 52.1 | 38.9 | 30.7 | 31.2 | +0.4 |
| mixed, borrowed | 60.6 | 56.8 | 41.7 | 33.5 | 34.8 | +1.3 |
| specialists, borrowed | 56.1 | 51.7 | 37.1 | 30.2 | 31.1 | +0.9 |

Neither *real* world moves by 5 points. **In certain areas:** none of the ten groups gains 5 points in even one *real* world; the largest gains are own-waste eaters in the lowlands (+3.1, specialists) and plains eaters in the lowlands (+2.2, mixed). The groups still differ: in the lowlands those who eat everything are tied 45 to 48 %, grass eaters 23 to 25 %. Waste eaters in the lowlands of the mixed world lost 11.9 points, but only 1.7 among the specialists.

**2. A tie still costs.** A tied newborn's own children against a single one with the same *stay* gene (error 0.3 each):

| | first two days, same directions everywhere | after the 16 days |
|---|---|---|
| mixed, real | -11.2 % | -10.4 % |
| specialists, real | -13.7 % | -12.9 % |
| mixed, borrowed | not counted | -10.1 % |
| specialists, borrowed | not counted | -12.0 % |

Both are far below -2 %. The new directions changed nothing here (-11.0 and -12.7 % without them). The cost is 0.8 points smaller after 16 days in both worlds, which is about two errors each: hardly a change.

**3. *Stay* is chosen against, *valve* is not shown.** *Stay* is a "sign against" in all five ways of life and in both worlds (3.9 to 8.7 standard errors, the plain gap the same way). *Valve* stays below the bar in all five, so there is no sign that evolution switches sharing off. Yet the mean of *stay* stops falling: .342 to .199 by day 23, .206 on day 32 (mixed), .313 to .172 to .199 (specialists). On days 25 to 32 alone it is still against in four of five ways. A likely reason, not tested: new mutations push such a low mean up about as fast as selection pulls it down.

**4. Feeling touch: no sign.** Real against borrowed at the end: tied -3.7 points (mixed) and +0.1 (specialists); number alive -0.6 and +1.3 %; share of waste eaters -0.2 and +1.7 points. No number differs the same way by enough in both.

**The knot at the north pole** is small: 223 to 328 creatures within 4 squares, 1.0 to 1.4 times the world's mean. The south pole is thin, at .1 to .2.

### Jay's observations beside the numbers

**"Bonding falls, and the percentage of alone creatures hovers around 58-75%."** Yes. Alone goes from 39 and 44 % at the start to 57 to 63 % on day 18, and from day 19 single looks lie between 61.7 and 72.5 % over all four runs.

**"The sun crowd is changing colours."** Yes, in all four. Jay did not say which colours or film; this is the largest change.
- **Who and when.** Yellow and green (plains and grass eaters) give way to magenta (those who eat a food and the waste it leaves). Together plains and grass eaters are 45 to 49 % on day 17 and 19 to 27 % on day 32; own-waste eaters go from 17 to 24 % up to 29 to 45 %. Most of it happens on days 18 to 21. After that the colours keep swinging: grass eaters in the mixed real world went from 5 to 10 % in one day, day 30 to 31.
- **How.** Diet is inherited, so colours change in two ways: one kind leaves more descendants, or a line changes its diet. Day by day 70 to 93 % of own-waste eaters in the real worlds come from own-waste eaters. Over the whole run it differs: in the mixed real world 89 % of them descend from day-17 creatures that ate grass or plains food, among the specialists 53 % from ones that were already own-waste eaters.
- **Few lines carry it all.** Of about 450,000 creatures on day 17, 465 (mixed) and 176 (specialists) have any descendants on day 32, and the largest line is 18 and 23 % of everyone.

**Read this first (added 1/1/2027, later the same day): `own-waste-diets.md`.** The label "own-waste eater" starts below 75 % fresh food, and that line runs through the middle of a crowd. So the counts below make the change look bigger than it is: in the mixed world the whole net rise is lines that changed label, mostly by 5 to 15 points of diet; among the specialists two thirds is families that already were own-waste eaters and grew. Over all creatures the share of waste in the diets did not change (32.8 and 32.8 %, 31.6 and 31.9 %), and own-waste eaters take up about a quarter of their diet as waste, not most of it. The counts below stand; "gain" means the label.

**"Self waste eaters seem to thrive even more than before."** By the label, yes. They are those who eat a food and the waste it leaves. Their share, from `own_waste.py` (existing files only; the first five rows have no bodies and no new directions):

| % own-waste eaters, mean of the last four days | mixed | specialists |
|---|---|---|
| day 1 to 16, no bodies | 14.2 | 18.6 |
| day 17 to 32, no bodies, no clouds | 18.9 | 25.9 |
| the same, drifting clouds | 25.6 | 30.4 |
| the same, frozen clouds | 29.6 | 36.7 |
| the same, no clouds, other dice | 23.7 | 19.1 |
| **day 17 to 32, bodies, real touch** | **43.5** | **38.6** |
| **day 17 to 32, bodies, borrowed touch** | **29.0** | **34.4** |

The Owner's own world, with bodies, clouds and the new directions, had 39.6 % on day 11.5 and 44.0 % on day 15.6.

*What the data can tell.* The first two days are the cleanest comparison, with the same start and bodies on or off:

| % own-waste eaters, start to end of two days | mixed | specialists |
|---|---|---|
| no bodies | 12 to 14 | 21 to 17 |
| bodies | 12 to 27 | 21 to 31 |
| bodies, sharing through ties shut | 12 to 25 | 21 to 30 |
| bodies and the new directions | 12 to 29 | 21 to 33 |

- **Bodies give the push, at least at the start.** The new directions and the sharing through ties add little or nothing in those two days.
- **The others lose children, they don't.** With bodies, grass and plains eaters have 7 to 17 % fewer children per creature and step, and own-waste eaters 4 to 8 % more. All three die faster, by 4 to 13 %. So the gain comes from births, not from longer lives.
- **But the share also climbs without bodies**, up to 37 % under frozen clouds, and worlds with the same rules but other dice differ by 5 to 7 points. Both *real* runs end above every world without bodies from the same start; both *borrowed* runs end a little below frozen clouds and above the rest.

*What it can't tell.* Why bodies favour them. A guess: when crowding keeps a creature from fresh food, one that can also eat the waste where it stands still gets a meal. To test it, one would count what each way of life eats per step, with and without bodies; no saved file has that.

### The bets

| Who | Bet | Came out |
|---|---|---|
| Jay | Ties come back in certain areas (50 %) | No |
| Jay | A tie costs more children than before the changes (65 %) | Yes: from 12 to 16 % more children without bodies to 10 to 13 % fewer |
| Jay | Real touch makes a clear difference in how many stay tied (70 %) | No: one world -3.7 points, the other +0.1 |
| Claude | Ties settle lower and do not come back (65 %) | Yes |
| Claude | A tie still costs in both, but less than now (70 %) | Yes, but "less" only just: 0.8 points, about two errors |
| Claude | No sign from real against borrowed touch in the share tied (70 %) | Yes |

Two worlds with one set of dice each: signs, not a claim. Next is the rest of the cause, `ties-leash.md`.
