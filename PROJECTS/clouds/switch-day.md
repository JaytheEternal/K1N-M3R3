# Is the speed under clouds a ready-made reaction? The one-day switch test

Written 12/30/2026, before any run. Suggested by Claude-Null (answer 40, check 5). Null's other suggestions wait for Jay.

**The question.** Grass and plains eaters in worlds with drifting clouds move about 7 % faster under shade than in bright sun. Do creatures that never met a cloud do that straight away, or only creatures whose families lived under clouds for 16 days?

**The four runs.** The saved worlds of the first look, at the end of day 32, each followed for day 33 only. The saves are read, never changed.

| World | Sky on days 17 to 32 | Sky on day 33 |
|---|---|---|
| mixed-clear, spec-clear | none | **drifting**, switched on at the start of the day |
| mixed-drift, spec-drift | drifting | **none**, switched off at the start of the day |

Same steps, same cloud pattern (seed 1) and same strength as day 33 of the drifting worlds. With clouds off, that sky is laid over the map in the counting only. Counting as in the first look: 215 looks, sunlit land, no newborns.
**Gap** = (speed under shade / speed in bright sun) minus the same number of that world's clear run on day 33 (0.997 mixed, 0.996 specialist), in hundredths. The drifting worlds had +7.4 and +6.9.

**Reading, fixed now**
1. **Clouds switched on in clear worlds**
   - Gap at least 5 in both worlds: **a ready-made reaction.** Sixteen days of clouds were not needed for it.
   - Gap under half of the drifting world's gap (under 3.7 mixed, under 3.4 specialist) in both: **the days under clouds matter.**
   - Anything else: undecided.
2. **Clouds switched off in drifting worlds**
   - Gap between -2 and +2 in both: nothing is left once the clouds are gone.
   - Gap at least 5 in both: creatures speed up at those places without any shade, so shade is not the cause.
   - Anything else: undecided.
3. **Deaths in shade** (first rule for this; it was only seen before). Clouds switched on: grass and plains eaters die at least 1.5 times as often under shade as in bright sun in both worlds = shade kills from the first day. The drifting worlds had 2.8 and 2.5.

Beside them, without a rule: the gap in each fifth of the day.

**What this cannot tell.** Whether it is the dimmer light or the hunger that makes them faster. Lives are short (half end within 0.07 day), so a day is many generations: the first fifth is the closest to "at once". Two worlds and one cloud pattern, as before. A gap that comes at once does not say how that reaction came to be.

**Run:** from `gpu/`, `python -B ../PROJECTS/clouds/switch_day.py RUN on|off F:/Kinmere-data/clouds/first F:/Kinmere-data/clouds/switch`; read with `switch_read.py`.

## Result, 12/30/2026

**It is a ready-made reaction.** Creatures that had never met a cloud moved faster under shade from the first day, almost as much as those with 16 days of clouds behind them. Once the clouds were gone, nothing of it was left. All three readings came out the same in both worlds.

| Day 33 | mixed: gap | deaths, shade / sun | specialist: gap | deaths, shade / sun |
|---|---|---|---|---|
| Clear world | 0 | 5.8 / 6.0 | 0 | 5.6 / 5.7 |
| Clear world, other dice | +1.2 | 6.1 / 5.7 | 0.0 | 5.8 / 5.9 |
| Drifting clouds since day 17 | +7.4 | 11.2 / 4.0 | +6.9 | 10.8 / 4.4 |
| **Clear world, clouds switched on** | **+6.2** | **10.9 / 4.4** | **+6.5** | **11.5 / 4.5** |
| **Drifting world, clouds switched off** | **+0.9** | **5.8 / 5.7** | **-0.3** | **5.6 / 5.8** |

Deaths are per grass or plains eater per day.

1. Switched on: at least 5 in both worlds, so **a ready-made reaction**.
2. Switched off: between -2 and +2 in both, so **nothing is left behind**. That also rules out the places as the cause.
3. Deaths: 2.5 and 2.6 times as many under shade, so **shade kills from the first day**.

Gap by fifths of the day, clouds switched on: mixed +8.0 +5.7 +3.7 +5.7 +8.0, specialist +5.6 +5.7 +6.7 +7.2 +7.3. It is there in the first fifth; single fifths swing too much to read a trend.

**Still open.** Dimmer light or hunger: this test cannot tell them apart. "Ready-made" also does not say why creatures have it.

**What changed after the rule was written:** only how a world is loaded. Memory was short twice (the guard stopped two starts, no result written), so the brains are now read from disk in pieces: 0.7 GB of memory instead of over 2. As a check, day 33 of `mixed-clear` was run again this way with nothing switched, and gave exactly the same deaths and speeds as in the first look.
