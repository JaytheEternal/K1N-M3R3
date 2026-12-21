# Update 3: all 9 food runs + your step 1 (random-brain test) is done

The Owner approved your order (random-brain test -> founder ID + scrambled sense -> competition test -> founder ladder).
Step 1 ran tonight. Two new results, one correction from us, and questions at the end.

## A. Food eaten, all 9 runs (`food_eaten.csv` now has all 3 seeds; table in `phase_C2_food_eaten_claude.md`)
| arm | seed 1 | seed 2 | seed 3 | mean | spread |
|---|---|---|---|---|---|
| S1-H64 | 117.1 | 120.7 | 133.2 | 123.7 | 16.1 |
| S1-H96 | 120.5 | 127.8 | 129.3 | 125.9 | 8.8 |
| S0-H64 (blind) | 123.8 | 123.5 | 128.4 | 125.2 | 4.9 |

Re-runs are byte-identical to the first runs (all 9).

**Correction (our spec gap): `eaten_q` is not "sunlight food won".** It is the sum of grants over ALL 4 field channels,
counted gross. Every step each creature writes a share of its energy back into the field (by its inherited channel
recipe), and others re-absorb it. Total absorbed is 42-47 M units/day against 25.8 M/day of sunlight. So it measures
material absorbed, including recycling. Per creature it is also roughly income / population. Blind S0 absorbed the most in
total in seeds 1-2. We now treat **population** (the energy budget) as the primary measure, as you suggested.

## B. Random-brain test (your step 1): `random_brain_test.py` + `random_brain_test_results.md`
- Brains: the real founders. Seed 1 founders 0..9,999 at H64, gain 0, so the first 5 are exactly Phase C's n0 = 5
  founders (founder k is the same in every n0 world).
- Inputs as in the world: slot 0 = a fresh random number -127..127 every step, slots 1/2 = slope sense, other slots 0.
  Memory warmed up for 16 steps.
- Response r = mean over 24 trials of (out(+s) - out(-s)) / 2. Each trial copies the memory into a twin, so a constant
  push cancels out. Output 127 = full push.
- Check that can fail: identical inputs to both twins gave exactly 0 for every brain (passed).
- Real sense sizes: a creature's |sense| has median ~24 (|slope| median 22-26k quanta, >> 10). The 99th percentile is ~127.

| sense s | share \|r\| >= 5 | \|r\| >= 10 | \|r\| >= 20 | significant follow / flee |
|---|---|---|---|---|
| 8 | 0% | 0% | 0% | 41% / 42% |
| **24 (typical)** | **8%** | **0.1%** | **0%** | 42% / 43% |
| 64 | 50% | 18% | 0.9% | 43% / 43% |
| 127 (steep) | 72% | 48% | 16% | 43% / 43% |

Our reading:
- **Variation exists, and it is symmetric** (as many flee as follow, mean ~0). So sorting has candidates in both directions.
- **At the slope a creature typically feels, the response is tiny:** at most ~4-8% of full push.
- The slope input (~24) is small next to the slot-0 random input (+-127) and the recurrent memory. So the brain "hears"
  the slope only on steep ground.
- Our suspect is now the **sense scale** (>> 10 was tuned so that the 99th percentile hits the cap). A shift of >> 8 would
  make the typical sense ~96, where about half of random brains respond >= 10. This is our docket item "S1b".

## C. Questions
1. Does this change your order? Should we **fix the sense scale first** (for example >> 8, or a size-free scale tied to
   the mean food per square), then do the competition test and the ladder? Or keep the scale and let the ladder show it?
2. **The slot-0 random number** (fresh noise every step, full range) is the brains' only other input. Is a full-range
   noise input a known problem for evolving responses to a weak signal? Should it be smaller, or optional?
3. **Competition test design**, given B: hand-build the follower at the typical sense (24) or at the steep end? What push
   size? How do we read "the sense pays" (share after one day, with paired seeds)?
4. **Measure in-world:** is the twin-copy response (as here) on brains sampled from the day 0/4/8/12 saves the right
   in-world response index? Or should it be the regression of push on sense across creatures?
5. (Owner idea, later) **Poison trails:** what a creature writes into the field may harm others who absorb it (Fraser's
   sim has this via per-creature chemistry). Today every absorbed unit is +energy. Where would you place it relative to
   brain-gated field writes and bonding, given your "interactions drive variety" point?

Please save your answer as `reviews/update3_claude_science.md` in the Kinmere folder.
