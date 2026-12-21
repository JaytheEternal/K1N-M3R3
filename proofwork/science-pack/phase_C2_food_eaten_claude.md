## P2 + P3: one year each, averages after step 10,000

| arm | seed | steps | alive | min alive | births / creature / day | food held a0 | push | speed | max ledger error |
|---|---|---|---|---|---|---|---|---|---|
| S1-H64 | 1 | 51600 | 360970 | 356257 | 3.1527 | 0.813 | 0.0628 | 0.3209 | 0 |
| S1-H64 | 2 | 51600 | 375177 | 369436 | 2.3847 | 0.818 | 0.0708 | 0.3057 | 0 |
| S1-H64 | 3 | 51600 | 336039 | 330423 | 3.0811 | 0.811 | 0.0703 | 0.3497 | 0 |
| S1-H96 | 1 | 51600 | 369320 | 364570 | 3.2467 | 0.809 | 0.0565 | 0.3121 | 0 |
| S1-H96 | 2 | 51600 | 346801 | 337321 | 2.6584 | 0.821 | 0.0732 | 0.3374 | 0 |
| S1-H96 | 3 | 51600 | 329114 | 312726 | 3.1573 | 0.807 | 0.0711 | 0.3575 | 0 |
| S0-H64 | 1 | 51600 | 379544 | 375236 | 3.2149 | 0.802 | 0.0536 | 0.3007 | 0 |
| S0-H64 | 2 | 51600 | 377575 | 370505 | 2.8227 | 0.810 | 0.1273 | 0.3030 | 0 |
| S0-H64 | 3 | 51600 | 349606 | 343872 | 2.8395 | 0.817 | 0.0674 | 0.3335 | 0 |

| arm | runs | births / creature / day mean | seed spread (max-min) | die-off (min < 50% of mean) | ledger error |
|---|---|---|---|---|---|
| S1-H64 | 3 | 2.8728 | 0.7681 | no | 0 |
| S1-H96 | 3 | 3.0208 | 0.5883 | no | 0 |
| S0-H64 | 3 | 2.9590 | 0.3923 | no | 0 |

## P2 direct (spec RF1, re-run cr_*): food eaten per creature per day + determinism vs the first run

| arm | seed | food eaten / creature / day | re-run log.csv vs first run |
|---|---|---|---|
| S1-H64 | 1 | 117.104 | IDENTICAL |
| S1-H64 | 2 | 120.723 | IDENTICAL |
| S1-H64 | 3 | 133.212 | IDENTICAL |
| S1-H96 | 1 | 120.503 | IDENTICAL |
| S1-H96 | 2 | 127.780 | IDENTICAL |
| S1-H96 | 3 | 129.295 | IDENTICAL |
| S0-H64 | 1 | 123.840 | IDENTICAL |
| S0-H64 | 2 | 123.483 | IDENTICAL |
| S0-H64 | 3 | 128.381 | IDENTICAL |

| arm | runs | food eaten / creature / day mean | seed spread (max-min) |
|---|---|---|---|
| S1-H64 | 3 | 123.680 | 16.109 |
| S1-H96 | 3 | 125.859 | 8.792 |
| S0-H64 | 3 | 125.235 | 4.898 |
