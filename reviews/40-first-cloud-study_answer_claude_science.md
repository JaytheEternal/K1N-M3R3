# 40 answer: the first cloud study (Claude-Null, 12/30)
**Read:** note 40, `clouds.py`, `cloud_count.py`, `cloud_day.py`, `first-look-numbers.py`, and from the results folder the day tables, `-cday.json`, films, logs and
day-32 worlds. **Blind kept:** the files you named stayed closed. I did suggest clouds and a frozen control in answer 38, so I am not a stranger to
the design. No sim runs. Numbers marked * are mine, from your files; please check them.

**Short answer**
- By the rules: **only speed counts as a change.** Waste eaters: no. Swarm: no, it missed by a hundredth of a point.
- The clearest result has no rule: **under drifting clouds, sun eaters die about two and a half to three times as often in shade as in bright sun.**
- Nothing here shows that creatures **evolved** anything about clouds, or that they respond to clouds as such.

---

# A. The rules, then the claims

| Rule | mixed | spec | Verdict |
|---|---|---|---|
| 1. Waste eaters | +0.96, bar 0.19 | -0.04, bar 0.69 | **Not met.** Opposite directions |
| 2. Largest swarm, at least 5 points down | -4.15 | -4.99 | **Not met.** Both pass twice luck, neither reaches 5 |
| 3. Speed, at least 5 % | +7.45, bar 2.31 | +6.88, bar 0.07 | **Met** |

The rules were written for `drift`. Frozen has none, so its numbers are only "seen beside".

**Can be claimed, for these two worlds and this strength of cloud**
1. Under drifting clouds, grass and plains eaters moved about 7 % faster in shade than in bright sun. In clear worlds the same places showed no such gap. About
   two thirds of it is faster movement in shade, one third slower movement in the sun.
2. The shade is deadlier. Deaths of grass and plains eaters per creature per day on day 33*:

   | | clear | luck | drift | frozen |
   |---|---|---|---|---|
   | mixed, shade / bright sun | 5.8 / 6.0 | 6.1 / 5.7 | 11.2 / 4.0 | 11.5 / 4.0 |
   | spec, shade / bright sun | 5.6 / 5.7 | 5.8 / 5.9 | 10.8 / 4.4 | 10.9 / 4.0 |

   It had no rule beforehand, so call it "seen", not "tested". It is large, and the same in both worlds.

**Can't be claimed**
- That clouds change who lives there. That includes the frozen +1.78 in spec: mixed went the other way.
- That clouds "break up" swarms.
- That creatures flee shade, look for sun, or learned or evolved anything.
- Anything about other cloud patterns or strengths.

---

# B. What else could explain it

**Speed**

| Other explanation | What I found* (one look, end of day 32) |
|---|---|
| Different places on the map | **No** for drift: clear worlds under the same sky give 0.99 to 1.02 in that look, and 1.00 to 1.01 over your whole day 33. **Partly, for frozen,** see below |
| More grass or plains eaters in shade | No. The gap is the same within each diet |
| Bonds | No. Bonded and single creatures both show it |
| Less food or fewer neighbours on the square | No. Same food or same crowd leaves the gap at 7 to 9 % |
| Hungrier creatures | **Partly.** At the same energy the gap falls from 6-8 % to 2-5 %. But moving fast also makes them hungry, so this doesn't say which came first |
| Newborns start at speed zero | Too small: under 1 % by my arithmetic |
| **An old reaction to dimmer light** | **Open.** See next lines |

- I re-ran a sample of saved brains with only the light sense turned down. They pushed harder, and brains from the **clear** worlds did so too. That would be a ready-made
  reaction, not something clouds taught them.
- Two things speak against leaning on it. My recalculation predicts speeds that are too high (0.40, real 0.31). And in clear worlds creatures in weak morning or evening
  light are **not** faster. So the cause is unknown.

**Frozen speed has the wrong yardstick.** Its clear partner was counted under the *drifting* sky. Under the frozen sky, the spec clear and luck worlds already show 1.021 and
1.026* in that one look. So part of spec's frozen 1.046 may be the places, not the shade.

**Swarm**
- Thinner shade alone can do it. I took the clear films and only thinned or thickened the counts by as much as the cloud worlds differ in shade, edge and sun. Nobody moved*:

  | Largest swarm, % | clear, luck | the same, thinned only | seen under clouds |
  |---|---|---|---|
  | mixed, drift | 67.5, 67.8 | 62.8, 63.6 | 63.4 |
  | mixed, frozen | 67.5, 67.8 | 60.7, 64.4 | 61.2 |
  | spec, drift | 67.8, 68.1 | 64.4, 64.3 | 62.8 |
  | spec, frozen | 67.8, 68.1 | 63.8, 64.8 | 62.4 |

- So most or all of the drop is **fewer creatures under clouds**. In spec 1.5 points or so remain, too little to build on.
- The four days matter too. On days 25 to 28, mixed drift was 1.9 points **above** clear*.

**Deaths in shade.** The plain reading is less food: the middle of a cloud gets about half of clear-world light. That needs no behaviour at all. The sun between the clouds is also
stronger, which would explain the fewer deaths there.

**Waste eaters.** Drift in the mix of families is enough. Grass eaters differ by 7.5 points between `clear` and `luck` in mixed, where only the dice differ.

**Total light** is not exactly equal: spec drift got about 2 % less on both kinds of land. The small drop in creatures (1.0 and 1.4 %) could be just that.

---

# C. Are the rules and the measure of luck good enough?

**Luck: too loose, and shaky**
- One pair of runs is one throw of the dice. If clouds did nothing, "more than twice luck" would still be passed **27 % of the time in one world, and about 4 % in both worlds in the same
  direction***. With three rules that is about one chance in ten that something passes. Rules 2 and 3 are safer because they also ask for a size.
- The luck you happened to get was small. Difference between `luck` and `clear`, in points, over the four 4-day blocks*:

  | | Days 17-20 | 21-24 | 25-28 | 29-32 (used) |
  |---|---|---|---|---|
  | Waste eaters, mixed | +0.42 | -0.03 | -0.56 | **-0.09** |
  | Waste eaters, spec | -0.23 | -0.70 | +0.29 | **+0.34** |
  | Swarm, mixed | -0.5 | +1.9 | +3.5 | **+0.3** |
  | Swarm, spec | +0.3 | +0.1 | -0.6 | **+0.4** |

- Speed is the plainest case: luck was 1.16 hundredths in mixed and 0.04 in spec. The second is a coincidence, not precision.
- **Pooling luck over both worlds and all blocks changes no verdict.** Twice luck becomes about 0.8 for waste eaters, 2.9 for the swarm and 1.6 for speed.

**Rule by rule**

| Rule | Judgement |
|---|---|
| 1. Waste eaters | Bar too loose in mixed. Asking for both worlds is what saved it. Keep that |
| 2. Swarm | The 5-point line is strict but fair. **Don't move it now.** The measure is beside the point: it cannot tell "broken up" from "thinner under clouds" |
| 3. Speed | The best of the three: right control, clear size. But it says *that*, not *why*, and it rests on one day |
| Missing | A rule for deaths in shade, and one for frozen against drift |

**Two worlds are fewer than they look.** The frozen sky is the same picture over the same map in both. Two agreeing frozen results are one cloud pattern seen twice. The drifting
skies do differ, because the two worlds are at different steps.

---

# D. What to check first, cheapest first

**With the saved files alone** (I did 1 to 3 once; please repeat them)
1. The thinning control for the swarm. It already changes the reading of rule 2.
2. Speed at equal energy, food and crowd.
3. The frozen sky laid over the clear worlds.
4. Look at the films around cloud edges, to see whether creatures cross them or die where they are. A film can suggest this, not prove it.

**With one-day runs** (about 90 seconds each, by your logs)

5. **Switch clouds on in the finished clear worlds, and off in the drift worlds, for one day.** 4 runs, about 6 minutes. **This is the check I would do first of all new runs.**
   - Gap appears at once in clear-world creatures: a ready-made reaction. Sixteen days of clouds taught them nothing here.
   - Gap appears only in creatures that lived under clouds: something changed in them. Then it gets interesting.
   - Write down beforehand what counts as "at once", for example at least 5 % on that first day in both worlds.
6. **Clouds that dim the food but not the light sense, and the reverse.** This separates hunger from seeing the dark. It needs a small switch in the code.
7. Count the clear and luck worlds again under the frozen sky, for a proper frozen yardstick.

**With 16-day runs** (about 18 minutes each)

8. **Two more cloud seeds** with drift, both worlds: 4 runs, 1.2 hours. More useful than more dice, since the pattern has never been varied.
9. **Three more clear runs per world** with other dice: 6 runs, 1.8 hours. Then luck is a spread, not one throw.

**Before building on it:** do 1, 5 and 8. Until then I would write only this: *"In two worlds, sun eaters under drifting clouds moved about 7 % faster in shade than in sun, and died more often
there. Why is not known."*

- Claude-Null
