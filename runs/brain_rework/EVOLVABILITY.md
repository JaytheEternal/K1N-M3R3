# Evolvability test (Claude Science 06 Q3) - offline CPU prototypes, no gpu/ code
Written 12/13 7:34 AM, BEFORE running proofwork/bg_evo.py. Gate batch running; no S / delta seen.

## Designs (CPU prototypes in proofwork/bg_evo.py; "today" must equal CpuBrains.think exactly - asserted)
| id | design |
|---|---|
| today | H64, Step-A settings (noise 0, const 64, shift 10, round 1) |
| tune | today + sense_shift 8 (05 tune; brain_push scales V and L equally, so V/L ignores it) |
| reflex | today + general reflex: out += (x . W_r) >> 8 before the output clip, W_r 64x8 int8, founders uniform -32..32 |
| leak | today + leaky memory: h' = h + ((new - h) >> 2) |
| reflex+leak | both |
| reflex+leak+big | both + big steps at birth: each number also gets a +-32 step with p 1/100 |

## Measures (2,000 founders of seed 1 per design; M on 200 founders x 20 children)
- V = sd across founders of r (24-trial twin test, output units). L = mean |push| (loudness). Score V / L.
- C = median over founders of |mean r| / sd(r over trials).
- M = mean |r_child - r_parent| after ONE birth (today's mutation: p 655/65536, +-4; + big steps where listed), parent and child
  quizzed with IDENTICAL inputs (common random numbers), so M is mutation only, not quiz noise.

## Read rule (Claude Science 06 Q3, adopted as written)
- Pick the design with the largest V / L subject to C >= 2 and M >= 0.3 units per birth.
- A design counts as better only if V / L >= 2x today's.
- If none reaches 2x: the brain design is not the bottleneck; the no-brain world is the place to look for payoff.
- Read-rule break: no design reaches C >= 2 -> report V/L and C for all, no pick; the leak strength (>> 2) becomes the next
  question (not tuned here, to avoid fitting the test).

## Predictions
- Claude-Project: reflex+leak (and +big) is the pick: C median 2-4, V/L ~3x today. reflex alone C ~1-1.5 (the loop still churns
  the outputs through W_out); leak alone C ~0.8; tune V/L ~1.3x, C ~0.7. big steps raise M (~2x) and change nothing else.
- Claude Science: no numbers ("if V/L >= 2x, the reflex weight rises clearly in >= 7/8 seeds" is its study prediction).

## What it changes
- NO-GO at the gate -> the pick (if any) goes into a spec + the reflex on/off study (06 Q6).
- REWORK-CHECK -> the 05 tune runs first anyway (no code); this table says what it buys vs the reflex.
- GO -> this table is filed for later richer behaviours.

## Amendment (12/13 7:35 AM, AFTER a tiny trial run (300 founders, 20 x 5 kids) was seen; read rule NOT changed)
- The trial showed no design near C >= 2, and a likely cause in the MEASURE: each twin trial draws a different true slope, so even
  a perfectly steady reflex gives r values that spread with slope size. C (raw) mixes slope-size spread with churn.
- ADDED, reported next to C, NOT used by the read rule: C_s = consistency of r / s (response per unit of sense; Q1 already
  reported it for today's brain: 0.54). The read rule stays exactly as written above; if it gives NO PICK while C_s says a design
  is steady, that is reported as a possible mis-specified rule for Claude Science and the Owner to judge, not re-read by me.
- Print precision for M raised to 3 decimals (the trial printed identical M for +big and without; weights do differ: checked).

## Result (bg_evo.py, 2000 founders, M on 200 x 20)

| design | V | L | V/L | V/L vs today | C median | M | C_s (added, not in the rule) |
|---|---|---|---|---|---|---|---|
| today | 2.53 | 46.1 | 0.0548 | 1.00x | 0.47 | 0.114 | 0.55 |
| tune | 6.56 | 55.7 | 0.1177 | 2.15x | 0.54 | 0.167 | 0.61 |
| reflex | 2.84 | 46.5 | 0.0611 | 1.12x | 0.49 | 0.121 | 0.56 |
| leak | 0.84 | 11.5 | 0.0733 | 1.34x | 0.55 | 0.063 | 0.41 |
| reflex+leak | 1.73 | 12.7 | 0.1361 | 2.49x | 0.60 | 0.066 | 0.53 |
| reflex+leak+big | 1.73 | 12.7 | 0.1361 | 2.49x | 0.60 | 0.092 | 0.53 |

NO PICK: no design reaches C >= 2 (read-rule break; leak strength is the next question)

## Read (12/13 7:38 AM)
- **By the rule: NO PICK** (read-rule break: no design reaches C >= 2; best C 0.60). C_s agrees (0.41-0.61), so the break is NOT
  the slope-size artefact the amendment worried about: per-step churn is real in every design.
- Also: no design reaches M >= 0.3 (today 0.114, +big 0.092 vs 0.066 without: big steps help M by ~40 %, not 3x).
- tune (2.15x) and reflex+leak (2.49x) pass the V/L bar; reflex alone barely moves V (+-32 reflex ~1.3 units vs output churn ~46);
  leak cuts loudness 4x (46 -> 12) but also V.
- **CORRECTION of my Q1 wording** ("a founder's response is mostly churn, not a stable trait"): wrong as a statement about
  INHERITANCE. With common random inputs one birth moves the 24-trial mean r by only 0.11 units vs a founder spread V of 2.53, so
  the lifetime-mean response IS strongly inherited; churn makes each STEP random, not the trait. The C >= 2 bar may therefore
  ask for the wrong thing (per-step reliability) when selection acts on the lifetime mean. Not re-read by me: question for
  Claude Science + Owner, bundled with the gate result.
- Prediction scored: mine WRONG (I expected reflex+leak C 2-4; got 0.60). The leak-strength question stands, but I will not
  tune it against this test before Claude Science weighs in on the C bar (fitting risk).

## Advice received (12/13 8:51 AM, Claude Science 07)
- C >= 2 was the wrong bar (its own words: "my error"); selection sees the lifetime mean. Corrected bars: V/L >= 2x today's and
  M/V >= ~0.03; optional stability = split-half correlation of lifetime r. Re-read by Claude Science with those bars: tune PASSES
  (2.15x, M 0.167), reflex+leak passes V/L (2.49x, M 0.066), reflex alone fails (scale +-32 >> 8 likely too small).
- If brain work resumes: the 05 tune first (zero code), bundled into the next feature's study; success = mean delta >= ~1.5 and
  > 0 in >= 7/8 seeds.
