# Choices the page doesn't settle (job 018)

**Order inside a tick**
- Who dies of soil and who is born is settled first, all from the state before the tick (cover, soil, seed levels q, traits). Then soil, then the energy update (every 5th tick), then the deaths, then the newborn are set.
- Soil under trees uses the income average a from before the tick, as `forest_ref` uses the old soil.
- A tree that the soil kills in an energy tick still earns in that tick. If it also ends in debt there, the cause is *debt*, counted once.
- A tree that ends in debt does steps 1 and 2 and nothing after them; its q still decays, which changes nothing.

**Energy**
- Step 5, after a tree has reached H in step 4 of the same update: the reserve is that of the height it has now, not the lower one it began with. Otherwise it would give away part of its first night.
- Steps 6 and 7 go for every living tree, grown or not. With W = 0 the pot drops at every update.
- k = 0 (test 1): wood costs nothing, so a tree is at its full height at its first update with s > 0.

**Births and dice**
- One uniform throw per square and tick serves death on a tree square and birth on a free one, as in `forest_ref`. A throw below the seed chance is a birth from a parent; between that and the sum of both chances, a rare sprout.
- Each newborn then uses one throw for the parent, five for the noise and one for `luck`, whatever the switches say. So runs that differ in a switch share their dice until their first different birth.
- The parent is drawn in proportion to q itself, not to q cut off at 4 Q0.
- A rare sprout takes the remembered traits as they are, without noise. It also inherits that square's founder number and mark.
- `luck` at birth: any tree alive before the tick. At the start: any other tree, never itself.
- All starting draws are made in every run. The marked 5 % is an exact number (rounded), drawn apart for trees and for free squares.

**Starting traits**
- `all:H` leaves Z, F, C and W mixed. `two:RARE:COMMON` sets F = W = 0, C = 0.5 and also Z = 0. Mutation isn't switched off by it: give `--mutation off`.

**The 10-day line**
- A line for day 0 is written too. Flows (births, deaths, energy, light) count since the line before; heights, traits and cover are of that moment.
- Births per tree by H: births in the 10 days by the parent's H, divided by the mean number of trees in that step (looked at 20 times a day). A second list does the same by the height the parent grows to, for `luck` runs.
- Latitude bands: below 20, 20 up to 45, 45 and above. Resting = free ground with soil below 0.8, rested = the rest of it.
- Founder lines are counted among living trees, and also over all squares.
- Saves are made only with a 10-day line. A continued run cuts `days.jsonl` back to its save and refuses other settings than it began with.

**Income table**
- The marked 5 % are drawn once per seed (`default_rng([seed, 0])`) and stay the same in all 98 cells, so that differences between cells are not noise from other marks.
- Slope b: "own" is the others' height, so each of the three terms is income(o, o + 1) less income(o, o - 1), halved.
- Income(T, T) for T = 1.5 lies on the straight line between (1, 1) and (2, 2).
- b is the mean over the three seeds' mean table.

**Computer**
- One core per run (the thread counts are set to 1), priority below normal. `--out` inside the repo or on the Windows system drive is refused.
- The tests ask for `--out` too, as they need the 400-day forest. `--k --e0 --q0` put the real values in place of the stand-ins.

**After the review (added when the job came in)**
- A tree that dies of debt is counted one tick (0.01 day) younger than one that dies of the soil in the same tick. Left as it is: it changes nothing in the run and far less than a day in the means.
- `test_by_hand.py` works out part B again tree by tree: the formulas the seven tests don't check by number.
- `fine_steps.py` gives the income of small height steps, for `forecast.md`.
- A stopped run now goes on under Windows too; the days file was replaced while still open.

**All runs (`run_all.py`)**
- Dice: the long runs all have run number 0, so a seed shares its dice between main, luck, noshade and the others until the first different birth. Each kind and direction of the short runs has its own number.
- Types of `invade-A`: the 10 % and 90 % points of each main run's 10-day lines, days 600 to 800, and then the plain mean over lines and runs (not one pool of all trees).
- `cores.txt` in the output folder says how many runs go at once; 0 pauses. A run set aside goes on from its last save and ends with the same files (tried: same bytes).
- Tried with one 20-day run of every kind, seed 1: all 13 ended, books closed.
- Mutation stops at day 800 in every long run, not only in main and luck, so that they differ from main in one thing only.
- Gemini's review (`PROJECTS/reviews/gemini-98e1c79-*.md`): three small things put right; the saves it asks about are written beside their name and then swapped (`save_npz`, `write_text`), and a continued run cuts half lines away.

**The rare type added later (`--rare-day`) and the reading (`read_runs.py`)**
- Day 100's line and save come just before the rare type does; the marks are drawn then, an exact 5 % of trees and of free squares.
- A turned tree keeps its stores, seeds, age and ground. Cut wood goes to the heap. A lower one grows from its own income.
- "While alone" is read on days 50 to 100: every start dips in its first weeks, and the first 50 days are never read.
- `neutral` runs are made at price k and height T only; their bar is used at all three prices.
- If a common type can't live alone, the seeds are named and the run counts as no rise, as the page says; the verdict still follows from the table.
- The bar is the highest share a neutral run shows in any single 10-day line of those days (not its mean): the stricter reading of "reaches".
- `read_runs.py` was tried on made-up runs that should give a mix, a takeover and "can't live alone": each came out.
