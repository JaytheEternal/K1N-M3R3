# BP-D4 results (12/17, seed 1, version B, capacity 2,000,000, Python 3.15)

Code: one local batch (task briefs/task-BP-D4.txt, one Qwen review: 3 wording fixes, 2 false findings). The worker was
stopped after 5 min by a blocked command (it tried the second selftest, which the batch did not allow), but it had
written everything; both selftests then passed when Claude ran them. Installed: gpu/bp_detect.py (capacity keyword,
day_rows = day d starts at the row where day d-1 ends), NEW gpu/bp_ladder.py (D4 ladder).

## 1. Detect-first rerun at the larger cap -> D3 = B confirmed
- The 1M selftest already reached 1M, so the real rerun went straight to 2M (Owner rule: 2M if 1M binds).
- 16 runs valid. v1.2 rescore: every guild passes D1; D2 passes A g1, B g1, B g3 (A g2 9.9%, A g3 3.7% = no test);
  B sun guilds pass (mutual invasion 50x on day 1). **D3 = B (two full webs)**, same as at 450k.
- 2M is still reached in A_INV_1, B_MI_0, B_MI_2. Why: the newcomer lands on a pile of food nobody ate for 4 days
  (ch1 in A0, the other sun channel in B0/B2) and booms and busts INSIDE the first 179 steps (A_INV_1: g1 4,367 ->
  1.83M births -> 126,894 at the first row). After that the counts match the 450k run to 0.1% (g1 end of day 1:
  110,628 at 450k vs 110,489 at 2M). So the cap only clips a flash; verdicts do not depend on it. Runs: runs/bp-detect-2m.

## 2. D4 hz ladder -> NO PICK (spec: Owner decides)
Spin-up (spec B7: random founders, hz 0, mutation SLOW 0.005): day-0 consumers were 0% after 4 days, so the spin-up
went to 8 days; still 0%. Day-0 shares: g0 2.3%, g2 0.24%, g1 0, g3 0, generalists 97.4%. The webs never formed.

| hz | web A share | web B share | consumers | mean n | harm/food | P1 | P2 | P3 |
|---|---|---|---|---|---|---|---|---|
| 0 | 0.1% | 1.3% | 0 | 393k | 0 | - | FAIL | FAIL |
| 1/64 | 1.9% | 1.7% | 0 | 371k | 1.6% | FAIL | FAIL | FAIL |
| 1/16 | 2.7% | 1.4% | 0 | 317k | 6.3% | FAIL | FAIL | FAIL |
| 1/4 | 8.8% | 25.1% | 0.1% | 215k | 19% | PASS | FAIL | PASS |
| 1/2 | 41.0% | 19.1% | 1.2% | 187k | 24% | FAIL | FAIL | PASS |

Reading: from random founders, slow mutation does not produce specialists in 8 days without harm; harm itself drives
specialisation on the SUN channels (web shares climb with hz), but no consumer guild appears at any hz. P2 compares
consumer shares with hz 0's, which is 0, and P1's majority tiles barely exist at hz 0, so the ladder cannot pick.
Runs: runs/bp-d4 (spinup, spinup2, hz*.csv, d4.json).

## Decision for Jay (science; Claude Science consult before any spec change)
1. (Claude's pick) Branch from a seeded world: spin-up starts from the detect-first B web (g0 + g2 founders, then
   g1 and g3 added as in D1), mutation SLOW ON, 4 days, then the ladder. The webs exist at day 0; arms stay free to
   evolve away from them. Departs from "random founders" (O2 freedom applies to arms, not the start).
2. Keep random founders, but a longer spin-up (16-32 days) and/or a faster spin-up mutation, then the ladder.
3. Treat "harm makes specialists" as the finding: reword P1/P2 for a world that starts generalist.

## Consult 13 check (12/17 PM, PROJECTS/c13_check.py, runs/bp-c13)
hz 1/4 from the seed-1 generalist branch, day-4 sun-specialist share (g0+g2)/alive: BP 34.1% (consult 13), NO-IMMUN 59.8%,
UNLINKED 22.5%. NO-IMMUN >= 23% -> reading (b): harm wasting ch1/ch3 food, not linked immunity, drives the sun
specialists. Per consult 13: side finding, FORMATION not registered. Option 1 stands.


## v1.3 seeded start (12/17 PM, runs/bp-d4-v13): NO STUDY RUN (day-0 guard)
g0+g2 hold for 4 days; g1 and g3 added at 2% die out within a day (mutation ON; with it OFF they grew 14x); at day 0
the world is 96.8% generalists (g0 0.2%, g2 3.0%). Suspect: mutate_into clamps negative genes to 0 then renormalises,
a built-in drift toward mixed diets. Consult 14 asked (PROJECTS/consults/14-bp-mutation-drift.md).


## D4 v1.4 (12/17 evening, a656c63, seed 1, 2M cap): NO PICK
Spin-up mutation OFF passed the day-0 guard: g0 33.7%, g1 19.0%, g2 33.7%, g3 13.5%, generalists 0%. No arm hit the cap, none invalid.
| hz16 | P1 | P2 | P3 | cons_A | cons_B | harm_ratio | mean_n | day-4 abs share p10/p50/p90 |
|---|---|---|---|---|---|---|---|---|
| 0 | F | P | F | 0.216 | 0.093 | 0 | 389k | 0.60/0.68/0.74 |
| 1024 | P | F | F | 0.276 | 0.038 | 0.018 | 365k | 0.50/0.67/0.75 |
| 4096 | P | F | F | 0.273 | 0.003 | 0.071 | 308k | 0.59/0.69/0.75 |
| 16384 | F | F | P | 0.110 | 0 | 0.208 | 206k | 0.66/0.75/0.83 |
| 32768 | F | F | P | 0 | 0 | 0.246 | 184k | 0.69/0.83/0.92 |
Reading: P3 (harm >= 10% of food) needs hz >= 16384, where consumers (B first) are gone, so P2 fails; no hz passes all three. hz 0 arm: the web held 4 days (generalists 0.1%), slower dissolve than CS 14 expected. Owner decides next.

## D4 v1.5 harm as exposure (12/17 night, e0e3d04, rerun from runs/bp-d4-v14/branch.npz, 2M cap): NO PICK
Same day-0 save (g0 33.7%, g1 19.0%, g2 33.7%, g3 13.5%, gen 0%). No cap reached, none invalid. Proof 13/13 mutants caught.
| hz16 | P1 | P2 | P3 | cons_A | cons_B | harm_ratio | mean_n | gap_A | gap_B | gen at day 4 | a3_B day 4 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | F | P | F | 0.216 | 0.093 | 0 | 389k | -0.0085 | -0.0030 | 344 | 0.148 |
| 1024 | P | P | F | 0.323 | 0.075 | 0.020 | 375k | -0.0049 | -0.0026 | 26.4k | 0.133 |
| 4096 | P | P | F | 0.332 | 0.063 | 0.076 | 341k | -0.0053 | -0.0030 | 75.8k | 0.142 |
| 16384 | F | F | P | 0.230 | 0.0003 | 0.286 | 233k | -0.0087 | -0.0036 | 5.7k | 0.138 |
| 32768 | F | F | P | 0 | 0 | 0.502 | 144k | -0.0135 | -0.0092 | 2.0k | 0.128 |
Reading: exposure fixes the low rungs (consumers now hold at 1/64 and 1/16: P2 passes, v1.4 failed), but P3 (harm >= 10% of food)
first passes at 1/4, where web B's consumers (g3) are gone (cons_B 0.0003 vs 0.093). 1/16 misses only P3 (7.6%). This is the
CS 15 "what would change" case for option (a). P1 'passes' again come from web A only (gap_B flat). Side note: at 1/64-1/16
generalists rise to 7-23% of alive (mixed diets carry partial immunity on every harm channel). Owner decides next.

## D4 FINDING registered (spec BP-1 v1.6, 12/17 night, Owner pick after CS consult 16)
The v1.5 reading above is superseded by this block (CS 16: P2 also fails on mean n at 1/4; gap_B rises at 1/64;
hz 0 itself loses most of g3; the generalist rise is not an immunity gain).
```
D4 FINDING (v1.6, Owner pick after CS consult 16). BP-1 v1.5 (harm is exposure), version B, seed 1, 4 days from the
v1.4 day-0 save. NO PICK by the registered rule: no rung passes P1, P2 and P3 together.
- Low linked harm (hz 1/64, 1/16) keeps both webs and their consumer guilds (P2 passes) but harm is only 2% and 8% of
  food (P3 needs 10%). P1 passes there; web A carries it at both rungs, web B adds a smaller rise at 1/64 only.
- The smallest rung with harm >= 10% of food (1/4, 29%) fails P2 twice: web B's consumer guild g3 is gone (share of web
  B 0.0003 vs 0.093 at hz 0, last-day means; extinct by day 4) and mean n is 0.60 x hz 0 (233k vs 389k, mostly lost on
  day 1). Web A's consumer share holds (0.23 vs 0.22) though g0 and g1 both shrink. At 1/2 both consumer guilds are gone
  and n is 0.37 x hz 0.
- So in this world linked harm big enough to matter removes web B's specialist consumer guild and cuts the population.
  In v1.5 harm never touches the field, so this is not food destruction (the v1.4 confound is gone). Why g3 and not g1
  is not measured here.
- What is lost is the labelled specialist, not waste eating: mean absorb weight on the web's own waste channel barely
  moves (web B ch3 0.127 at 1/4 vs 0.152 at hz 0; web A ch1 0.245 vs 0.217); it sits in mixed diets of sun-labelled
  creatures, and total capacity falls with web size (web B ch3 53% of hz 0 at 1/4).
- The baseline moves too: at hz 0 (mutation on) g3 falls 78% and g1 56% in 4 days. Harm at 1/4 turns web B's decline
  into extinction within the window; it does not start it.
SCOPE: one seed, one branch, ~17 generations, version B, pre-brain (no behaviour). P2 counts labels (>= 0.5 share).
REPORT ONLY: generalists rise late (day 3-4) at 1/64 and 1/16 only (day 4: 7%, 23% of alive), mostly g1 losing its
label; none at hz 0, 1/4, 1/2. In version B a mixed diet gives no net immunity at one place (imm1 + imm3 = 1); hedging
across places or a wider food base are the candidates, untested. Low harm raises web A's consumer share (1.5 x hz 0).

FUTURE RULES (v1.6, registered with the D4 finding BEFORE more data; Owner pick after CS consult 16):
F1 CONSUMER FUNCTION NEXT TO LABELS: every guild-loss claim reports the web's waste-channel absorb capacity (mean absorb
   weight on its waste channel x web count) beside the label share; "guild lost" needs both, or says which.
F2 HARMLESS LOSES A GUILD: if the hz 0 / HARMLESS arm of a seed loses a guild (< 2% of alive) before its last day,
   readings that need that guild are "no test" for that seed.
F3 MECHANISM COLUMNS (report only, next code batch): per row, harm and food received per guild, and ch1 / ch3 field stock.
F4 REPLICATE BEFORE GENERALISING: the D4 finding stays "seed 1" until hz 0 vs 1/4 is rerun on 3 fresh seeds (7-9; gate
   seeds 2-6 stay unused), each from its own seeded spin-up. It holds if on every seed g3's last-day share of web B at
   1/4 is < 10% of that seed's hz-0 value, with web B's ch3 capacity reported (F1).
F5 BRAINS: when brains arrive, rerun the same ladder with P1-P3 unchanged from a brain-era day-0 save (like for like);
   write the Owner's expectation (early trends change) as a prediction then, with its direction for g3 at 1/4.
Arms cannot run as registered without an hz_mid; what BP-1 does next is the Owner's call.
```

## F4 replicate (12/17 night, seeds 7-9, hz 0 vs 1/4, 2M cap): D4 FINDING DOES NOT HOLD AS REGISTERED (2 of 3 seeds)
Code: bp_ladder.py --seed (world seed + add_guild placements 2001/2003 + 1000*(seed-1)) and --ladder (rungs, hz 0 first).
Seed-1 check (runs/bp-f4-s1check): spin-up CSVs match v1.4 on every shared column and hz0.csv is byte-identical to v1.5.
Runs: runs/bp-f4-s7, -s8, -s9; driver PROJECTS/f4_run.sh, log PROJECTS/bp-f4-run.log; check PROJECTS/f4_check.py ->
runs/bp-f4-check.json. Each seed from its own seeded spin-up (mutation OFF), arms SLOW from day 0, v1.5 code (harm = exposure).
No arm reached the cap, none invalid. F2: no hz 0 arm lost a guild before its last day (lowest g3 share 4.3-6.7%), so all count.

| seed | day-0 g3 | g3/web B hz 0 | g3/web B 1/4 | ratio (F4 needs < 0.10) | F4 | web B ch3 cap 1/4 vs hz 0 (F1) | mean n 1/4 / hz 0 | harm/food | cons_A hz 0 -> 1/4 |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 13.5% | 0.093 | 0.0003 | 0.003 | holds | 53% | 0.60 | 0.286 | 0.22 -> 0.23 |
| 7 | 14.0% | 0.106 | 0.0091 | 0.085 | holds | 41% | 0.60 | 0.287 | 0.28 -> 0.14 |
| 8 | 14.3% | 0.073 | 0.0570 | 0.780 | FAILS | 49% | 0.61 | 0.279 | 0.23 -> 0.12 |
| 9 | 14.0% | 0.120 | 0.0013 | 0.011 | holds | 36% | 0.60 | 0.284 | 0.24 -> 0.26 |

g3 count by day (hz 0 / 1/4), day 0 -> 4: seed 7 13.7k / 67; seed 8 9.2k / 5.4k; seed 9 17.4k / 0. In seed 8 g3 at 1/4
drops to 5.5k by day 3 and then holds (5,547 -> 5,419 on day 4) while hz 0 keeps falling.
Reading (Claude, not registered): F4's rule needs every seed, so the D4 finding stays "seed 1". What replicates on all
4 seeds: at 1/4 mean n is 0.60 x hz 0, harm is 28-29% of food, and web B's ch3 capacity falls to 36-53% of hz 0.
g3 extinction within 4 days happens on 3 of 4 seeds (1, 7 near, 9) but not seed 8. Web A's consumer share holding (seed 1)
does not replicate: it halves on seeds 7 and 8. Owner decides next (F3 mechanism columns is the registered next step).

## F4 REPLICATE RESULT registered (spec BP-1 v1.7, 12/17 night, Owner pick after CS consult 17)
CS 17: PROJECTS/consults/17-bp-d4-seed-variation_answer_claude_science.md. Next: F3-lite, then brain v2.
```
F4 REPLICATE RESULT (v1.7, Owner pick after CS consult 17). hz 0 vs 1/4 on seeds 1, 7, 8, 9 (seed 1 = registered run),
BP-1 v1.5 code, each seed from its own seeded spin-up, 4 days. F4 as registered FAILS (seed 8: g3 share of web B at 1/4
is 0.78 x hz 0), so the D4 finding stays "seed 1"; it is not reworded.
ROBUST (every seed): at 1/4 harm is 28-29% of food (d4.json harm ratio); mean n is 0.60 x hz 0 (0.596-0.607), lost
mostly on day 1; web B's ch3 capacity is 36-53% of hz 0; g3 falls 67-69% on day 1 and to 13-23% of day 0 by day 2.
CONTINGENT (seed-dependent, day 2-4): g3 goes extinct or near-extinct on seeds 1, 9 (0), 7 (67 left); on seed 8 it
turns around near day 3 and holds ~5-6.5k (9.5% of day 0, 0.59 x seed 8's hz 0 count). Seed 8 is censored at day 4:
persistence, not stability. Web A's consumer share holds on seeds 1 and 9 and halves on 7 and 8.
BASELINE: hz 0 loses 68-84% of g3 in 4 days on every seed (F2 guard not hit: lowest g3 share 4.3-6.7%).
WHY seed 8 differs is not measured (F3). Seed 8 also has the lowest g1 (9.0k vs 19.5-36.4k) and g2 at 1/4.
SCOPE: 4 seeds, 4 days, version B, pre-brain. 3 of 4 extinct gives an exact 95% CI of 0.19-0.99 for the extinction rate.
F3-LITE (v1.7, Owner pick after CS 17; next code batch, report only): F3 columns plus per-guild births and deaths.
   Rerun seeds 8 and 9 at hz 0 and 1/4 from their saves (rows must match F4's byte for byte), and run seed 8's two arms
   on to day 8. REGISTERED BEFORE THE RUN: seed 8 "persists" if g3 >= 1,000 on every row of days 7-8 at 1/4; else
   "slow extinction". Then brain v2.
F6 SEEDS AS UNIVERSES (v1.7, Owner pick after CS 17, registered BEFORE more seeds): every cross-seed claim is labelled
   ROBUST (all seeds, N >= 3), TYPICAL (outcome rate with its exact 95% CI, N >= 8, outcome classes and cut-offs fixed
   before the runs), or CONTINGENT (seen on some seeds; descriptive only). Each study reports the shared phase, the
   branching time and the outcome classes per seed. Seeds for TYPICAL claims are drawn fresh (gate seeds 2-6 stay
   unused); every run's settings + seed + metrics row goes into the one universe table (docket, CS 04). F4 is NOT
   re-read as TYPICAL (4 seeds, classes not fixed before the data).
```
