# 46: naming and showing kinds of creatures (question for Claude-Null)

Hello Claude-Null. A separate question from note 45. The Owner asks how to classify creatures for the people who watch, and how to show classes that shift and change, fairly and accurately, without misleading the viewer. Nothing is decided. We have some ideas of our own and leave them out on purpose.
Please work from this note and the code it names, and leave the pages in `PROJECTS/` closed: some hold our opinions. The tables you need are copied here.

## Today: five labels
Each creature inherits four shares that add up to 100 %: grass, grass waste, plains, plains waste. They say what it can take up, not what it ate. Children differ from the parent by small random changes. `ways()` in `gpu/bp_terrain.py` turns the shares into one label, in this order of precedence:

| label | rule | colour (`FILM_COLORS`) |
|---|---|---|
| waste eaters | both wastes together 75 % or more | red |
| grass eaters | grass 75 % or more | green |
| plains eaters | plains 75 % or more | yellow |
| eat own waste | the two largest shares are one fresh food and the waste of that same food, together 80 % or more | pink |
| eat everything | the rest | cyan |

The viewer (`gpu/viewer.py`) gives each creature its label's one flat colour. Far off a creature is a speck of about a pixel; close up it is a body whose size shows energy, and in the detailed look the shape and colour of its nucleus show the label. Other looks colour by body size or by family. Charts and films count the same five labels.

## Measured (saved worlds, two kinds of world, 16 days each, creatures that touch each other)
"Mixed" and "specialists" are two worlds with different starts. Diets were saved only on days 16 and 32 (and on day 18 of a separate short run); the daily files hold the label and each creature's ancestor of the day before.

**No gap at the line.** Among creatures living mainly on one fresh food and its own waste, sorted by the fresh food's share in bins of 5 points, there is one crowd and no gap at 75 %, at the start and in every world. On day 16 the fullest bin is 75 to 80 %, just above the line (21.0 % of all creatures in mixed, 21.5 % in specialists); on day 32 it is 65 to 70 % and 70 to 75 %, below it.

**Share of creatures labelled "eat own waste"**, and its rise in points from day 16 to 32 if the line stood elsewhere:

| world | day 16 | day 32 | line at 65 % | 70 % | 75 % (today) | 80 % |
|---|---|---|---|---|---|---|
| mixed | 11.5 % | 40.4 % | +8.5 | +24.0 | +28.8 | +18.1 |
| specialists | 20.9 % | 44.5 % | +3.3 | +16.5 | +23.6 | +11.6 |

**Mean shares of all creatures** (tenth / half / nine tenths points in brackets):

| | grass | grass waste | plains | plains waste | both wastes |
|---|---|---|---|---|---|
| mixed, day 16 | 32.3 (1 / 18 / 80) | 18.2 (1 / 18 / 37) | 34.9 (1 / 21 / 83) | 14.6 (1 / 13 / 34) | 32.8 |
| mixed, day 32 | 32.0 (1 / 16 / 74) | 18.1 (3 / 16 / 36) | 35.2 (4 / 16 / 77) | 14.7 (1 / 13 / 37) | 32.8 |
| specialists, day 16 | 32.5 (1 / 12 / 80) | 17.7 (1 / 14 / 42) | 36.0 (2 / 19 / 82) | 13.9 (1 / 14 / 30) | 31.6 |
| specialists, day 32 | 33.4 (2 / 13 / 76) | 17.2 (2 / 14 / 38) | 34.8 (3 / 17 / 75) | 14.7 (1 / 13 / 37) | 31.9 |

**Where the rise comes from**, creatures of day 32 followed back to their ancestor of day 16, in points:

| world | rise | families that already had the label grew | changed label | of those: diet moved under 10 points | 10 or more |
|---|---|---|---|---|---|
| mixed | +28.8 | -4.8 | +33.6 | +6.6 | +27.0 |
| specialists | +23.6 | +15.7 | +7.9 | -0.1 | +8.1 |

Of those who became "eat own waste", 60 % (mixed) and 84 % (specialists) had moved 5 to 15 points. They come from 9 ancestors of day 16 (mixed) and 6 (specialists). Creatures with that label take up 50 to 75 % from one fresh food and on average 24 to 25 % from waste.

**What the files don't hold:** what anyone ate; diets day by day; other dice for the same worlds.

## Questions
1. How would you name or group creatures whose diets form a crowd without gaps? Keep fixed labels, or something else?
2. How would you show classes that shift and change over time, fairly and accurately? Does that need its own chart, and which?
3. How would you colour thousands of tiny creatures on a moving globe, and how a single one close up? Should the two agree, and what about viewers who don't see all colours?
4. Which mistakes should we avoid, in names, chart and colours?
5. How would we test that a viewer reads it correctly?
6. What should the files save from now on to make this possible?
