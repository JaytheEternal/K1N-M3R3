# Spec READOUT: what is happening, in plain words (viewer step 4a, Claude 12/27)

New file `gpu/readout.py`, standard library only: no numpy, no world, no window. One function:
`sentences(now, before=None) -> list of str`. It reports what the numbers say. It never says why, and never predicts.

`now` and `before` are dicts. `before` is the same world a while ago, or None when nothing older is known.
- `step` int, `day_steps` int: steps so far, and steps in a day
- `ways`: list of 5 ints, the living creatures of each way of life; their sum is the number alive
- `largest`: int, creatures in the largest body; None when bonds are off. `tied`: int, creatures with at least one bond; None when bonds are off
- `shut`: bool, True while sharing is off (only matters with bonds)

Rules. Work in whole numbers (cross-multiply): 1.1 x 40.0 in floating point is not 44. Every sentence ends with a full stop. Nothing is changed in the dicts.
**W1 Day.** First: "Day 3." The day is step // day_steps + 1.
**W2 Alive.** Second: "370,000 are alive." Rounding: under 1,000 exact; from 1,000 on to three significant digits (373,623 -> 374,000; 1,234 -> 1,230; 9,995 -> 10,000), halves away from zero, always with
commas. Exactly 1: "1 is alive." 0: "Nothing is alive." and then the list ends: no more sentences.
**W3 Growth of all.** Third. With `before`, before's sum above 0: change = (now - before) / before. From +5 % on: "That is 12 % more than half a day ago." From -5 % down: "... 12 % less than ...". Between: "That is about
the same as half a day ago." The percent is a whole number, halves away from zero; from +100 % on say how many times instead: "That is 2.3 times as many as ..." with one decimal (also "2.0 times").
**W4 The time words.** gap = now step - before step. gap <= 0: `before` is ignored completely, as if it were None. Else d = gap / day_steps: under 0.375 "a few hours ago"; under 0.75 "half a day ago"; under 1.5
"a day ago"; else "N days ago", N = d to the nearest whole number, halves up.
**W5 The ways of life.** Names in order: "Waste eaters", "Grass eaters", "Plains eaters", "Creatures that eat their own waste", "Creatures that eat everything". One sentence for each way that has living creatures, the
largest group first, equal groups in the order above: "Waste eaters are 8 % and growing." Share of the living as a whole percent, halves up; a share under 0.5 % says "under 1 %"; a share that would round to
100 % while others live says "over 99 %"; the only way alive says "Waste eaters are all that is left." (no trend).
Trend with `before`, before's sum above 0: s and s0 are the two shares in percent, unrounded. s - s0 >= 1 and s >= 1.1 x s0: " and growing". s0 - s >= 1 and s <= 0.9 x s0: " and shrinking". Else " and steady". Without
`before`: no trend, "Waste eaters are 8 %."
**W6 Gone.** With `before`: a way that had creatures then and has none now, in the order above, after W5: "Waste eaters have died out since a day ago."
**W7 Bodies.** With bonds on, last: tied 0: "Nobody is tied to another." Else "38 % are tied to others. The largest body has 380 members." as two sentences (share rounded as in W5, of the living; all of them: "All
are tied to others."; the size exact, with commas; a sentence always starts with a capital: "Under 1 % are tied to others."). Then, when `shut`: "Sharing is off."
**W8 Worlds without ways of life.** `ways` is None and `alive` holds the number alive (in `before` too): W5 and W6 say nothing.
