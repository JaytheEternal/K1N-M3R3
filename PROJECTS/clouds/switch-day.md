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
