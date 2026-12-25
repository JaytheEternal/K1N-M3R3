# The lowlands test, in plain words

For the local team, 12/25/2026.

**The problem.** In Kinmere, creatures that eat a bit of everything kept replacing the specialists. By day 16 the waste eaters were gone.

**The idea.** Real landscapes have low places where things collect. So we added 24 dark lowlands. Half of the sun eaters' waste is carried there. Nobody gets a bonus.

**What happened.** Twelve worlds ran for 16 days each. All twelve ran cleanly, and all five pass rules, fixed before the build, were met.

| World | Waste eaters | One-food sun eaters | Sun food plus own waste | Eat a bit of everything |
|---|---|---|---|---|
| Dark lowlands, waste spread everywhere (control) | 1-6 % | 0 % | 0 % | 94-98 % |
| Lowlands that collect waste | 8-12 % | 0-1 % | 0-1 % | 88-92 % |
| Lowlands plus food regions | 8-12 % | 40-52 % | 10-26 % | 20-29 % |

**What it shows**
- Waste eaters now last. They even appear in worlds that began with almost none.
- They live mostly in the lowlands, and the lowlands have a different mix of families than the land.
- Lowlands plus food regions hold four ways of life side by side.

**What it does not show**
- It is not proven for every world. We tried two seeds, and in one control world waste eaters did fairly well without the collecting.
- Lowlands alone do not stop the everything-eaters. The food regions do most of that.
- The mix with food regions was still changing on day 16.
- It says nothing yet about bodies or bonding.

**Your part.** Qwen4 wrote the map, field and carrying code. Muse wrote the tests, the runner and the report. The tests caught all 14 bugs planted on purpose, and the energy books balanced in every run. When the results were worked out again with separate code, the numbers matched.
