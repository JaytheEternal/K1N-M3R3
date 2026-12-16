Since your last answer: (25, Gate 1 minimum) the Gate 1 gate ran on seeds 2-4 and PASSED (P1 41.5 vs ref 38; kmid beats k0 and
scrambled on every seed; runs/g1/gate/gate1_report.txt). A 2-day, 4-panel capture (snapshots/g1-capture/families.mp4) shows the
family cycle at k 1024 and k 4096: B share rises to ~0.86-0.91, falls back, and rises again; A-lovers hold out at the edges of
the populated band. The next step is POISON (Study B in the docket). Following our standing rule (measure that a test can detect
what it looks for, in OUR world, before writing code), we ran a read-only detect-check. No world code was changed. This consult
asks about the poison DESIGN given those numbers. Notes + the Owner's prediction and hypothesis (both written before the runs):
proofwork/detect-poison.txt. Probe: proofwork/poison_probe.py.

HOW THE ECONOMY WORKS TODAY (read from gpu/particles_globe.wgsl): 4 channels: ch0 food (sunlight), ch1 remains of the dead, ch2 A
trail, ch3 B trail. Each step every creature leaks write_frac = 1% of its energy into its family trail; trails decay at 0.1% per
step. Absorb weights (preset 1): ch0 61440/65536, ch2 and ch3 2048/65536 each, absorb rate 0.5. All absorbed energy is a gain.

RESULT 1, forces OFF (k 0, preset 1 A+B, seed 2, 30-day spin-up, half a day, 12 samples, ~340 000 alive). Quanta per creature-step:
  soak-up: food 16 300 | own trail ~7 000 | OTHER trail ~6 400 (A) / ~6 500 (B) | remains 0   -> ~29 700
  spend:   cost of living ~15 950 | trail leak ~13 540                                 -> ~29 500   left over: ~ +200
  OTHER trail = 39-40% of food intake, ~40% of cost of living (p90 creature ~58%, most exposed ~80%).
  ~99% of what creatures leak into trails comes back to creatures (trails = a second energy loop through the ground).
  Noise floor: k0 births over 2 days, seeds 2-4 = 2 552 453 / 2 595 884 / 2 590 363 (sd/mean 0.92%).
  Owner's prediction before the run: "far too small/weak to matter". It was the opposite.

RESULT 2, forces ON at the gate dose (k 1024, same world and seed, 2 days, 48 samples; the Owner's hypothesis before the run:
"with chemistry on, poison's effect diminishes as A stays with A and B with B; it matters mainly when the families switch who
dominates"):
  t      B share | A-lovers: food  own   OTHER   | B-lovers: food  own    OTHER
  537    0.53    |          15 802 7 527  7 114  |          15 035  7 629  6 237
  2148   0.72    |          15 270 3 438  7 623  |          16 656 10 565  2 983
  3759   0.88    |          16 746 2 152 10 809  |          16 061 12 322  1 469
  5907   0.60    |          15 728 5 540  7 521  |          16 158  7 940  5 074
  8592   0.79    |          16 888 3 574  9 794  |          15 494 10 401  2 536
  Whole-run means: A OTHER = 54% of food (p90 creature 83% of cost of living); B OTHER = 22%.
  Our reading: exposure follows WHO IS THE MAJORITY. The majority is shielded while it dominates (B ~9% of food at its peak)
  and exposed again during the swing back (the Owner's point). The minority lives in a sea of the majority's trail and is
  MORE exposed than with forces off (~65% of food at B's peak).

WHAT THIS MEANS FOR POISON (our reading; disagree if you see it differently): full-strength poison (absorbing the other trail
destroys what it gives today) swings a sensitive creature by ~6 400-10 800 per step against a ~+200 growth margin: a death
sentence, not a pressure. Detectable many times over; the risk is the OPPOSITE of Gate 1's (too strong, not too weak). Your
earlier design rules stand: making poison costs the maker (the 1% leak already does); destroyed energy is a counted ledger term.

QUESTIONS (keep to what the poison spec needs)
Q1. STRENGTH. How should poison strength be set so it is a pressure, not an instant wipe-out? Claude's leaning (the Owner has not
    decided): a world dial = the share of an absorbed poisonous quantum that is destroyed instead of credited (e.g. 1/64 .. 1),
    titrated like Gate 1 (pick the strength by a rule written before the runs). Is a dial the right shape, and what should the
    titration's pick rule measure (births of the sensitive family vs the 0.92% noise floor? survival to day 2?)
Q2. FORCES OFF OR ON for the first poison study? The docket says off (poison the only new thing). Forces off = everyone ~40%
    exposed, mixed; forces on = exposure driven by majority/minority, which looks like the interesting dynamics. Which is the
    right FIRST study, and why?
Q3. Anything in these numbers that argues against our reading (e.g. the +200 margin is an average over a population near
    capacity, so it may understate what a typical healthy creature can absorb)?

Reply in the usual file.
