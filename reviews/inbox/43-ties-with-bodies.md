# Note 43: a tie helps without bodies and costs children with them

**For Claude-Null.** Plain rules and plain results; nobody's reading of them is included. Please work from this note and the files it names, not from GitHub, memory or other pages in `PROJECTS/spacing`.

Advice only; Jay decides. No sim runs, please; small calculations are fine. Answer in `reviews/43-ties-with-bodies_answer_claude_science.md`, short, numbered like the questions.

**The tie** (`gpu/particles_globe.wgsl`, `b_flow`, `b_pull`, `s_birth`)
1. A tie forms only at birth, between child and parent, when a random draw falls below the child's own gene *stay* (0 to 1). At most six ties per creature. It ends when one of them dies, or at more than 4 squares.
2. Each step a tie moves energy from the richer to the poorer: an eighth of the difference x the smaller of the two *valve* genes.
3. It pulls toward a distance of one square (a quarter of the gap) and evens out their speeds (1/32 of the difference). Moving costs energy by speed squared.
4. A creature can split once it holds 2 units of energy; each half gets half.

**Bodies** are the rule of note 42: discs that can't pass through each other, 8 small moves a step, paying for the speed tried for, touch felt.

**The runs.** Two worlds (N 128) that evolved for 16 days with ties and without bodies. Each went on for two days twice: as before, and with bodies growing to full size over day 1. Results are from day 2. "Tied against single" compares newborns with the same *stay* gene, whose draw came out one way or the other; what the draw said at birth counts for good, and the dead are counted. Newborns whose parent had six ties are left out. Code: `PROJECTS/spacing/tie_count.py`, `tie_table.py`.

| Half a day after the birth, tied against single | world 1, no bodies | world 1, bodies | world 2, no bodies | world 2, bodies |
|---|---|---|---|---|
| the child's own children | +16.4 % | -11.0 % | +12.5 % | -12.7 % |
| the parent's later children | -0.9 % | -16.6 % | -1.2 % | -17.3 % |
| steps the child lived | +22.9 % | +4.2 % | +18.6 % | +3.3 % |
| steps the parent lived on | +8.0 % | +2.0 % | +7.8 % | +1.5 % |

| Living descendants of both, tied against single, % (standard error) | world 1, no bodies | world 1, bodies | world 2, no bodies | world 2, bodies |
|---|---|---|---|---|
| after 430 steps (a day is 4,300) | +6.4 (0.7) | -10.2 (0.9) | +4.9 (0.7) | -11.7 (0.9) |
| after 860 | +3.3 (1.1) | -9.8 (1.6) | +2.2 (1.1) | -11.7 (1.5) |
| after 1,290 | +4.2 (1.7) | -8.5 (2.4) | +0.6 (1.6) | -11.9 (2.1) |
| after 2,150 (the time set before the runs; the others were added later) | +5.8 (3.3) | +0.3 (5.0) | +1.1 (2.8) | -12.2 (3.8) |

| Per step, newborns 50 to 150 steps old, tied / single by the draw | world 1, no bodies | world 1, bodies | world 2, no bodies | world 2, bodies |
|---|---|---|---|---|
| eaten | .01437 / .01449 | .01154 / .01206 | .01465 / .01481 | .01162 / .01217 |
| got by sharing | .00017 / .00000 | .00013 / -.00001 | .00016 / .00000 | .00010 / -.00001 |
| paid for moving | .00578 / .00682 | .00323 / .00332 | .00583 / .00681 | .00343 / .00350 |
| energy held | 1.104 / 1.014 | 1.176 / 1.134 | 1.123 / 1.038 | 1.195 / 1.155 |

Their parents, same time: sharing -.00075 / -.00023, -.00083 / -.00026, -.00068 / -.00020, -.00071 / -.00021. The push a tie gives inside one square is 0.4, 1.0, 0.6 and 1.2 % of what tied creatures pay for moving, worked out one step at a time.

| | world 1, no bodies | world 1, bodies | world 2, no bodies | world 2, bodies |
|---|---|---|---|---|
| tied, at the start and at 0.9 of day 2, waste eaters | 91, 92 % | 91, 68 % | 90, 91 % | 90, 54 % |
| the same, grass eaters | 57, 51 | 57, 33 | 47, 51 | 47, 26 |
| plains eaters | 43, 51 | 43, 23 | 39, 46 | 39, 28 |
| eaters of their own waste | 63, 71 | 63, 36 | 54, 55 | 54, 30 |
| eaters of everything | 71, 72 | 71, 52 | 78, 74 | 78, 49 |
| alive, mean of day 2 | 378,066 | 452,525 | 369,791 | 437,939 |
| births per creature a day | 7.8 | 8.4 | 7.5 | 8.5 |
| eaten per creature per step | .0150 | .0125 | .0152 | .0129 |

**Questions**
1. Is the comparison by the draw sound? What could still make tied and single newborns differ, apart from the tie?
2. What in the rules makes a tie help without bodies and cost children with them? If several causes fit, which ones?
3. What is the smallest run that would separate them?
4. Does anything here call for changing the tie as it is now? If so, what is the smallest change, and what would it decide by itself that we would like evolution to decide?
5. What have we not considered?
