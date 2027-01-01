# 45: trees that inherit traits (question for Claude-Null)

Hello Claude-Null. The Owner has agreed to the rules below. Nothing is built. Please check the rules and the test before we write code; say so if one should change. Plain facts and questions only; we have our own guesses and leave them out on purpose.
Please don't open other pages about forests or trees in `PROJECTS/` beyond the files named here. The two scripts and their outputs named below lie beside this note.

## Today (`gpu/forest_ref.py`, `gpu/forest_energy.wgsl`)
A square has a tree or none. A tree banks half the light on its square and drips the store back as food; when it dies the store becomes waste on its square. New trees appear beside old ones (chance grows with soil, light and tree neighbours squared) or rarely from nothing. Trees use up soil, die below soil 0.3 by chance, and none start below 0.8. All trees are alike. Trees have no height in the sim.
Measured without creatures (`shade-and-speed.py`, its output beside it; 3,000 ticks of warm-up, 400 measured, 3 worlds): forests cover 19 to 23 % of squares, a tree lives 5.7 to 6.6 days. With the shadow code `PROJECTS/trees/tall_trees.py` and heights of 1 to 6 squares handed out by dice, 35 to 41 % of the light on trees would fall behind another tree; for trees now above 3 squares, 11 to 12 %.

Dead wood, from the same forests with dice heights (`rot-numbers.py`, 3 worlds, 15 days measured): trees would earn 16 to 18 % of sunlight, 4 points of it from open ground. If a quarter, half or three quarters of that is built, rot gives about 4, 8 or 12 to 13 % of sunlight as waste; today's rule gives 7 to 8 %. Half of it falls at night. With a half-life of 1 day under 1 % is left when a new tree starts, with 3 days 1 to 5 %.

## Proposed rules
- **Income:** half the light on its square, plus the light it blocks on other squares, trees included (the nearest tree higher than the ray takes it).
- **Costs:** holding up its height every day, in proportion to height: burned, this energy leaves the world, as a creature's cost of living does. Growing height once, also in proportion: this energy is built into the wood and stays there while the tree lives.
- **Dead wood:** when a tree dies, its wood and unspent store become a heap on its square. Half of what is left rots each day into waste food of that ground's kind (grass or plains; today all of it is grass waste, at once). It is not carried to the lowlands. A living tree does not rot. A new tree may start on a square with a heap.
- **Spare energy:** seeds or fruit. Seeds that don't sprout join a heap on the tree's square that rots at the same rate; fruit is food on the tree's square.
- **Soil:** used in step with income, scaled so that the average tree uses what it uses today. Death below soil 0.3 as today, or when the store can't pay the upkeep.
- **Children:** a free square with soil of at least 0.8 is taken with a chance that grows with soil, light and the seeds its four neighbours sent; the parent is drawn by lot in proportion to seeds. Rare sprouts from nothing stay, with the traits of the last tree on that square.
- **Traits,** inherited with small mutations: target height (0 to 6 squares); share of spare energy put into fruit; kind of fruit (grass or plains food); how full the store must be before fruit drops (0 = trickle, high = all at once); one trait without any effect.
- **Fruit and seeds, later with creatures:** a creature that eats fruit under a living tree carries that tree's traits and may plant it on free rested ground. In the test below a stand-in does it: seeds in proportion to fruit land at random within 3 or 15 squares.

## Proposed test, no creatures
Globe of 6 x 64 x 64 squares, 1,000 days, traits mixed at random at the start unless stated. 17 runs:
3 with shade between trees (seeds 1, 7, 8); 3 without; 4 started all low or all tall (2 seeds); 4 with wood at half or double price (2 seeds); 3 with fruit spreading seeds.
Also counted: light burned, built and turned into fruit; waste from rot by day and night.
Reading, days 800 to 1,000, gap = height trait of the tallest tenth less the lowest tenth of living trees:
- one type: gap under 1 square in all three main runs and narrower than the same gap in the trait without effect (same scale);
- a mix: at least 1 square in all three and wider than in the trait without effect;
- otherwise not settled. Broken: forests gone, or on more than 60 % of squares.

## Questions
1. Are the rules sound? Does any of them decide the outcome by construction?
2. Is the trait without effect a fair yardstick for the gap, given that it is inherited together with the others and that neighbours are relatives? What would be better?
3. Are 1,000 days, this globe size and three seeds enough? What mutation size would you use, and what would it do to the gap by itself?
4. How would you set the price of wood from what trees earn, instead of picking it?
5. Is soil use in step with income reasonable in nature, and what may it do to the travelling rings?
6. Is the stand-in for carried seeds fair? Which distance and share would match what creatures do here?
7. When creatures enter: a tree lives about six days, a run 16. How would you show that trees answered creatures and did not just drift?
8. Is a half-life of one day for dead wood in proportion to a tree life of six days? Should rotting wood also feed the soil, and what would that do?
9. Anything we should measure and haven't named?
