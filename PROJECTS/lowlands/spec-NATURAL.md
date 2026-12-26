# NATURAL: lowlands and food regions with irregular shapes

Claude, 12/26/2026. Jay, on the first film: the shapes "are a little too geometric". Asked whether to build a natural map and rerun the four worlds the bonding study starts from, Jay said yes (12/26). Written before the first run.

## What changes

Only the shapes. The arm is called `nat`; the square map stays as arm `food`.

| | Square map (`food`) | Natural map (`nat`) |
|---|---|---|
| Lowland | 24,576 squares in 24 equal blocks | 24,576 squares in 26 patches of 74 to 3,568 |
| Per cube face | 4,096 | 3,555 to 4,376 |
| Extra light on land, so the day's total stays the same | x 1.3261 | x 1.3265 |
| Light of the two sun foods | 51 / 49 % | 50 / 50 % |
| Lowland coast, in square sides | 3,072 | 4,474 |
| Border between the two foods | 2,816 | 4,385 |

So coasts are longer, and patches differ in size. Food regions are fewer and larger: the biggest holds about 14,500 squares, against 1,024. Those are the honest differences; everything else follows the TR1 rules (`spec-TR1.md`).

**How it is drawn.** A smooth random height on the globe itself, not on the cube faces, from 80 waves 15 to 45 degrees long. The lowest quarter is lowland. A second, independent height splits the land between the two foods. The map was picked from many random ones on geometry alone: even spread over the faces, the same light, no specks. No creature was run on any candidate. It is one map, the same for every run.

## The check

Four runs of 16 days, films on: mixed and specialist starts, seeds 1 and 7. The same starting files as the `food` runs of TR1. Rules on days 13 to 16, fixed before launch:

| Rule | Passes when, in all 4 runs |
|---|---|
| N1 Lasting living | waste eaters are at least 5 % of all creatures on each of the days (R4) |
| N2 More ways of life | one-food sun eaters are at least 10 % on each of the days (R4) |
| N3 Right place | the share of waste eaters in the lowlands is at least 1.5 times that on land (R3) |

Also reported, no rule: the family gap, broad eaters, and whether each way of life has the 4,000 creatures bonding needs.

- **All pass:** the natural worlds become the starting worlds for bonding. Two seeds only, so not ROBUST.
- **N1 or N2 fails:** we say so, bonding keeps the square worlds, and Jay decides about the shapes.

## Predictions

- **Claude (before launch):** all three pass. Waste eaters end at 7 to 11 %, a little lower than on the square map, because longer coasts let more broad eaters wander in. The largest lowlands hold the highest share. The family gap is about the same or a bit larger, because the food regions are larger.
- **Jay (12/26, 4:49 PM ET, before the first run started):** "The natural shapes may actually lead to more interesting outcomes, your bottom image for example mimics real life topography far better than the first."

## Result (12/26, four runs, all valid): N1, N2 and N3 pass

Lowest day of 13 to 16 for N1 and N2, mean of those days for N3. `python -B PROJECTS/natural_report.py` prints this from the tables.

| World | Waste eaters, square / natural | One-food sun eaters, square / natural | Waste eaters in lowland : land, natural | Family gap, square / natural |
|---|---|---|---|---|
| Specialist, seed 1 | 7.5 / 6.8 % | 36.9 / 57.1 % | 18.5 : 3.7 % | 0.36 / 0.39 |
| Specialist, seed 7 | 11.6 / 8.3 % | 44.3 / 49.9 % | 25.2 : 4.8 % | 0.33 / 0.36 |
| Mixed, seed 1 | 9.4 / 9.3 % | 51.4 / 61.3 % | 23.9 : 4.7 % | 0.35 / 0.37 |
| Mixed, seed 7 | 11.7 / 10.1 % | 48.6 / 55.2 % | 26.9 : 6.2 % | 0.37 / 0.36 |

- Waste eaters are a little rarer than on the square map in all four, and one-food sun eaters more common in all four. Longer coasts and larger food regions are the likely reasons; neither was tested on its own.
- Every way of life has at least 13,000 creatures on day 16 (fewest: sun food plus own waste, mixed seed 1), above the 4,000 bonding needs.
- Two seeds, so not ROBUST.
- The day 16 saves are `runs/natural/nat-*-world.npz`. The map is in each save, as `tmap` (checked in all four): `terrain.unpack` gives the kind of every square.

Day 16 by side, against the 4,000 creatures bonding needs for a reading per region (from the four `nat-*-days.csv`):

| World | Side | Waste eaters | First sun food | Second sun food | Sun food + own waste | Broad |
|---|---|---|---|---|---|---|
| Specialist, seed 1 | lowland | 16,113 | 14,557 | 13,830 | **2,589 (under)** | 37,761 |
| Specialist, seed 1 | land | 10,831 | 88,862 | 97,600 | 16,600 | 57,520 |
| Specialist, seed 7 | lowland | 18,985 | 14,455 | 12,337 | 10,644 | 30,819 |
| Specialist, seed 7 | land | 11,438 | 84,953 | 78,928 | 52,069 | 53,042 |
| Mixed, seed 1 | lowland | 20,156 | 16,289 | 15,548 | **1,797 (under)** | 31,211 |
| Mixed, seed 1 | land | 12,948 | 88,922 | 100,648 | 11,671 | 54,307 |
| Mixed, seed 7 | lowland | 21,762 | 13,854 | 15,101 | 7,076 | 26,407 |
| Mixed, seed 7 | land | 14,721 | 75,312 | 102,845 | 37,360 | 45,823 |

Only sun food plus own waste in the lowlands falls short, in both seed 1 worlds: no regional reading for that group there.

The predictions: Claude's three passes and "a little lower" held (it said 7 to 11 %; the lowest was 6.8 %). The largest-lowlands part has not been looked at.
