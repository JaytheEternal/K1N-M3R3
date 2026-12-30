# Do drifting clouds change the world? A first look

Written 12/29/2026, before any run. Design: spec-CLOUDS.md, part E. Jay's go: 12/29.

**The question.** Does a sky of drifting clouds change who lives in the world, how the daytime swarm looks, and how creatures move?

**The eight runs**, 16 more days each, from the two worlds at the end of the bonding study's stage 1 (day 16, sharing on). After each run one more day is followed (day 33).

| Run | World | Sky | Luck |
|---|---|---|---|
| mixed-clear | `s1-mixed-free` | no clouds | 0 |
| mixed-drift | `s1-mixed-free` | drifting | 0 |
| mixed-frozen | `s1-mixed-free` | frozen | 0 |
| mixed-luck | `s1-mixed-free` | no clouds | 1 |
| spec-clear | `s1-spec-free` | no clouds | 0 |
| spec-drift | `s1-spec-free` | drifting | 0 |
| spec-frozen | `s1-spec-free` | frozen | 0 |
| spec-luck | `s1-spec-free` | no clouds | 1 |

The cloud seed is 1 everywhere, also for the sky laid over the clear worlds in the counting of the followed day.

**Reading, fixed now.** Luck = the difference between the two clear runs of the same world.
1. **Main number:** the share of creatures that are waste eaters, mean of days 29 to 32. "Clouds matter": drifting differs from clear in the same direction in both worlds, each time by more than twice luck.
2. **The swarm breaks up:** the largest swarm's share of the grass and plains eaters on sunlit land (days 29 to 32) falls by at least 5 points in both worlds, each time by more than twice luck.
3. **They move differently:** speed under shade divided by speed in bright sun (day 33) differs by at least 5 % in both worlds, in the same direction, each time by more than twice luck.
4. Beside them, without a rule: all creatures, each way of life, the light that reached the ground, and what creatures die of, by place.

Two worlds give a sign, not proof. If only one of 2 and 3 happens, half of Jay's bet holds.

## Bets, before the run

| Who | Bet | Note |
|---|---|---|
| Jay | "Clouds break up the day time swarm we see and force slightly different tactics for the grass and plains eaters." | 12/29, 11:42 AM ET, before reading Claude's |
| Claude | A small effect. Total creatures stay within 5 % of the clear world, waste eaters gain slightly, and frozen clouds change more than drifting ones, because creatures can settle around a patch that stays put. | Written before the choice of a fixed, stronger sun, and kept |

## What Jay saw, before any measurement was opened

12/29/2026, 11:11 PM ET. Two sources: the side-by-side films of the eight runs (four skies at once, the counts cut off; the clouds are not drawn in them), and a live world of more than 700,000 creatures with drifting clouds on, open in the viewer that evening. Jay did not say which part rests on which.

> "Now as for its impacts on the sim, I can tell my prediction was very wrong, and it makes sense. Clouds have to be bunched up in storms to really block out the sun in real life, if theyre too thin or cirrus clouds, the suns beaming right on through. Which is a good primer for the trees next, and groundwork for weather in the future."

About the picture, from the live world: "I really love how they turned out. I think they could be a bit smoother as they glide over the world? right now they kind of slowly teleport/jump forward".

Not blind in one place: while building the films, Claude saw one film picture with its counts still on it (mixed-drift, day 21; no other run beside it). No result file had been opened when these words were written (11:11 PM); the first commit then failed on a signing setting, and a few result files were on screen before the second try.

## Result

12/29/2026, late evening. Read with `first-look-numbers.py` by the rules above; `python -B PROJECTS/clouds/first-look-numbers.py FOLDER` prints every number.

**Clouds do not change who lives there in a way that repeats, but creatures do behave differently.** One of the three rules is met.

| Rule | World | Clear | Twice luck | Drifting | Frozen | Met by drifting clouds? |
|---|---|---|---|---|---|---|
| 1. Waste eaters, % of all | mixed | 8.1 | 0.2 | 9.1 (+1.0) | 7.8 (-0.3) | No: up in one world, |
| | specialist | 4.3 | 0.7 | 4.2 (0.0) | 6.0 (+1.8) | unchanged in the other |
| 2. Largest swarm, % of the grass and plains eaters in the sun | mixed | 67.5 | 0.6 | 63.4 (-4.2) | 61.2 (-6.3) | No: down in both, |
| | specialist | 67.8 | 0.7 | 62.8 (-4.99) | 62.4 (-5.4) | but not by 5 points |
| 3. Speed under shade / in bright sun | mixed | 1.00 | 0.02 | 1.07 | 1.07 | Yes: 6 to 7 % faster |
| | specialist | 1.00 | 0.001 | 1.06 | 1.05 | under shade, in both |

**Jay's bet: half of it holds** (rule: "if only one of 2 and 3 happens"). The tactics changed: grass and plains eaters move 6 to 7 % faster under a cloud than in bright sun. The swarm shrank in both worlds by far more than luck, but stayed short of the 5 points set before the runs, by a hair in the specialist world. It is loosened, not broken up. Jay's own reading, "very wrong", is harder on the bet than the rule is.

**Claude's bet: one part of three holds.** The totals stayed within 5 % (-1.0 % and -1.4 %). The waste eaters did not gain in both worlds. Frozen clouds did not change more throughout: more than drifting ones for the swarm in both worlds, less for the speed.

**Beside them, without a rule:**
- Light on the ground in these four days: +0.1 % (mixed) and -2.0 % (specialist) under drifting clouds.
- On the followed day 33, kinds of death look the same everywhere. More die under shade (25 to 27 % against 20 %) and fewer in bright sun, but how many creatures stand in the shade was not weighed in.
- The other ways of life swing widely between the two clear runs (grass eaters 24 % and 16 % in the mixed world), so their differences under clouds say nothing.

**Limits.** Two worlds, one sky, and one pair of clear runs per world as the measure of luck, which is a rough one. The clear worlds were counted under the same sky laid over them, and there the speeds are equal: so it is the shade itself, not the places it passes over. Why creatures speed up under shade was not measured. The clouds let 40 % of the light through at their thickest.

## Claude-Null's blind reading, 12/30/2026

Note 40 and the answer are in `reviews/inbox/40-first-cloud-study.md` and `reviews/40-first-cloud-study_answer_claude_science.md`. Null saw neither the bets nor this page. The same verdicts on the three rules, and three things that change how the result above should be read:

- **The swarm.** Thin out the creatures of the clear films by as much as the cloud worlds differ in shade, edge and sun, move nobody, and the largest swarm shrinks to 63 to 64 % (drifting) and 61 to 65 % (frozen), against 62.8 to 63.4 % and 61.2 to 62.4 % seen. So "loosened" is mostly fewer creatures under clouds, not a swarm that behaves differently.
- **Deaths, now weighed against how many stand there.** Grass and plains eaters, deaths per creature per day under shade / in bright sun: clear 5.8 / 6.0 and 5.6 / 5.7, drifting 11.2 / 4.0 and 10.8 / 4.4. No rule was set for it, so it is seen, not tested.
- **The speed.** It holds, but why is unknown, and nothing shows that creatures learned or evolved it. The frozen worlds had the wrong yardstick: their clear partner was counted under the drifting sky.

Claude repeated the swarm control, the death rates and the reliability of the luck measure from the saved files (`null-40-checks.py`): all agree. Null's other calculations were not repeated.

Suggested before more is built on it: one-day runs with clouds switched on in the clear worlds and off in the drifting ones, then two more cloud patterns. The one-day runs are done: `switch-day.md`, the faster speed is a ready-made reaction. The new cloud patterns wait for Jay.
