# Report, job 018: a forest without creatures, up to the income table

Parts A, B, C and F are made. All seven tests pass with the stand-ins. Two things in the numbers should be looked at before the price is set: see "Before you set the price".

## The files
- `forest_alone.py`: the rules of A and B, every switch, the energy and light books, and one run from the command line.
  The same line starts a run and continues it from its last save; its head shows the options.
- `test_forest_alone.py`: the seven tests of F; exit code 1 on any FAIL. `--only 1,4` runs some of them.
  `--k --e0 --q0` replace the stand-ins. It needs `--out`.
- `income_table.py`: step 1. Writes `income.csv` and `income.txt` beside itself and picks no T.
  The 400-day forests go to `--out`.
- `NOTES.md`: my own choices, one line each.

## What the tests printed
With the stand-ins. They were run in groups at the same time, so the seconds are a little higher than alone.

```
k = 0.24, E0 = 1.0, Q0 = 0.5; forest of day 400, seed 1: was there already
OK   1 today's rule comes back: cover 0.3308 against 0.3288, mean life 4.799 against 4.815 days, deaths by debt 0 [63 s]
OK   2 energy book, 20 days: off by 7.8e-16 of income and starting stores (wood by itself: 2.3e-15); income 171937, starting stores 14000, burned 55150, wood 14077, seeds 71340, fruit 22245, deaths soil 23372 and debt 6476, births 29816; cover 0.331 at the start, 0.330 at the end [18 s]
OK   3 light book, every update of a day, both shade rules: 40 sums, worst off by 0.0e+00 of all light; in them 81735 blocked open squares and 42328 squares whose blocker is blocked itself [1 s]
OK   4 two squares by hand: light low 5990, tall 13380; income low 1497.5 (by hand 1497.5), tall 9685.0 (by hand 9685.0) [1 s]
OK   5 a night, and deep shade: H = 2 in full light: alive after 5 days, store never below 0.168 u; H = 6 in deep shade: in debt on day 0.8 [3 s]
OK   6 luck: own H from the parent, grown height not: 3331 births: child's own H at most 0.210 from its parent's (r 0.9996); grown height against parent's H r -0.009 (must be within 0.069), always the H of a living tree: True; at the start r -0.004 [5 s]
OK   7 same files: twice, and stopped and continued: 20 days, 3 files byte for byte: twice True, stopped and continued True; another run number gives something else: True [90 s]
```

Also tried with numbers from the table:
- T = 2 (k 0.186109, E0 1.016091, Q0 1.074): tests 2 to 6 pass.
- T = 1.5 (k 0.248145, Q0 1.186): test 5 passes; I ran no other.
- **T = 1 (k 0.372218, Q0 1.298): test 5 FAILS.** The tree of H = 2 in full light is in debt on day 3.8. At that price living costs it 1.19 u a day and the equator gives it about 1.27, so the reserve of three quarters of a day does not carry it from afternoon to morning. I see this as the price and not a fault in the code, but the test as written can't pass there. I changed nothing for it.

## The income table

```
Income of a marked tree over one day, in u; means of seeds 1, 7 and 8

through = 0.5
others \ own       0       1       2       3       4       5       6
           0   1.016   2.175   3.453   4.526   5.465   6.338   7.135
           1   0.742   1.272   2.350   3.438   4.360   5.156   5.901
           2   0.637   0.997   1.488   2.478   3.454   4.270   4.975
           3   0.606   0.892   1.213   1.635   2.590   3.492   4.244
           4   0.590   0.861   1.108   1.359   1.752   2.685   3.551
           5   0.581   0.846   1.076   1.254   1.475   1.846   2.775
           6   0.572   0.836   1.061   1.223   1.371   1.568   1.925

through = 0.0
others \ own       0       1       2       3       4       5       6
           0   1.016   2.175   3.453   4.526   5.465   6.338   7.135
           1   0.469   1.272   2.350   3.438   4.360   5.156   5.901
           2   0.257   0.722   1.488   2.478   3.454   4.270   4.975
           3   0.197   0.512   0.937   1.635   2.590   3.492   4.244
           4   0.165   0.450   0.727   1.083   1.752   2.685   3.551
           5   0.146   0.419   0.664   0.873   1.198   1.846   2.775
           6   0.128   0.400   0.634   0.810   0.989   1.290   1.925

E0 = 1.016091   (seeds: 1.0224, 1.0064, 1.0195)
slope b = 0.744435   (seeds: 0.7571, 0.7361, 0.7401)

     T         k   income(T,T)   share kept   at least 0.25
   2.0  0.186109      1.488419       0.4998   yes
   1.5  0.248145      1.380107       0.5954   yes
   1.0  0.372218      1.271795       0.7073   yes
```

Q0 by the page's rule, `(income(T, T) - k T²) / ln 2`: 1.074 for T = 2, 1.186 for T = 1.5, 1.298 for T = 1.

## Before you set the price
**1. At k for T = 2, height 2 is a low point between two better ones, not the best height.**
Income less k h² a day, own height across, through 0.5:

| others | own 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| all 2, k for T = 2 | 0.637 | 0.811 | **0.744** | 0.803 | 0.477 |
| all 1, k for T = 1 | 0.742 | **0.900** | 0.861 | 0.088 | -1.595 |

The income curve bends upward where own = others: just above the others a tree gains about 1 u per square, just below them it loses only about half a u. The rule `k = b / (2 T)` finds the height where the average slope is zero. That is a best height only if 2 k is larger than this bend (income at own + 1, plus income at own - 1, less twice the income at own), and the bend is about 0.5 for others of 1, 2 and 3. 2 k is 0.37 for T = 2, 0.50 for T = 1.5 and 0.74 for T = 1.
So at T = 2 both a lower and a taller tree earn more than an ordinary one, which by itself pushes toward two types; at T = 1 it doesn't. The price may thus help decide the main question, not just the typical height. This is arithmetic on the table for grown trees over whole squares; it leaves out growing up and when seeds fall. Worth a look by Claude-Null.

**2. Cover swings hard after the start.** Seed 1, mixed start, k for T = 2: 0.331 on day 0, 0.078 on day 10, 0.207 on day 20 (day 20 from test 2, same seed, run number and settings). It was rising again, but 0.078 is near the 5 % below which part E doesn't read a run, and I can't say if later swings go lower after day 50. With the stand-ins it was 0.330 on day 20.

## Times
On one core of a rented Linux machine:
- 400 days of today's rule: 40 to 62 s per seed.
- The table: 75 s for three seeds.
- 10 days of a run: 13 s with the set-up (T = 2 numbers); 20 days in test 2: 18 to 23 s.
- So 1,000 days would take about 15 to 22 minutes, not 10. That is under the page's 25, but not by much, and a slower core would go over. Time 10 days on your own computer first.
- More than 4/5 of it is `blockers_all`, copied as asked. The path of each ray doesn't depend on tree heights, so the squares it crosses could be worked out once for the 20 suns of a day. I didn't do that, as the job says to copy the function.

## What I chose myself
All in `NOTES.md`. The ones that could move results a little: a tree that reaches H keeps the reserve of its new height; a rare sprout gets no noise; the order inside a tick.

## Did the page contradict itself?
I found nothing that had to stop parts A, B, C and F. Left open for parts D and E:
- whether the `neutral` runs are without mutation and with F = W = 0, like the invasion runs they are the bar for (I would say yes);
- whether Q0 stays the same in the `price` runs with k/2 and 2k;
- which run number each run gets.

## Where I am least sure
- The two points under "Before you set the price".
- E0 and b come from the same 5 % of trees per seed. The three seeds lie within 1.006 to 1.022 for E0 and 0.736 to 0.757 for b.
- Test 1 compares one seed.
- Nothing was run on Windows, so the low-priority call and the drive check there are untested.

## Handing over
The branch could not be pushed: the repo takes only commits with verified signatures, and I have no key. So this comes as a zip with the seven new files. It is built on main at 1dd8d2d. Unpack it at the top of the repo; no file that exists is touched. `public-scrub.py` changed 0 files here, with the generic rules only, as the local rules file is not in the repo.
The coding was done by Claude in the cloud; the local team had no part in it.

DONE
