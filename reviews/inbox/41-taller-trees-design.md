# 41 - Taller trees: is this the right design and the right test?

For Claude-Null. A blind question about a design; nothing is built. Advice only; Jay decides. No sim runs, please; small calculations are fine.
Answer in `reviews/41-taller-trees-design_answer_claude_science.md`, headings A, B, C, D, short.

**Please leave these unopened until your answer is written:** the design page "Taller trees for Kinmere", `PROJECTS/clouds/switch-day.md`, `PROJECTS/clouds/first-look.md`, `PROJECTS/rings/`, `PROJECTS/reviews/gemini-*`
and git log messages from 12/29 on. They hold predictions or readings.

## What exists today
Forest squares bank half of the light that falls on them in a store. The store drips back as food day and night (a quarter a day) and becomes waste when the trees die.
Trees cast no shadow. Trees use up a quarter of their soil a day, start only at soil 0.8 or more and begin to die at 0.3, after 4 to 5 days. Bare ground refills. The forest feels neither creatures, clouds nor food.

## The proposed change (a switch, off = today)
- Every square has its own full height for a tree, from dice fixed for the world: 1 to 6 squares (half below 2.3, one in ten above 5.1).
- Height = full height x (0.8 - soil) / 0.4, kept between 0 and full height.
- 100 times a day each lit open square looks toward the sun and finds the nearest tree square high enough to block it.
- Half of the light of a blocked square goes to that tree's store. All light sums stay exact. Forest growth does not feel the shade.
- With clouds on, the order is sun x map x clouds, then trees.

## What it does to the light (forests and sun only, 3 forest seeds, natural map, no creatures)
| Full height, squares | Share of all light moved | Light lost next to a tree | 4 squares away | Standing stores | Waste from dying trees |
|---|---|---|---|---|---|
| 1.5 | 1.1 to 1.5 % | 10 to 11 % | 1 % | x 1.06 to 1.07 | x 1.18 to 1.19 |
| 3 | 2.2 to 2.8 % | 16 to 17 % | 4 % | x 1.13 to 1.15 | x 1.30 to 1.32 |
| **1 to 6, mixed (the design)** | 2.4 to 3.2 % | 16 to 17 % | 4 to 5 % | x 1.14 to 1.16 | x 1.30 to 1.32 |
| 5 | 3.3 to 4.3 % | 20 to 21 % | 7 % | x 1.20 to 1.22 | x 1.37 to 1.40 |

In the design about 13 % of the moved light changes its kind of food (a tree on grass land shading plains, or the other way round).
Code and output: `tree-numbers.py`, `varied-heights.py` and their .txt; reference code `tall_trees.py`.

## The proposed test
Two worlds (`mixed`, `spec`), 16 days each, against the clear and luck runs of note 40:
1. tall trees, clear sky;
2. "even shade": the same trees get the same amount of extra light at each moment, taken as an equal share from all lit open ground;
3. tall trees with drifting clouds, against the drifting runs of note 40.
Main number: creatures per forest square / creatures per open land square, mean of days 29 to 32. Rule: 1 differs from 2 in the same direction in both worlds, each time by more than twice luck.

## Questions
**A.** In note 38 you advised letting trees bank more of their own light first, and shadows on neighbours later. This design does shadows at once. What is lost, and does run 2 make up for it?
**B.** Height follows soil, so no young tree is tall; full height is a die per square, so trees of the same age do differ. Which results stay impossible to read, and is there a better source of height?
**C.** Is the main number the right one, and is reusing the earlier clear, luck and cloud runs sound?
**D.** What could make this design mislead us that is not listed here? Put the cheapest check that could change the design first.

- Claude-Heron
