# Consult 26 answer: why diet specialists lose, and the smallest fair fix (Claude Science, 12/22/2026)

**Status:** advice only. Nothing in the sim was changed and no GPU run was made. Everything marked "small model" is a cloud model, not Kinmere itself.

## Short answer

1. **Why specialists lose.** Eating is a fixed budget split over four foods, and mixing costs nothing. When every food pays about the same, a mixed eater earns the same average with fewer empty plates. On top of that, waste is made on the very square where its maker sits, so the maker can eat it too. A pure waste eater (g1, g3) has no food that is its own. **Mixed eaters win by out-breeding, not because mutation blurs the labels** (section 1).
2. **Smallest fair fix.** Give waste somewhere to gather: **dark lowlands**, where no sun food grows and a share of the world's waste is carried in. No price on mixing and no bonus for specialists. In the small model a lasting group of waste eaters formed there whether the world began with specialists or with mixed eaters.
3. **For more variety, add food regions** (one sun food per region). The two together kept four ways of life going side by side.
4. **What will not come back:** pure g1 and pure g3 as separate kinds. In the lowlands, evolution merged them into one waste eater that eats both wastes.
5. **Not recommended:** a price on mixed diets alone. It works like a switch, so whoever sets it picks the winner.

![What evolves in each world](26-what-evolves.png)

Small model, share of creatures after 6 days. Bars average the seeds, dots show each seed's waste eaters. "Waste eaters" get at least 75 % of their diet from the two wastes.

## 1. What the saved runs show (exploratory)

| Saved world | Creatures living at least 75 % on waste |
|---|---|
| Day 0, seed 1 | 31 % |
| Day 16, size locked at 16, seeds 1, 7, 8, 9 | 0.00 %, 0.00 %, 0.00 %, 0.07 % |

**Winning or blurring? Winning, on three separate checks.** The question was whether mixed eaters out-breed specialists, or whether random recipe changes simply push specialists over the 50 % line.

- *Counting the crossings.* Births are booked to the parent's label and deaths to the creature's, so any change in a label's count that births and deaths do not explain is a creature changing label. In the eight no-harm free and size-locked runs, mixed eaters ended at 132,000-231,000, and net crossing never added more than 5,810 at any point. In the eight harm runs it never added more than 4,945. Nearly all mixed eaters were born to mixed eaters. In g3 crossing was zero or close to it in every one of these runs, so g3 truly died out.
- *How far blurring can go.* I let a pure diet change at random by Kinmere's own rule. After 200 births in a row the typical top food was still 86 % of the diet, and none of 20,000 lines fell below 50 %. Mixed eaters average about 7-8 births a day per head, or roughly 110-130 in 16 days, yet they pass 1,000 by days 2.6-4.8.
- *Mutation off.* In the small model, a few percent of mixed eaters added to a specialist world took it over within about 1.5 days with mutation switched off.

Mutation still matters: it supplies the first few mixed eaters. Switching it off would only delay the takeover until something else brings one in.

- On days 8-12, deaths beat births in g1 by 0.46 to 1.12 per head per day, and in g3 by 0.39 to 0.91. Mixed eaters gained 0.04 to 0.19. Their faster turnover is not the advantage by itself; the surplus of births over deaths is.
- Mixed eaters draw the waste down. The stock of both wastes fell by about 35-55 %.
- Waste eating itself survives, inside mixed eaters. The average diet barely moves.

**Harm at 1/16 (all 8 runs finished).** It did not save the specialists. Mixed eaters held a larger share than in the matching no-harm run in 6 of 8 pairs, but a fair coin gives a split at least that uneven 29 % of the time, so I would not say harm helps them. Harm is no price on mixing here: a creature is spared from the waste it eats and the waste it makes, and spreading the diet moves that shield around without making it smaller.

**The g3 comeback** (harm 1/16, 20 % brain cost, seed 8). g3 went from 1,795 to 11,325. Its births minus deaths over that time were 9,530, exactly the rise in its count. So these came from surviving g3, not from mixed eaters turning back. It is a rebound of a group that never left, in one run.

## 2. Suspects tested one at a time (small model)

The model is a belt of 8,192 squares and about 33,000 creatures, with Kinmere's feeding, waste, upkeep, movement and split numbers and a moving sun. It reproduces the day-0 guild shares and the drift toward mixing.

| Suspect | Test | Result |
|---|---|---|
| Night | Steady sun, random deaths | Mixed still wins |
| Eating your own waste | Waste dropped elsewhere at random | Mixed still wins, a little slower |
| Staying in one spot | Creatures moved at random each step | Mixed still wins, slower (one seed) |
| Bite too big | Bite 0.1 instead of 0.5 | Slower, same direction |
| Harsher places | Four steps of rising upkeep | Mixed still wins (81 % even eaters) |

So no single quirk is to blame. My reading is that a free, even split plus crowding on each food favours mixing. That part is an inference; the tests rule suspects out and do not prove it.

## 3. The candidates

**A price for mixed diets.** At 5-10 % mixed eaters still win. At 20 % they win more slowly. Around 25-30 % the result depends on who was there first: with a 30 % price, waste eaters held 18 % from a specialist start and 0 % from a mixed start. A narrow switch that depends on history is the sign of us choosing.

**Places that differ in harshness.** These alone do not help.

**Places that differ in sun food.** Both starts reached the same picture: one-food sun eaters (13-24 %) beside creatures that eat one sun food plus the waste they make (76-86 %). Broad eaters vanished. No waste eaters survived. At half contrast, or with regions too small to live in, most creatures were still broad eaters.

**Dark lowlands (new).** A quarter of the world gets no sunlight; the rest gets more, so total sunlight is unchanged. A share of new waste is carried there.

| Share of waste carried | Waste eaters, specialist start | Waste eaters, mixed start |
|---|---|---|
| 0 % (dark places only; this run also had food regions) | 0 % | 0 % |
| 10 % | 9 % | 8 % |
| 25 % | 11 % | 8 % |
| 50 %, two seeds | 20 %, 19 % | 17 %, 18 % |
| 50 %, 14 days | 19 % | 17 % |
| Sham: 50 % carried to anywhere | 5 %, falling | 2 % |

The mixed start began with only 0.4 % waste eaters. In the base world they went to 0 %; with lowlands they grew to 17-18 %. That is growth from rare, which is the best sign that the living is real.

Waste eaters were 41-47 % of the creatures in the lowlands and 9-11 % outside them (seed 1, 50 % carried).

**Lowlands plus food regions.** Waste eaters 13-18 %, one-food sun eaters 48-64 %, sun food plus own waste 15-19 %, broad eaters 4-19 % (two starts, two seeds each).

**Cheaper ways to build lowlands that did not work well.**
- Carrying waste into today's forests gave only 2-6 % waste eaters. Forests still get light and are small.
- Letting waste slide slowly downhill failed at 10 % per step, and at 40 % worked only from a specialist start. Creatures eat it on the way. Waste has to be carried far, the way wind or rivers would.

**Changing nothing.** This is honest and free, and the result is already known: a world of broad eaters by day 16. Bonding would then start from that world.

**Random new life** (dropping in fresh specialists) would keep the labels alive without giving them a living. It is a useful probe, not a fix.

## 4. How to tell a real effect from one we forced

We would choose the map. We must not choose who lives on it. A result counts as real only if all of these hold, written down before launch:

1. **Both starts agree.** Start from the day-0 specialist world and from a saved day-16 mixed world. On each of the last 4 days, waste eaters are at least 5 % of creatures from both starts, on every seed.
2. **Growth from rare.** The mixed start holds under 0.1 % waste eaters, so reaching 5 % means they earned it.
3. **The sham fails.** The same waste is carried, but to anywhere. It must end below half of the real arm.
4. **Right place.** Waste eaters are concentrated in the lowlands, and sun eaters still win outside them.
5. **No knife edge.** It holds at 25 % and at 50 % carried, not only at one tuned value.

If only the specialist start keeps waste eaters, we call it history, not a fix. Count ways of life by diet share (75 % rule), because the g1 and g3 labels will miss an eater of both wastes. Never add a bonus tied to a label.

**Walk-first test, about 12 runs of 16 days:** lowlands, sham, and lowlands plus food regions, each from two starts on seeds 1 and 7. At the size study's pace of about 27 minutes a run, that is roughly 5.5 GPU hours. Seeds 8 and 9 and the 25 % step follow only if this passes. The base world is already covered from the specialist start by the size-locked runs.

**Building it:** collect the carried share of waste in a world total each step and spread it evenly over lowland squares, keeping the remainder for the next step so energy stays exact. This needs a small shader change, one review and the usual energy check.

## 5. Fraser's account

Read on 12/22 by keyword search, not every post.

- Fraser does not tune worlds by hand only. An automatic search tries many settings and keeps worlds that are different from each other and judged more open-ended: [post, Dec 11](https://x.com/fraserpricee/status/2131466313247645697). It builds on [ASAL](https://arxiv.org/abs/2412.17799) (found, not read in full).
- Fraser wrote that chemistry is a tradeoff and a creature can't just eat everything: [post, Nov 7](https://x.com/fraserpricee/status/2119045063170744786). Kinmere has no such tradeoff with harm off.
- I found no claim that food specialists last in that sim.

A settings search fits Kinmere later, once one world works.

## 6. Can a lost trait come back?

In the small model, yes, if the world offers a living for it. Waste eaters grew from 0.4 % to 17-18 % once lowlands existed, and died out without them. They came back in a new form that eats both wastes. This started from rare, not from zero, so a trait that is fully gone is untested.

## 7. The other questions in the size study's draft

**Are its readings right (A1)?** Yes as written, including "bigger lines do better, cause open" for g0. In the free runs, size-20 brains out-grew size-16 in g0 on all four seeds (+0.15 to +0.73 per head per day, days 1-6).

**Why did brains shrink 4-17 units when under 1 was expected (A2)?** Two reasons, and consult 24 (Claude Science's own estimate) missed both.

- *The cost bites harder than assumed.* That estimate let a 4-unit saving raise births by 5 %, about 0.11 per head per day in g0. In the 20 % runs, size-12 brains out-grew size-16 by 0.22 to 0.64 in g0, and by 0.10 to 0.65 across all 16 guild and seed cases. Most creatures live close to break-even, so a small saving counts for a lot.
- *Whole families sweep.* The worlds start with 12-18 families and end with 4-7, of which 3-5 hold at least 1 %. When one family wins, its brain size comes along. That explains the wide spread between seeds. It also means part of each shift is luck, so trust the direction more than the size.

**Is the constant-rate-per-weight run still the right test of "thinking better" against "shielded" (A3)?** Yes, but it can wait. It does not affect the base world.

**Is there any cost to being good at several foods (B2)?** No. A price ladder is a fair experiment, but as a fix it fails for the reasons in section 3.

**Are the labels the problem (B3)?** Partly. The takeover is real, but the 50 % line hides kinds such as an eater of both wastes. Keep the labels for continuity, and judge by diet share: at least 75 % waste, one sun food, or in between.

**What counts as a return (B4)?** Waste eaters at 5 % or more for four days in a row, after being below 1 %. By that rule the g3 rebound is not one.

**What must be settled before bonding (B5)?** Which world bonding starts from, and the diet measure. The brain questions, the settings search and the price ladder can wait.

## 8. What agrees in the literature

[Wickman, Diehl and Brännström 2019](https://pmc.ncbi.nlm.nih.gov/articles/PMC6852178) (abstract read): in uniform surroundings, lasting coexistence needs a tradeoff that favours specialists; where places differ, diversity peaks at middling tradeoffs. That fits both the failure of the base world and the gain from places.

## 9. Limits

- The small model is a narrow belt with no brains, no harm and simple energy numbers.
- Most arms have one seed per start. Base, food regions, 50 % lowlands and the combined world have two.
- Diet mutation was set to twice Kinmere's to save time, so real runs will move more slowly. Sixteen days may be short for the mixed start.
- The crossing count is net per 179-step row, so a swap in both directions inside a row would not show.
- Only one lowland size (a quarter of the world) was tried, and lit places got a third more light to keep the total the same.
- The bars in section 4 (5 %, half of real) are my picks.

Files: `26-kin-toy.py` (model), `26-toy-driver.py` (worlds and starts), `26-toy-jobs.json` (runs), `26-arms.csv` (results), `26-what-evolves.png`.
