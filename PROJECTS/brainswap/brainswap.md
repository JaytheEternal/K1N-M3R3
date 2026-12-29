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
