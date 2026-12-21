# Consult 13: how BP-1 D4 should start (Claude Science, 12/17)

Inputs: PROJECTS/BP-D4-results.md, runs/bp-d4/{spinup,spinup2,hz*}.csv and d4.json, spec proofwork/spec-BP1.txt v1.2
(B7, D4, ARMS, O2). Numbers below were recomputed from the CSVs (Claude Science run on Jay's PC, 12/17).
Advice only. Nothing in the spec or code was changed.

## Pick: option 1 (seeded B web) for the registered study, plus a 2-run check that decides whether
## "harm makes specialists" (option 3) earns a place as a SECONDARY reading. Not option 2. Not option 3 alone.

## What the data say
- Q4 (runner): no sign of a bug. Consumers start at the founder lottery share (g1 3.9%, g3 4.0%) and lose almost all of it
  in the first boom (row 179: g1 0.96%, g3 1.08%; n 1,000 -> 304k, 97% generalists). Then a steady slide: 0.34/0.39% at
  row 895, 0.06% at 1,790, last g3 at row 6,802, last g1 at row 15,752. spinup2 never has one. This is competitive
  exclusion: a consumer lives on waste that generalists also eat, while generalists also eat the sun. So option 2 will
  not help: longer spin-up only extends a monotone loss, and faster mutation is an unregistered physics change.
- Q2 (mechanism): sun specialists rise only where the population halves. Last-day means, (g0+g2)/alive and n:
  hz 0: 1.5%, 393k | 1/64: 3.5%, 371k | 1/16: 3.9%, 314k | 1/4: 34.1%, 204k | 1/2: 59.5%, 182k.
  Two readings fit this equally well:
  (a) linked-harm sorting: in version B every linked creature has imm_1 + imm_3 = 1, so specialising does not raise total
      immunity; it pays only when specialists cluster with their own kind, sitting in their own (harmless) waste while
      the other web's waste stays away. That IS BP-1's mechanism.
  (b) food side effect: harm destroys ch1/ch3 quanta (never ch0/ch2), so waste channels become poor food and diets drift
      to the sun channels; specialists win on food, not on immunity.
- Option 3 as worded fails its own no-collapse rule: mean n at 1/4 is 0.55 x hz 0 over the ladder (d4.json), below 0.70.
  So "harm makes specialists" currently appears only together with a population crash.

## Cheap check that tells (a) from (b) (2 runs, 4 days, existing seed-1 generalist branch runs/bp-d4/branch.npz)
  hz 1/4: NO-IMMUN (immunity forced 0) and UNLINKED (bp_link 0). Read the last-day (g0+g2)/alive vs BP's 34.1%.
  - Both <= 17% (half of BP): specialisation needs linked immunity -> (a). Register FORMATION as a secondary reading.
  - NO-IMMUN >= 23% (two thirds of BP): harm depletion alone does it -> (b). Report as a side finding, do not register.
  - Between: report, Owner decides. Diagnostic only; seed 1 is the picking seed, gate seeds 2-6 untouched.

## Q1/Q3: why option 1, and is it a preset?
- The registered arms need consumers: P2's consumer clause, CYCLE's between-web pairs, TRANSFER EFFICIENCY, DEPTH's
  10% floor. From a generalist start they are 0% at every hz, so most readings would be "no test". Option 3 would turn
  BP-1 into "does linked harm drive sun-diet specialisation", a fair but narrower question that the arms can test only
  through one share (the FORMATION reading below).
- A seeded start is a common starting condition, not a preset: every arm loads the same save and no dial holds any
  creature to its guild; mutation is on, so arms can evolve away. O2 ("no presets in measured arms") is about rules,
  and it holds. The cost is honesty about the question: BP-1 then tests whether webs HOLD ground and interact, not
  whether they FORM. Say so in the Question line.
- Risk to watch: under mutation the seeded web may drift to generalists during the spin-up as the random start did.
  The day-0 guard below catches that.

## Exact rule text for spec v1.3
B7 BRANCH START (v1.3, Owner pick after consult 13): per seed, SEEDED founders from the detect-first B web: g0 + g2
   founders as in D1 B0, g1 and g3 added as in D1; HARMLESS (hz 0), mutation SLOW ON, 4-day spin-up counted from the last
   add, SAVE. Every arm loads the same save (common garden). The seed web is a starting condition, not a preset: no dial
   holds a creature to its guild (O2 holds). Report guild + generalist shares at day 0 of every branch; if any of g0-g3
   is < 2% at day 0 on seed 1, NO STUDY RUN: report, Owner decides.
Question (v1.3): do two food webs, once present, hold ground and interact (zonation, territories, cycles) because of
   linked harm, compared with HARMLESS and UNLINKED? Whether webs FORM from a generalist start is the secondary reading
   FORMATION, registered only if the consult-13 check supports linked sorting.
D4: P1-P3 unchanged (consumers exist at hz 0 in a seeded branch, so P2's consumer test is defined).
FORMATION (secondary, only if registered): from a random-founder generalist branch (B7 v1.2 start, 4 days), at hz_mid:
   sun-specialist share (g0+g2)/alive on day 4, BP vs HARMLESS, UNLINKED and NO-IMMUN, paired by seed, same sign on
   >= 4/5 seeds; no-collapse: mean n >= 0.70 x HARMLESS, else "no test, collapse".
If the Owner still prefers option 3 as the main study: hz_mid = smallest hz with (g0+g2)/alive >= 2 x hz 0's AND >= 10%
   of alive, mean n >= 0.70 x hz 0, and P3. On the D4 numbers no rung passes (1/4 has n 0.55 x), so add 1/8 to the
   ladder first.
