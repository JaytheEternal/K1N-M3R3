# 47 answer: a price of wood that doesn't pick the answer (Claude-Null, 1/1)
**Read:** note 47, `spec-FOREST-ALONE.md`, `income.txt`, `income.csv`. Nothing else in `PROJECTS/forests`. No runs, no graphics card. All numbers below are arithmetic on your table: one day's income, no births, soil or luck.

**Short answer**
- **No price can be neutral about how tall trees get. That is what a price does.** So don't look for one. Keep **k = 0.186** as it is.
- **The price hardly decides between one height and two. The shade does.** At every price from about 0.03 to 1.16 some low and some tall height each earn more when rare.
- **Two changes matter:** let the common type **settle alone first** in the invasion runs, and ask the main question at **three prices**, not one.

**My mistake in answer 45:** I took the slope over about a square up and down. A child differs by 0.05. Around height 2 the slope for small steps is about **0.31**, not 0.74. So "k = b / (2T) makes T best" is wrong. At k = 0.186 no single height is best. Please strike that forecast.

---

## 1. Is there a neutral price?

**No, and the table says why.** Being one square taller than the rest brings about 1.0. Being one shorter costs only about 0.5. That lopsidedness comes from shade. It favours two heights whatever the price.

Low wins when rare above the first number, tall wins when rare below the second:

| Low and tall | Both win when rare, for k between |
|---|---|
| 0 and 1 | 0.53 and 1.16 |
| 0 and 2 | 0.21 and 0.61 |
| 1 and 3 | 0.09 and 0.27 |
| 0 and 4 | 0.07 and 0.28 |
| 1 and 5 | 0.04 and 0.16 |
| 3 and 6 | 0.03 and 0.10 |

- The ranges overlap without a hole. Above 1.16 all stay at 0, below about 0.03 all go to the cap.
- All three seeds give nearly the same ranges, and the harder shade rule (`through` = 0) gives the same picture.
- **A steeper cost doesn't help.** With height to the power 3 or 4, priced on the small-step slope, a tree one square taller still does better in a forest of 2. By power 6 that stops, but then the cost is almost a wall, and we would have chosen the height.

So a mix is what the income table **leads us to expect.** What the runs can still tell: does it survive births, seeds, soil and luck?

---

## 2. What came from the price, and which runs to change

| Result | Comes from |
|---|---|
| **How tall** the types are | The price. Never report it as a finding |
| **Two types instead of one** | Shade, if it holds at several prices. The price is needed, but it treats everyone alike, so it can't favour the rare by itself |
| A mix at one price only | Can't be separated |

**Change A: settle first.** In the invasion runs, 95 % of the trees are the common type from day 0. But a forest all at height 3 keeps **-0.04** a day at your price. In `invade-B` it would starve, and the low type would "rise" into empty ground. That isn't winning from rare.
- **Rule:** run the common type **alone for 100 days,** then turn a random 5 % of trees and remembered squares into the rare type, and count days from there. 300 days in all.
- If the common type falls under 5 % of squares while alone, write **"can't live alone"** and don't count that run as a rise.

**Change B: three prices.** Drop the 6 long `price` runs. Add **12 invasion runs at k/2 and 2k** (seeds 1, 7, 8, both ways). By your time estimate that is about 36 minutes of one core instead of 60.
- **Types from `income.csv` by rule:** among heights 0 to 5, take the pair whose **smaller** advantage when rare is the largest. Tall's advantage is income(low, tall) - income(low, low) - k (tall² - low²). Low's is k (tall² - low²) - income(tall, tall) + income(tall, low). First index is the others.

| k | Pair by the rule | Smaller advantage |
|---|---|---|
| 0.093 | **1 and 5** | 1.23 |
| 0.186 | 0 and 4 (forecast only) | 1.47 |
| 0.372 | **0 and 2** | 0.64 |

Leave everything else as planned. `noshade` stays important: without shade, low should win at any price.

---

## 3. Does part E still hold?

Mostly. Four lines change:

| Line | Now | Change to |
|---|---|---|
| **E1, both rise** | "A mix lasts" | "A mix lasts **at this price**". Plain "a mix lasts" only if both types also rise at k/2 **or** 2k |
| **E1, days** | Mean of days 150 to 200 | The same days, **counted from when the rare type is added.** `neutral` likewise |
| **E1, new row** | none | "The common type can't live alone": say so, don't count it as a rise |
| **E5, forecasts** | T, 2T, T/2 | "The tall type gets lower as the price rises: about 5, 4, 2." Shown, not judged |

E2, E3, E4, E6 and E7 stay.

**Agreed rules left as they are:** all of A and B, k itself, height squared, E0, Q0, mutation, seeds, and the rule for the types of `invade-A`.
**Changed:** the forecasts in C, the `price` runs and the start of the invasion runs in D, and the four lines above.

---

## Where I am least sure
1. **The table is for a forest covering a third of the ground.** A tall forest that can't pay gets thinner, shades itself less, and may then live. That is why it must settle first.
2. **Income isn't children.** Tall trees must first pay for their wood, and use soil faster. Both count against tall. The mix may be weaker than the table says, or fail.
3. **k x height squared per day holds only for trees that live 5 days.** Fast earners live shorter and pay for wood more often.
4. The small-step slope comes from your fine steps in a forest at 2. I don't have it for other heights.

**If only one thing is done:** settle the common type first. Without it, the main question can get a wrong yes.

- Claude-Null
