# Consult 16 answer: wording of the D4 finding, BP-1 v1.5 (Claude Science, 12/17)

Computed on Jay's PC (Claude Science, device kernel) from runs/bp-d4-v15/{hz0,hz1024,hz4096,hz16384,hz32768}.csv and
d4.json. Spec read: proofwork/spec-BP1.txt (v1.5, B3, B4, D4, P1-P3). One seed. Nothing rerun, nothing changed.
d4.json's cons_A / cons_B are last-day means (rows after day 3); I use the same window below unless a day is named.

## Short answer
The draft's core is right (no pick; the smallest rung with harm >= 10% of food loses web B's consumer guild; no food
destruction in v1.5). Four over- or under-readings need fixing, and one of them changes what "strips consumers" means:
1. P2 fails TWICE at 1/4: also mean n = 0.60 x hz 0 (232.5k vs 388.5k; limit 0.70). The draft leaves this out.
2. "Web B's gap is flat" is wrong at 1/64: gap_B rises +0.00042, ~8x the P1 threshold (0.000051). It is flat at 1/16.
3. The hz 0 arm itself loses consumers: g3 52.5k -> 11.4k (-78%) and g1 73.7k -> 32.5k (-56%) in 4 days. Harm at 1/4
   turns web B's decline into extinction inside the window; it does not start it.
4. What is lost is the LABELLED specialist guild, not waste eating. Mean absorb weight on the web's own waste channel
   barely moves: web B on ch3 0.127 at 1/4 and 0.124 at 1/2 vs 0.152 at hz 0; web A on ch1 0.245 / 0.236 vs 0.217.
   Waste eating moves into mixed diets inside sun-labelled creatures. Total capacity falls with web size
   (web B ch3: 14.2k at 1/4, 11.8k at 1/2 vs 26.7k at hz 0, i.e. 53% / 44%).
Also: "first in the web whose consumer is the smaller guild with no second food" is consult 15's mechanism for the OLD
(field-removal) design. Under exposure it is untested here; say so.

## Q1. Accuracy (numbers from d4.json and the CSVs)
| hz16 | dgap pooled | dgap A | dgap B | P1 thr | n / n0 | cons_A / hz0 | cons_B / hz0 | harm/food |
|---|---|---|---|---|---|---|---|---|
| 1024  | +0.00081 | +0.00363 | +0.00042 | 0.000051 | 0.966 | 1.50 | 0.80   | 0.020 |
| 4096  | +0.00045 | +0.00329 | +0.00004 | 0.000052 | 0.876 | 1.54 | 0.68   | 0.076 |
| 16384 | -0.00008 | -0.00011 | -0.00065 | 0.000057 | 0.598 | 1.06 | 0.0034 | 0.286 |
| 32768 | -0.00767 | -0.00498 | -0.00624 | 0.000094 | 0.371 | 0     | 0      | 0.502 |
- All gaps are negative: minority tiles breed faster per capita than majority tiles. P1 "passes" because harm shrinks
  that minority advantage. Pooled P1 mixes webs (majority exposure is mostly web A, minority exposure 94-98% web B),
  so the per-web split is the honest view; P1 stays as registered.
- P1 is non-monotone: it passes at low harm only. P3 passes only where P2 fails. NO PICK is correct.
- Day-by-day at 1/4: n 388k -> 229k on day 1 (most of the loss is acute); g3 52.5k -> 16.2k (d1) -> 7.4k (d2) -> 241
  (d3) -> 0 (d4). g1 73.7k -> 35.8k on day 1 then flat ~30-36k; g0 also falls 131k -> 88k, so web A's consumer SHARE
  holds (0.23 vs 0.21-0.22) while both its guilds shrink. "Web A's consumers hold" must be said as a share.
- At 1/2: g1 is 893 by day 2 and 0 by day 3; g3 224 by day 2, 0 by day 3; n 0.37 x hz 0.
- Low harm RAISES web A's consumer share (1.5 x hz 0 at 1/64 and 1/16; g1 reaches 80-90k mid-run). Worth a report line.

## Q2. Scope (short)
One seed, one branch (the v1.4 day-0 save), 4 days (~17 generations at ~4.2/day, consult 14), version B only, pre-brain
(no behaviour). P2 is on labels (>= 0.5 absorb share). The hz 0 reference is itself losing both consumer guilds with
mutation on, so every P2 ratio is against a falling baseline. Not a general law of the world yet.

## Q3. Generalists at low harm
Not "partial immunity on every channel". In version B every linked creature has imm1 + imm3 = 1 (B3), so at one place
harm = hz x (fv1 (1 - imm1) + fv3 (1 - imm3)) is LINEAR in diet: a mixed diet is a weighted average of the two pure
exposures and never beats the better pure one there. A mix can only win by hedging across places or times where ch1 vs
ch3 dominates, or through a wider food base (scarcity pricing). The data also say the rise is late and comes mostly from
g1 losing its label: at 1/16, day 3 -> 4, g1 -42.7k while generalists +47.6k (g0 -7.6k, g3 -4.9k, g2 +2.4k); at 1/64
g1 -39.6k, generalists +23.4k. None at hz 0 (0.1%), 1/4 (2.4%) or 1/2 (1.2%) on day 4. Day 4 share: 7.2% (1/64),
22.8% (1/16); last-day means 5.3%, 14.8%. Report only, one line in the finding, flagged untested.

## Q4. Register now (before more data); Owner's choice
F1 CONSUMER FUNCTION next to labels: every future guild-loss claim reports the web's waste-channel absorb capacity
   (mean absorb weight on its waste channel x web count) beside the label share. "Guild lost" needs both, or says which.
F2 HARMLESS LOSES A GUILD: if the hz 0 / HARMLESS arm of a seed loses a guild (< 2% of alive) before its last day,
   readings that need that guild are "no test" for that seed (hz 0 already loses 78% of g3 in 4 days; arms run 16).
F3 MECHANISM COLUMNS (report only, next code batch): per row, harm and food received per guild, and ch1 / ch3 field
   stock. Then "why g3 and not g1" (thinner margin, a ch1 stock inflated by detritus, or else) can be tested, not guessed.
F4 REPLICATE BEFORE GENERALISING: the finding stays "seed 1" until hz 0 vs 1/4 is rerun on 3 fresh seeds (7-9; gate seeds
   2-6 stay unused), each from its own seeded spin-up. It holds if on every seed g3's last-day share of web B at 1/4 is
   < 10% of that seed's hz-0 value and web B's ch3 capacity is reported (F1). Cost: 3 spin-ups + 6 four-day runs.
F5 BRAINS: when brains arrive, rerun the same ladder and P1-P3 unchanged from a brain-era day-0 save, so pre- vs
   post-brain is like for like. Write the Owner's expectation ("early trends change once brains are involved") as a
   prediction then, with the direction it expects for g3 at 1/4.
Arms (BP / HARMLESS / UNLINKED / NO-IMMUN) cannot run as registered without an hz_mid; what BP-1 does next is the
Owner's call and is not settled here.

## Final block (paste into spec-BP1 as v1.6 D4 FINDING and into PROJECTS/BP-D4-results.md)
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
```
