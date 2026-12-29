# Do late brains live longer than early ones?

Written 12/28/2026, before any run. Design: Claude-Null, `reviews/39-sun-time-and-lifespan_answer_claude_science.md`, part C. Jay's go: 12/28. No rule of the world changes.

**The question.** Has the evolution of brains over stage 1's 16 days changed how long creatures live, and does it pay in descendants?

**The four runs**, two days each (a day is 4,300 steps), sharing on:

| Run | World the creatures live in | Early brains from | Late brains from |
|---|---|---|---|
| mixed-early | start of stage 1, mixed (`nat-mixed-s1`) | the same world, shuffled | `s1-mixed-free`, day 16 |
| mixed-late | `s1-mixed-free`, day 16 | `nat-mixed-s1` | the same world, shuffled |
| spec-early | start of stage 1, spec (`nat-spec-s7`) | the same world, shuffled | `s1-spec-free`, day 16 |
| spec-late | `s1-spec-free`, day 16 | `nat-spec-s7` | the same world, shuffled |

- Every creature gets another creature's brain, so both halves had a swap. The halves are drawn at random within each diet and place (lowland or land). A donor always has the same diet. Bodies, energy, places, diets, body genes and bonds stay as they were. All memories start empty, as in a newborn.
- The start worlds get body genes and bonds just as stage 1 gave them (gene seeds 21 and 27, everybody single).
- **Check run first:** mixed-early once more with *both* halves from the same world. It must show no difference.

**What is counted.** Each founder (creature there at the swap) and its whole family line, by the diet and the place the founder had at the swap.
1. **Length of life** = time lived / deaths, over the family line. Nobody is left out, also not those still alive at the end.
2. **Descendants** = living members of the line after two days.
3. Beside it: the same by the place where they live, day 1 and day 2 apart, the survival curve of those born in the run, and whether the two halves of a split run the same risk.

4. For Jay's bet (added 10:30 PM ET, before any run): founders that stood on land in the dark at the swap, their life and the share of their line's time spent in the lowlands; and the longest lives of day creatures (where the longest tenth and hundredth begin). These two are a first look, outside the reading below.

**Reading, fixed now.** Late against early, in %, with a standard error over founders. "Evolved" for a diet = longer (or shorter) life in the same direction in all four runs, each at least 3 standard errors from zero. More descendants in all four by the same bar = it pays. Longer life without more descendants is a side effect, not a success. Anything else is "not shown".

**Limits, known before.** Two histories, not four: the early and the late run of one start share their brains. Late brains grew up with late bodies and bonds, early ones without bonds, so a brain can do worse just for being away from home; that is why both worlds are run. Late waste eaters' donors live more often in the lowlands than early ones.

## The check run, and one change it forced (12/28, before any of the four runs)

Both halves got brains from the same world. The counting repeats exactly, and births, deaths and family lines agree with the world's own books.

- **Length of life:** no diet differs (largest z 1.5). One run can show a difference of about 8 % for grass and plains eaters and 15 % for waste eaters (3 standard errors). Smaller ones stay unseen.
- **Descendants after two days are nearly useless here.** A few lucky families own most of the world by then: two halves with the *same* brains differed by 35 % (plains) and 93 % (grass) by chance, z under 1. Standard error after 0.1 day about 2 %, after 0.25 day 5 to 7 %, after two days 50 to 100 %.
- **So, fixed now:** descendants are read at **0.25 day** (about three and a half typical lives), with 0.1 day beside it. The two-day count is still shown, but cannot decide anything. Everything else in the reading stays.
- The row with all diets together mixes very different lives and is noisier than its standard error says (z up to 3.1 with the same brains). It is not read.
- "Eat own waste" in mixed-late reuses some donors up to 8 times, because the start world has few of them.
- Found and fixed: the first try counted all land founders as standing in the dark.

Review: Gemini, on the code before the runs. The counting and the standard error were found sound; guards for diets without donors were added.

## Bets, before the run

| Who | Bet |
|---|---|
| Jay | Agrees with the coordinator's bet, and goes further: "it certainly benefits our lowlands livers, and potentially the night dwellers that make it to cover (currently thats the lowlands). For day time creatures, potentially it helps the longest lived ones already." (12/28, 10:25 PM ET) |
| Coordinator (Claude) | Waste eaters with late brains live clearly longer than with early ones. For grass and plains eaters the difference is small, under 10 %. Late brains leave more descendants in all of them. |
| Claude (this thread) | Late brains leave more descendants in all three diets, in all four runs, by 10 to 40 %. Life: waste eaters 10 to 30 % longer, by staying in the lowlands; grass and plains eaters within 5 %, and not the same direction in all four. |

## Result (12/28/2026)

All four runs finished, about two and a half minutes each, 5.4 to 6.1 million births apiece. The books agree with the world's own in every run. Numbers are late against early brains; z is the difference in standard errors.

**Length of life**

| Diet | mixed-early | mixed-late | spec-early | spec-late | By the rule |
|---|---|---|---|---|---|
| Waste | +4 % (z 0.7) | +4 % (0.4) | +13 % (2.8) | -11 % (-0.9) | not shown |
| Grass | +2 % (0.6) | +2 % (0.5) | +5 % (1.7) | +9 % (3.6) | not shown (same direction, too small) |
| Plains | -6 % (-2.3) | -1 % (-0.5) | -3 % (-1.3) | -4 % (-1.8) | not shown (same direction, too small) |
| Own waste | +17 % (1.2) | +19 % (2.7) | +12 % (2.3) | +12 % (2.1) | not shown (same direction, too small) |
| Everything | +13 % (0.9) | +10 % (1.1) | +17 % (2.1) | +21 % (1.4) | not shown (same direction, too small) |

**Descendants after a quarter day** (the count fixed before the runs)

| Diet | mixed-early | mixed-late | spec-early | spec-late | By the rule |
|---|---|---|---|---|---|
| Waste | -1 % (z -0.2) | +3 % (0.4) | +10 % (2.0) | +4 % (1.3) | not shown |
| Grass | +33 % (3.7) | +47 % (3.8) | +41 % (6.3) | +55 % (4.9) | **more** |
| Plains | +30 % (5.5) | +56 % (8.7) | +29 % (4.8) | +35 % (6.8) | **more** |
| Own waste | +112 % (1.2) | +71 % (2.9) | -6 % (-0.4) | +36 % (2.7) | not shown |
| Everything | -8 % (-1.5) | +9 % (1.8) | +5 % (0.6) | -8 % (-1.4) | not shown |

- **Brains did evolve, and it pays.** Late brains win in the late world *and* in the early one, so it is not a home advantage.
- **What they evolved is not a longer life.** The length of life of grass and plains eaters moved by less than 10 % in every run, in opposite directions for the two.
- **Within one place:** on land, no difference reaches 3 standard errors (grass +3 to +7 %, plains -4 to +3 %). In the lowlands, late plains eaters die sooner in all four runs (-11 to -26 %, z -2.1 to -7.5; three of the four pass the bar).

**Seen after the results, not covered by the rule. Leads, not findings**
- *Plains eaters breed faster:* 10 to 18 % more births per creature and day in the first half day, in all four runs (z 3.9 to 9.5). Grass eaters 4 to 15 % (z 1.1 to 4.6).
- *Waste eaters need longer than a quarter day to show anything,* since many outlive it. After two days late brains have +98, +79, +57 and +41 % (z 3.9, 4.7, 1.9, 3.2); identical brains gave -10 % (z -0.8). It is not only that more of their donors came from the lowlands (83 against 62 %): with lowland donors alone it is +74, +67, +79 and +46 % (z 2.8, 4.2, 2.2, 2.9). The quarter day was chosen for the short-lived sun eaters, so for waste eaters it was a poor choice. A test with two days fixed beforehand would settle it.
- *The longest-lived waste eaters:* the age that only a tenth of newborns reach is 16 to 53 % higher with late brains in all four runs (identical brains: -6 %). No standard error for this one.
- *Late plains eaters spend less time in the lowlands* where they came from "spec" (-21 %, z -5.7 and -8.7); barely in "mixed" (-2 and -4 %).

## The bets
- **Coordinator:** small difference for grass and plains eaters: right. More descendants: right for grass and plains, not shown for the others by the rule. Waste eaters clearly longer-lived: not shown.
- **Jay:** the lowland dwellers benefit: not shown for average life, but the two leads above point that way. Creatures caught in the dark reaching the lowlands: no sign, late and early brains get there about equally (waste eaters -3 to +12 %, all z under 1). The longest-lived day creatures: no, the longest hundredth of grass and plains lives begins within 5 % of the same age.
- **Claude (this thread):** more descendants, 10 to 40 %: right for grass and plains, though up to 56 %; not shown for waste eaters. Life within 5 % and not in one direction: roughly right in size (up to 9 %), wrong on direction. Waste eaters 10 to 30 % longer-lived: not shown.

**Limits.** Two histories of evolution, not four. One random draw of the halves per run. A difference in life under about 8 % (sun eaters) or 15 % (waste eaters; more in spec-late) cannot be seen. Evolution is measured here over 16 days, from worlds 28 and 44 days old, not from the beginning.

## Follow-up: the waste eaters, once more (written 12/29/2026, before any of these runs)

Jay's go: 12/29, "one more small test". Four new runs, two per start: the same four worlds as above with a new draw of halves and donors (seeds 106 to 109), two days each. Nothing else changes, and only waste eaters are read. The question ends here whichever way it comes out.

**1. Descendants, the question.** Living members of waste eaters' family lines after **two days**, late against early.
**2. Oldest ages, beside it.** The age that only a tenth of the newborns in those lines reach, late against early.

**Reading, fixed now, the same for both.** The four runs are averaged (mean of the log ratios). The noise comes from shuffling: the labels "late" and "early" are dealt out again at random 20,000 times, for (1) among founders within lowland and land, for (2) among 20 random blocks of founders per half.
- **Yes** = higher with late brains in all four new runs, *and* luck alone does as well as the four-run average in fewer than 1 in 1,000 shuffles.
- **No** = anything else; it is then written down as "not shown" and dropped.
- The two are answered apart: more descendants without higher ages is a yes for (1) only. The first four runs gave the idea, so they do not count towards the answer.

**Can it see the effect?** Shuffling the first four runs, luck moves one run by 10 to 18 % and the average of four by about 7 %. The first runs showed about +67 % on average, so an effect even half that size would be seen.

**Limit, known before.** Still the same two histories of evolution. A yes says that these late brains are better for waste eaters, not that every world would evolve them.

**Bet, Claude (this thread):** yes for descendants, +40 to +90 % on average. Yes for the oldest ages too, +10 to +40 %. Jay and the coordinator made no new bet.

### Result of the follow-up (12/29/2026): yes to both

Late against early brains, waste eaters, the four new runs only. In brackets: one standard deviation of luck alone, from the shuffles.

| | mixed-early-2 | mixed-late-2 | spec-early-2 | spec-late-2 | All four | Luck does as well in | By the rule |
|---|---|---|---|---|---|---|---|
| Descendants after two days | +100 % (14) | +106 % (10) | +128 % (19) | +54 % (11) | **+95 %** | under 1 in 10,000 shuffles | **yes** |
| Age only a tenth of newborns reach | +43 % (9) | +50 % (17) | +22 % (6) | +10 % (12) | **+30 %** | under 1 in 10,000 shuffles | **yes** |

- **Waste eaters with late brains leave about twice as many descendants** after two days, in both the early and the late worlds.
- **Their longest lives got longer:** 0.75 to 1.07 days, 0.98 to 1.47, 0.62 to 0.76 and 1.66 to 1.82. The last one alone is within luck.
- **The average life is still not shown to change** (+22, -2, +12, -8 %): the gain is in the old, not in everybody.
- Late brains come more often from lowland donors (84 against 62 %). With lowland donors alone the descendants still differ by +78, +124, +141 and +60 % (z 2.7 to 5.4; looked at beside the rule).

**A gap found in the scoring, after the runs.** In spec-late-2 waste eaters live so long that in about 9 % of the shuffles more than a tenth of a half was still alive at the end, so the age had no value. The first version of `settle` silently counted those as luck losing, which favours a yes. Now such an age is set to the length of the run, its lowest possible value, and the shuffles are counted out loud. The answer stays yes, and also without that run altogether (+38 %, under 1 in 10,000). Counting every one of those shuffles as luck winning would have made it a no; that is stricter than the numbers call for, but the choice was made after seeing them. The descendants are not touched by this.

**The bet, Claude (this thread):** descendants yes, though the +95 % is just above my range; oldest ages yes, inside it.

Review: Gemini, on both follow-up commits after the runs (it was over its limit before them). The shuffle test, the bookkeeping and the handling of the gap were found sound; one small slip in the count of gaps was fixed, it changes no number here.

**Closed.** Same limit as before: two histories of evolution.

Run it again: `python -B proofwork/brainswap/swap_run.py unpack <temp>`, then `run <name> <folder> <temp>` for each run, one at a time, then `read <folder>`. The follow-up runs are named `mixed-early-2` and so on; `settle <folder>` applies their rule. Needs 6 GB of disk and about 4 GB of free memory.
