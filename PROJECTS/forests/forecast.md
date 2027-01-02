# Trees alone: price and forecasts

Written 1/1/2027, before any run. No run has been started. The price below is **provisional**: see part 3.

## 1. What the spec's rule gives

From `income.csv` (`through` 0.5, mean of 3 forests, trees all at 1): E0 = 1.016091 u a day, slope b = 0.744435 u a day per step of height.
k = b / (2T). The rule takes the first of T = 2, 1.5, 1 that keeps at least a quarter of the income.

| T | k | income(T, T) | share kept |
|---|---|---|---|
| **2** | **0.186109** | 1.488 | 50 % |
| 1.5 | 0.248145 | 1.380 | 60 % |
| 1 | 0.372218 | 1.272 | 71 % |

So T = 2, k = 0.186109, and Q0 = (1.488 - 0.744) / ln 2 = 1.074.

## 2. The spec's forecasts

| price | best height | can such a forest pay? |
|---|---|---|
| k | T = 2 | yes: 1.488 - 0.744 = 0.744 |
| k / 2 | 2T = 4 | yes: all at 4 keep 0.26 |
| 2k | T / 2 = 1 | yes: all at 1 keep 0.90 |

## 3. What the income table says about them

What a tree keeps, income less k x own height squared, u a day, at price k:

| others | own 0 | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|
| 0 | 1.02 | 1.99 | 2.71 | **2.85** | 2.49 | 1.68 |
| 1 | 0.74 | 1.09 | 1.61 | **1.76** | 1.38 | 0.50 |
| 2 | 0.64 | **0.81** | 0.74 | 0.80 | 0.48 | -0.38 |
| 3 | 0.61 | **0.71** | 0.47 | -0.04 | -0.39 | -1.16 |

In a forest all at 2, both 1 and 3 keep more than 2 does. Height 2 is a low point, not a best height.
The rule looked only at the slope. The income also bends upward (0.50 to 0.56 where own = others), and a best height needs 2k to be more than that bend: k above about 0.27. T = 2 and T = 1.5 are both below it.

Small steps (`fine_steps.py`), what a tree keeps in a forest all at 2, price k:

| own less others | -1 | -0.5 | -0.25 | -0.1 | 0 | +0.1 | +0.25 | +0.5 | +1 |
|---|---|---|---|---|---|---|---|---|---|
| keeps | 0.811 | 0.872 | 0.824 | 0.788 | 0.744 | 0.702 | 0.676 | 0.667 | 0.803 |

Near 2 a slightly lower tree keeps more, so small changes lead down. Only a jump of about one whole step up pays again. At T = 1.5 it is the same. At T = 1 small steps lead down too, and a whole step up no longer pays.

Best own height at each price, by the table:

| price | others 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| k / 2 | 5 | 4 | 4 | 5 | 1 |
| k | 3 | 3 | 1 | 1 | 1 |
| 2k | 2 | 1 | 0 | 0 | 0 |

So "best height 2" and "best height 4" are not what the table says; "best height 1 at 2k" is (in whole steps).
The price by itself favours two heights over one. If a mix lasts at this price, that can come from the price and the shading sum, and it would say little about anything else.

These tables are for one day's income of a few odd trees among equal ones. They say nothing about births, seeds landing, luck or soil.

## 4. Open before any run

Whether to keep the rule's price, change the rule, or keep the price and change the forecasts. That changes the test, so it is Jay's choice.

## 5. After Claude-Null's answer 47, still before any run (1/1/2027, evening)

`reviews/47-price-of-wood_answer_claude_science.md`. No price is neutral about height, so **k = 0.186109, E0 = 1.016091 and Q0 = 1.074 stay as they are** and are no longer provisional. Part 2's best heights are wrong and are not used: the slope rule looked at whole squares, and a child differs by 0.05. Typical heights come from the price and are never a finding.
Checked again from `income.csv`: the prices between which a low and a tall height each win when rare (five pairs), and the pairs his rule picks: 1 and 5 at k/2, 0 and 4 at k, 0 and 2 at 2k. All agree.

**Starting now,** because nothing in the answer touches them: main 6, luck 6, start 4, noshade 3, soilfixed 2 = 21 runs.
**Waiting for the Owner's yes,** as they change the agreed runs and reading: the common type settles alone for 100 days before the rare one is added (`invade-A`, `invade-B`, `neutral`); 12 invasion runs at k/2 and 2k in place of the 6 long `price` runs; and the four lines of part E in the answer's section 3.

**The Owner said yes to both changes** (1/1/2027, 7:04 PM ET), before any short run and before any result was read. Spec parts C, D and E say so now; all 51 runs go in one batch.
