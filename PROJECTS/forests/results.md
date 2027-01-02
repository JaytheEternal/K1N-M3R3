# Trees alone: results of the 51 runs (1/1/2027)

Rules and reading were fixed before any result was read (`spec-FOREST-ALONE.md` part E, `forecast.md`). Full tables: `reading.txt`, made by `read_runs.py`. Price k = 0.186109. Heights are in squares. How tall trees are comes from the price and is not a finding.

**Not read, as the page says:** `luck-seed1` and both `start-tall` runs, as their forests covered less than 5 % of the ground. All books close.

## 1. Does a mix of low and tall last? By the rule, no, at none of the three prices
Share of the rare type, days 150 to 200 after it came in as 5 %, seeds 1, 7, 8. Bar 0.148 (the highest of six neutral runs; the other five stayed below 0.072).

| Pair | Tall rare | Low rare | By the rule |
|---|---|---|---|
| evolved types, 0.22 and 1.38, price k | 0.33 0.32 0.28 | 0.12 0.07 0.10 | the tall type takes over |
| 1 and 3, k (shown only) | 0 0 0 | 1 1 1 | the low type takes over |
| 1 and 5, k/2 | 0 0 0 | 1 1 1 | the low type takes over |
| 0 and 2, 2k | 0 0 0 | 0.99 0.99 0.99 | the low type takes over |

**The first row is close.** Neither type had replaced the other when the runs ended: the tall one stood near 0.3, and the low one was still rising from 0.05 (0.13, 0.09 and 0.12 on the last day). "Takes over" is the rule's word, not what was seen. Longer runs could turn it either way.
No common type failed to live alone. The income table alone led to expect a mix in the three pairs picked by it or near it; births, soil and luck undid that for the wide pairs.

## 2. What evolves
Six worlds of six end low: mean height 0.80 to 0.87 over days 600 to 800, 0.79 to 0.89 on day 1,000, one broad hump and not two. With `luck` (height handed out by dice) the five readable worlds stay between 2.8 and 3.2, so the low height is selected and no accident.

## 3. Does shade cause height? Yes
Without shade the mean height is 0.22 to 0.23. Main less noshade: 0.63, 0.65, 0.60; the rule wanted 0.5 in all three.

## 4. Does the start matter? Can't be said by the rule
All at 0.5: 0.78 and 0.84, like the mixed start. All at 5: the forest nearly died (under 0.2 % of the ground by day 10), came back after day 400 and was still getting lower on day 1,000 (1.11 and 1.29).

## 5. Price (shown, not judged)
At k the evolved tall type is 1.4, not about 4 as the income table's pair had it. The other two tall types were set by the table, so the runs don't test that forecast.

## 6. Soil rule
With fixed soil use trees grow taller (1.25 and 1.26 against 0.86 and 0.87), cover more ground (34 % against 30 %) and live a little longer (4.0 against 3.7 days). Two seeds.

## 7. Check of the code
Fruit without carriers falls to 0.035 to 0.039 in all six: below 0.05, as it should.

## How long a forest needs to settle (seen by eye, no rule)
Ground cover: 100 to 150 days. Mean height: about 300 days from a mixed start; from all at 5, more than 1,000.

---

# Added test: the close pair to day 1,000 (decided after the results above were seen)
Rule in `longer.md`, committed before the start; table in `longer.txt`. **The first verdict above stays as it is.** The Owner bet on the short trees before anyone read it.

**By this rule: both types hold to day 1,000 from both starts, but the two starts have not met.** Share of the tall type (1.38) against the low one (0.22), mean of days 900 to 1,000, seeds 1, 7, 8:

| Start | Tall share | Mean |
|---|---|---|
| tall began at 5 % | 0.52 0.53 0.49 | 0.51 |
| tall began at 95 % | 0.65 0.76 0.63 | 0.68 |

- Each type climbs when it is rare, in all six runs, from both sides towards a tall share somewhere between a half and two thirds. The starts lie 17 points apart; the rule wanted less than 15. They were still closing in at the end.
- So day 300 was too early for this pair. The low type, at 7 to 12 % then, needed far longer.
- It speaks for this pair at this price only. At half and double price other pairs were tested, for 300 days, and the low type stood at 98 to 100 %, so "a mix lasts" in general is not shown.
- No neutral run goes to day 1,000, so chance over that time was not measured.

**Where they stand** (looked at afterwards, not part of `longer.md`). Tall share by latitude, days 900 to 1,000:

| Start | below 20° | 20 to 45° | above 45° |
|---|---|---|---|
| tall began at 5 % | 0.07 0.09 0.06 | 0.63 0.64 0.56 | 1.0 1.0 0.99 |
| tall began at 95 % | 0.25 0.47 0.25 | 0.79 0.87 0.75 | 1.0 1.0 1.0 |

The split is mostly by place: nearly all tall towards the poles, mostly low near the equator when the tall type began rare. Only between 20 and 45 degrees do both hold at least 10 % in all six runs, which the page's band rule calls side by side. That band is wide, so it can also hold a border between two places; it was not looked at more finely.
