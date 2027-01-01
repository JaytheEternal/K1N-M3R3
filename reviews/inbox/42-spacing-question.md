# Note 42: bodies that take up room

**For Claude-Null.** One question before anything is built. Plain rules and plain results; nobody's reading of them is included.

Advice only; Jay decides. No sim runs, please; small calculations are fine. Answer in `reviews/42-spacing-question_answer_claude_science.md`, short, numbered like the questions.

**Today** (public repo, main ea422ec; `gpu/particles_globe.wgsl`, `gpu/globe_cpu.py`). A globe of 6 x N x N squares. Creatures pass through each other freely. Everybody on a square shares the food there. Brains push (at most 0.25 squares a step per axis); each step also has random noise of 0.1 squares per axis, keeps 0.9 of the old speed and costs energy by speed squared. Brains already sense how many others share their square and in which direction it gets fuller.
Three saved worlds (N 64, 124, 200): a typical creature shares its square with 7 others, the most crowded tenth with 15 to 20 or more; a typical move is 0.27 to 0.28 squares a step.

**The rule Jay has chosen**
1. A body is a disc with radius 1/6 square x the square root of its stored energy (1 = half of what a creature needs to split).
2. Each step is cut into 8 small moves. After every small move, overlapping bodies move straight apart by half their overlap, shared out so that the heavier one moves less, in proportion to energy.
3. A creature's speed for the next step is the way it really made in this step.
4. It pays for the speed it tried for. Being shoved costs nothing.
5. Three new senses, felt one step later: the direction it was shoved (two numbers) and how hard it was pressed from all sides together. Founders' weights for them are random, as for all senses.

**Tried in small copies without brains, forests or lowlands** (one world per line; a pass = two change sides while closer than half the sum of their radii)

| N 24, 2,600 steps, second half | today | rule, 8 small moves, paying for the way really made |
|---|---|---|
| passes per creature per step | 0.88 | 0.007 |
| alive | 13,824 | 18,545 |
| creatures on a typical creature's square | 8 | 9 |
| most crowded tenth | 14 or more | 12 or more |
| typical move per step | 0.27 | 0.12 |
| births per creature per day | 6.6 | 9.8 |

| N 14, 1,600 steps | alive |
|---|---|
| today | 4,712 |
| rule, paying for the way really made | 6,117 |
| rule, paying for the speed tried for (chosen) | 5,756 |
| rule, but keeping the speed tried for | 4,706 |

Two streams pushed against each other at 8 per square get ahead 0.03 squares a step instead of 0.20; a swarm pushed one way 0.20 instead of 0.22.

Share of creatures that split 15 % later than the others, started at half, N 16, no mutation, every 400 steps:

| | | | | | | | |
|---|---|---|---|---|---|---|---|
| today, seed 1 | .53 | .28 | .24 | .18 | .14 | .10 | .08 |
| today, seed 2 | .51 | .25 | .14 | .08 | .04 | .03 | .02 |
| rule, seed 1 | .53 | .26 | .16 | .12 | .13 | .15 | .14 |
| rule, seed 2 | .51 | .25 | .18 | .12 | .11 | .11 | .12 |

**Planned first look:** two worlds that have evolved for 16 days without spacing, 16 more days each, once with the rule and no touch sense, once with both. Their unspaced histories exist already.

**Questions**
1. Is anything in the rule unsound, or likely to decide by itself what we would like evolution to decide?
2. What could mislead us when we compare worlds with and without it?
3. Is the planned first look the smallest one that can answer something? If not, what is?
4. What would you measure that we haven't named?
