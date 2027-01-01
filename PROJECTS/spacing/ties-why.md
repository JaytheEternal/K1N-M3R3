# Why fewer creatures stay tied once bodies take room

**Question (Jay, 1/1/2027, 12:51 AM ET):** "Lets figure out whats happening with bonding, this is fascinating. If its our design decision, definitely wanna look into it. If its the natural course...maybe we look deeper. I think theres more to it than we currently understand, maybe bonding is successful just needs more time now to show it."

Written before the count ran. What was known: the one-day check (`day-check.md`).

## How
The same four runs again (two starts, today's rules and bodies, two days each), with every birth and death written down (`tie_count.py`). Nothing in the worlds changes.

**The coin toss.** A newborn is tied when a random draw falls below its own *stay* gene. So among newborns with the same gene, who is tied is pure chance, and the two sides can be compared like two arms of an experiment. Left out: newborns whose parent had six ties already. What a creature was at birth counts for good, whatever happens later, and everyone is counted, the dead too. That avoids the fault of `bonding/night.md`.

Measured for the child and for its parent, half a day after the birth: living descendants, still alive or not, own children. Births of day 2, in both kinds of world. Also, at looks, by the same toss: energy eaten, energy shared, energy paid for moving.

**What the pull costs.** A tie pulls toward a distance of one square, so it pushes when a crowd squeezes the two closer. Every look works out each creature's bill for moving three times: as it was, without any pull, and without the push inside one square (Claude-Null's warning). That is the bill of one step; what a pull does to later steps is not in it.

## How it will be read
| What comes out | Reading |
|---|---|
| The toss costs about the same descendants with and without bodies | Ties themselves are no worse than before; *stay* falls for another reason |
| It costs clearly more with bodies, and the push inside one square makes up half or more of the energy lost | Our spring rule is the likely cause |
| It costs clearly more with bodies, and the push is a small part | Being tied in a crowd costs by itself: less food, or energy given away |
| It costs nothing or pays with bodies | The fall comes from elsewhere; look again |

"Clearly" = outside two standard errors in both starts. Two starts and two days: this shows how ties lose now, not whether they come back later.

## Bets
- **Jay, 12:51 AM:** bonding may be successful and only need more time to show it. This count can't settle that.
- **Claude, 12:55 AM, before any run:** (1) the toss costs more descendants with bodies than today, 75 %. (2) The loss is in fewer children more than in more deaths, 65 %. (3) The push inside one square is less than a tenth of a tied creature's bill for moving, 70 %.

**Where the extra creatures come from (about 20 % more with bodies):**
- **Jay, 12:54 AM:** "i think its longer lives, they already had an insane birth rate before any changes"
- **Heron (the coordinator):** the same, and fewer births per creature with bodies.
- Both had the small copies without brains in mind (slower, cheaper lives). Those copies also showed more births, 9.8 against 6.6 per creature a day (note 42), which points the other way. The one-day check's table (10:45 PM) already held deaths per creature a day, 7.7 and 8.3 in the mixed world, which points the other way; Claude in this thread had read it, so makes no bet.

## Results (1/1/2027, 1:25 AM ET)
Four runs, 21 minutes on the card. They repeat the one-day check exactly (births, deaths and ties number for number). All 24.7 million draws and all 276 million bills for moving fit the worlds' own. Tables: `tie_table.py`.

**The toss.** Tied against single newborns with the same *stay* gene, births of day 2, half a day later. Errors are about 0.3 points (children) and 0.2 (life).

| | mixed, today | mixed, room | specialists, today | specialists, room |
|---|---|---|---|---|
| the child's own children | +16.4 % | **-11.0 %** | +12.5 % | **-12.7 %** |
| the parent's later children | -0.9 % | **-16.6 %** | -1.2 % | **-17.3 %** |
| how long the child lives | +22.9 % | +4.2 % | +18.6 % | +3.3 % |
| how long the parent lives on | +8.0 % | +2.0 % | +7.8 % | +1.5 % |

Living descendants of child and parent together (error in points):

| after | mixed, today | mixed, room | specialists, today | specialists, room |
|---|---|---|---|---|
| 1/10 day | +6.4 (0.7) | -10.2 (0.9) | +4.9 (0.7) | -11.7 (0.9) |
| 1/5 day | +3.3 (1.1) | -9.8 (1.6) | +2.2 (1.1) | -11.7 (1.5) |
| 3/10 day | +4.2 (1.7) | -8.5 (2.4) | +0.6 (1.6) | -11.9 (2.1) |
| 1/2 day (planned) | +5.8 (3.3) | +0.3 (5.0) | +1.1 (2.8) | -12.2 (3.8) |

**By the rule set before the run** (half a day, both starts) the loss of descendants is shown in one start only: in the mixed one half a day is too noisy to tell. The three shorter times were added after seeing that. They and the children agree in both starts. The errors are somewhat too small where births of one family fall in the same window.

**The bills,** energy per step on day 2:

| | mixed, today | mixed, room | specialists, today | specialists, room |
|---|---|---|---|---|
| moving, by the toss (50 to 150 steps old): tied / single | 0.0058 / 0.0068 | 0.0032 / 0.0033 | 0.0058 / 0.0068 | 0.0034 / 0.0035 |
| food less waste given off, the same | 0.0144 / 0.0145 | 0.0115 / 0.0121 | 0.0147 / 0.0148 | 0.0116 / 0.0122 |
| the push inside one square, share of a tied one's bill for moving | 0.4 % | 1.0 % | 0.6 % | 1.2 % |

**What it says**
- **A tie is a trade: longer life, slower breeding.** With today's rules a tied newborn moves about 15 % cheaper, lives a fifth longer and ends up with more children. With bodies everybody moves slowly and cheaply already, so nearly all of that gain is gone, and the slower breeding stays. (Corrected after Null's answer: the food row below is what is left after the 1 % of its energy each creature gives off as waste. Tied ones hold more, so they only look as if they eat less; really taken in, the gap with bodies is under 1 %.)
- **The spring is not the reason.** Its push in a crowd is about 1 % of the bill for moving (one step at a time).
- **So: our design, not bad luck, but not a broken rule either.** The same tie, chosen by chance, helps in one set of rules and hurts in the other. Evolution then does what it should.
- **Not shown: why tied ones breed slower.** They hold slightly *more* energy. Sharing may keep both below the two units needed to split; that fits, and is not tested.
- **More time:** every tie still costs at the end of day 2, so nothing here turns *stay* around. These brains grew up without bodies; whether they learn to use ties later can't be seen in two days.

**By way of life.** Share tied / *stay*, start and 0.9 of day 2:

| | start, mixed | today | room | start, specialists | today | room |
|---|---|---|---|---|---|---|
| waste | 91 % / .68 | 92 / .69 | 68 / .49 | 90 / .65 | 91 / .70 | 54 / .36 |
| grass | 57 / .41 | 51 / .35 | 33 / .22 | 47 / .31 | 51 / .35 | 26 / .16 |
| plains | 43 / .29 | 51 / .36 | 23 / .14 | 39 / .25 | 46 / .32 | 28 / .18 |
| own waste | 63 / .48 | 71 / .55 | 36 / .24 | 54 / .39 | 55 / .40 | 30 / .20 |
| everything | 71 / .51 | 72 / .52 | 52 / .37 | 78 / .56 | 74 / .54 | 49 / .35 |

Children of a tied newborn against a single one, mixed / specialists: waste +6 / +8 % today, -10 / -17 % with room. Grass +18 / +19, -12 / -14. Plains +20 / +13, -14 / -15. Own waste +19 / +12, -13 / -14. Everything +6 / +5, -3 / -8. Waste eaters stay the most tied or close to it, but lose ties too.

**The extra creatures.**

| day 2 | mixed, today | mixed, room | specialists, today | specialists, room |
|---|---|---|---|---|
| alive, mean (limit 1,000,000) | 378,066 | 452,525 | 369,791 | 437,939 |
| births = deaths per creature a day | 7.8 | 8.4 | 7.5 | 8.5 |
| mean life, steps (a day is 4,300) | 555 | 514 | 576 | 508 |
| middle life of a newborn, steps | 328 | 347 | 342 | 338 |
| reach 1,000 steps | 12.9 % | 9.5 % | 12.7 % | 9.0 % |
| food less waste given off, per creature per step | 0.0150 | 0.0125 | 0.0152 | 0.0129 |
| paid for moving per step | 0.0058 | 0.0032 | 0.0059 | 0.0035 |

No limit was near. Lives are shorter on average, not longer. Each creature uses about 16 % less energy, because moving costs about 43 % less, and the same energy then feeds about 19 % more of them: the number that is there.

**Bets.** Jay and Heron, longer lives: no. Heron, fewer births per creature: no. Heron's "slower, cheaper" part: yes. Jay, bonding needs more time: open. Claude: (1) right in direction, but by the planned count shown in one start only; (2) right; (3) right.

**Smallest next test, not started:** the same toss with bodies on and energy sharing shut, an existing switch, in the same two starts. If tied ones then breed as fast as single ones, sharing is what makes ties lose.

## The Owner's sighting in the viewer, 1/1/2027, 1:37 AM ET
"The creatures flow past each other like water now. The lowlands in the daylight arent occupied by waste eaters, its like a waterfall of every type with waste eaters at the bottom"

Read from two saves without running them (`lowlands_look.py`): the world the Owner watched (N 124, seed 2, day 5.43, clouds, bodies for about two days) and an older one of the same size and seed (day 5.72, no clouds, no bodies). One moment each, and clouds differ too, so a difference is not proof that bodies cause it.

| Lowlands in daylight | older world | with bodies |
|---|---|---|
| creatures per square | 4.5 | 7.3 |
| waste / grass / plains / own waste / everything, % | 31 / 34 / 28 / 4 / 3 | 29 / 22 / 32 / 13 / 4 |
| waste eaters, number | 17,300 | 26,700 |
| waste eaters at the edge / six or more squares in, % | 23 / 37 | 21 / 32 |
| grass eaters, the same | 37 / 30 | 30 / 17 |

At night waste eaters are 72 % there (older world 74 %). Tied, older world / with bodies: waste 42 / 23 %, grass 35 / 24, plains 30 / 22, own waste 33 / 28, everything 41 / 23.

The sighting holds: in daylight seven of ten creatures down there are not waste eaters, and waste eaters get more common toward the middle. The older world had that mix as well; new is that it is much fuller. Waste eaters are outnumbered, not squeezed out.

## Claude-Null's answer (note 43, blind to bets and readings) and its free checks
`reviews/43-ties-with-bodies_answer_claude_science.md`. In short: the draw is a fair test of one tie between a child and its parent. Best fit: **sharing always costs births, because it evens out the luck a birth needs; without bodies cheaper moving and saved lives pay for that, with bodies both are gone.** The push is too small to matter. Don't change the tie now. Next: bodies on, sharing shut.

Checked on the saved counts, no card (`tie_checks.py`; errors now keep whole families together):

| Null's check | Result |
|---|---|
| Things fixed before the birth must not differ | They don't: at most 0.4 % in 16 comparisons (errors 0.1 to 0.4) |
| Are the errors for children too small? | No: 0.3 to 0.4 points by family. -11.0, -12.7, -16.6 and -17.3 % stand |
| If sharing slows births, tied ones have their first child later, with and without bodies | **Only with bodies:** 8 to 10 % fewer have one by 200, 300 or 500 steps. Without bodies 7 to 10 % *more* have. So either the gains hide the cost there, or sharing costs less than Null thinks |
| The share tied falls too fast for this; something else may break or stop ties | No: at equal *stay* the share tied stays within 5 points of the start, and ties still end almost only by death. The gene falls, and lines with more *stay* leaving fewer descendants accounts for it (half days of the mixed world with bodies: seen +.003, -.109, -.030, -.034; from the lines -.008, -.116, -.032, -.048) |
| By number of ties the parent had | With bodies the cost is there for 0, 1 and 2 ties. Without bodies the parent gains 10 to 12 % from a first tie and loses about as much from a second or third |

Not settled: whether sharing is the cause. That takes the run with sharing shut. Numbers are also still growing with bodies, and these brains grew up without them, so what ties are worth there in the long run is open.

## For the next thread (1/1/2027, 1:50 AM ET)
Waiting for Jay's yes: bodies on, **energy sharing shut**, both starts, the same two days, the same draw (about 15 minutes, viewer closed). Nothing has been started and no rule changed.
- `tie_count.py` refuses shut valves in its first assert (`not w.bond_shut`). Needed: an option that calls `w.set_bonds(shut=True)` after loading (check that the ties stay as they are) and an own name for the files. The start stays `s1-*-free`, so only the sharing differs.
- Write the bar down first. Null's: the child's own children after half a day, both worlds, errors by family (`tie_checks.py`). Near zero = sharing was the cost; clearly below zero = the pull, or staying close to family.
- Run through `proofwork/touch1/ties.sh` and `q.sh` (they book the card). Compare with `F:/Kinmere-data/spacing/ties`.
- This branch is not on main yet: one review (Gemini), then merge.

## Sharing shut: how it will be read, and the bets (1/1/2027, before any run)
Jay's yes, 1:59 AM ET: bodies on, energy sharing shut, both starts, the same two days, the same draw (`tie_count.py ... shut`). Everything else is as in the runs "room" above.

**The bar:** the child's own children half a day after its birth, tied against single at the same *stay* gene, births of day 2, errors by family (`tie_checks.py`). With sharing it was -11.0 % and -12.7 % (errors 0.3 to 0.4).

| With sharing shut, in both starts | Reading |
|---|---|
| Within 2 points of zero | Sharing was the cost |
| Below -2 %, but less than half of the cost is left | Sharing is most of it; the rest is the pull between them, or staying close to family |
| Half of the cost or more is left | Mostly the pull, or staying close to family |
| Above +2 % | Sharing was more than the whole cost: without it a tie pays |
| The two starts fall in different rows | Not settled; both numbers are given |

Looked at too, but not the bar: the parent's later children (-16.6 and -17.3 %), how long both live, the first child, the fall of *stay*. One thing it can't tell apart: pull and staying close to family.

**Bets**
- **Jay, 1:59 AM:** "I agree sharing explains most of it."
- **Heron, given first:** sharing explains most of it, but not all.

## Sharing shut: results (1/1/2027, 2:20 AM ET)
Two runs, 14 minutes on the card. All draws and all bills for moving fit the worlds' own, no energy went through a tie at any look, and the ties at the start were the same. Tables: `tie_checks.py` and `tie_table.py` on `F:/Kinmere-data/spacing/ties` (printed tables in `ties-shut`).

Tied against single newborns with the same *stay* gene, births of day 2, half a day later (children: error by family 0.3):

| | mixed, sharing | mixed, shut | specialists, sharing | specialists, shut |
|---|---|---|---|---|
| **the child's own children (the bar)** | -11.0 % | **-3.9 %** | -12.7 % | **-5.1 %** |
| the parent's later children | -16.6 % | -1.1 % | -17.3 % | -1.8 % |
| how long the child lives | +4.2 % | +1.8 % | +3.3 % | +1.0 % |
| living descendants of both after 1/5 day (error about 1.5) | -9.8 % | -7.7 % | -11.7 % | -9.1 % |
| *stay*, from the start to 0.9 of day 2 | .433 to .263 | .433 to .346 | .389 to .241 | .389 to .286 |
| creatures tied then (start 61 and 56 %) | 39 % | 45 % | 36 % | 39 % |

**By the bar: second row, in both starts.** Sharing is most of what a tie costs in children: about 65 and 60 % of the child's loss goes away, and nine tenths of the parent's. What is left is small but clearly there.

**But the line as a whole gets back much less.** Living descendants were not the bar, and they hardly recover (-7.7 and -9.1 %). *Stay* also still falls, by about half as much (mixed) and 70 % as much (specialists) as with sharing. So shutting the valves does not make ties pay.

**A hint about the rest.** With sharing shut the child's loss grows with the number of ties its parent already had:

| ties the parent had | 0 | 1 | 2 | 3 to 5 |
|---|---|---|---|---|
| mixed | -2.4 % | -5.9 % | -11.1 % | -14.0 % |
| specialists | -4.4 % | -8.3 % | -12.0 % | -13.8 % |

That fits a family held together in one place, each new member making it worse, which would also explain why the loss adds up over generations. It was looked at after the result and does not show the cause: the pull and staying close to family are not told apart, and creatures with more ties differ in other ways too.

**Limits.** One run per start, two days, brains that grew up without bodies. *Stay* and the share tied drift by chance as well, so those two rows are weaker than the toss.

**Bets.** Jay, sharing explains most of it: right by the bar (children). Heron, most but not all: right. For living descendants neither holds: there most of the loss stays.

**Review (Gemini, before the results):** the comparison is sound and the shut runs differ only in the sharing. Small points, none touches a number here: the shorter times had no script (now the third option of `tie_table.py`); the per-step rows for *the parent* in that table are not a fair toss, because a new child replaces the old one (never quoted); `tie_count.py` must not be used for days of 15,000 steps or more.
