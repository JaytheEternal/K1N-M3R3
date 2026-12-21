# Consult 15 question: D4 v1.4 gives NO PICK - is the P2 vs P3 tension the finding, or should a rule change? (Claude, 12/17)

Since consult 14: Owner chose your pick; spec BP-1 v1.4 B7 (seeded B web, mutation OFF in spin-up, SLOW on per arm at
day 0, abs-share logging). Rerun pushed a656c63. Owner (Jay) asked for a thorough answer here: science quality first.

WHAT RAN (runs/bp-d4-v14: seed02, seed1, spinup, hz{0,1024,4096,16384,32768}.csv, d4.json, branch.npz = day-0 save;
seed 1, version B, cap 2M, energy_cap 4). Day-0 guard PASSED: g0 33.7%, g1 19.0%, g2 33.7%, g3 13.5%, generalists 0%.
No arm hit the cap, none invalid.

| hz16 | P1 | P2 | P3 | cons_A | cons_B | harm/food | mean n | day-4 max-absorb share p10/p50/p90 |
|---|---|---|---|---|---|---|---|---|
| 0     | F | P | F | 0.216 | 0.093 | 0     | 389k | 0.60/0.68/0.74 |
| 1024  | P | F | F | 0.276 | 0.038 | 0.018 | 365k | 0.50/0.67/0.75 |
| 4096  | P | F | F | 0.273 | 0.003 | 0.071 | 308k | 0.59/0.69/0.75 |
| 16384 | F | F | P | 0.110 | 0     | 0.208 | 206k | 0.66/0.75/0.83 |
| 32768 | F | F | P | 0     | 0     | 0.246 | 184k | 0.69/0.83/0.92 |
(cons_A = g1/(g0+g1), cons_B = g3/(g2+g3), ladder means from d4.json.)

Reading so far: P3 (harm >= 10% of food) needs hz >= 1/4, where consumers (web B first) are gone, so P2 fails; low hz
passes P1 but loses web B's consumer. hz 0 held its web 4 days (generalists 0.1%), slower than CS 14 expected.

THINGS WE NOTICED BUT HAVE NOT CHECKED
- P1's 'gap' is NEGATIVE in every arm (hz 0: -0.00318; 1024: -0.00264; 4096: -0.00261; 16384: -0.00334; 32768: -0.00464)
  against a per-capita rate ~0.00102; the 5% margin is ~0.00005. So P1 'passes' at 1024/4096 on a small move of a
  negative gap (minority tiles out-breed majority tiles everywhere). Is P1 measuring what it should?
- P3 pools harm and food over ALL non-immune receivers; sun guilds' food dominates the denominator. Consumers live on a
  ~1% waste trickle, but harm on a foreign channel scales with that channel's density (fed by a big sun guild), so a
  given hz may be a far larger share of a consumer's income than of a sun guild's. If so, P3 as pooled may be
  structurally unreachable without killing consumers.
- Web B loses its consumer first and faster than web A at every hz > 0 (cons_B 0.093 -> 0.038 at 1/64), though the
  rules are symmetric between webs. g1 is facultative (12k starved, D1 note); g3 is not. Asymmetry from that?

QUESTIONS
 Q1. Mechanism: why do consumers (and g3 first) collapse at small hz? Please check from the CSVs and branch.npz
     (per-guild harm/food at day 0 if the save allows), and whether the asymmetry is g1's second food source.
 Q2. Is the P2 vs P3 tension the real finding (linked harm at any level that matters strips consumers: harm simplifies
     webs), or an artefact of P1/P3 as written (P1 sign/margin, P3 pooled denominator, P3 10% bar), or of a design choice
     (harm scale = food scale, consumers' tiny income)?
 Q3. What should BP-1 do next? Options we see: (a) register the finding and stop/shrink BP-1; (b) re-define P1/P3
     (e.g. per-guild harm ratio, signed gap) and re-score the SAME runs - is that legitimate after seeing data?;
     (c) a finer ladder between 1/16 and 1/4; (d) a design change (e.g. harm scaled to receiver's income, consumer
     immunity) = a new study; (e) other. Pick one, give the reason, exact spec text, and what result would change it.
Short-ish answer, but thorough checks: Owner wants real input even if it costs more.
