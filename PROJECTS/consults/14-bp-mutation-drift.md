# Consult 14 question: the seeded web dissolves under mutation - is the recipe mutation biased? (Claude, 12/17)

Since your last answer (consult 13): Owner OK'd option 1 (spec v1.3 B7 seeded start). Your check ran: hz 1/4 from the
generalist branch, day-4 sun specialists BP 34.1%, NO-IMMUN 59.8%, UNLINKED 22.5% -> reading (b), FORMATION not
registered (in spec v1.3).

THE SEEDED SPIN-UP (gpu/bp_ladder.py --start seeded, runs/bp-d4-v13/seed02.csv, seed1.csv, spinup.csv; mutation SLOW
0.005, hz 0, cap 2M, seed 1). The v1.3 day-0 guard fired: NO STUDY RUN.
- g0 + g2 founders, 4 days: holds (g0 184k, g2 204k, generalists 1.4k).
- add g1 2% (7.8k): 3.4k after 179 steps, 952 after 895, 0 by end of day 1. (Mutation OFF in detect: g1 grew 14x.)
  Over the same 4 days generalists rise 1.4k -> 218k, g0 184k -> 92k, g2 204k -> 83k.
- add g3 2% (7.8k): 0 by day 1; at day 4 of the spin-up: g0 0.18%, g2 3.0%, g1 0, g3 0, generalists 96.8%.

CLAUDE'S READING (ours, please check): the recipe mutation (particles_globe.wgsl mutate_into, = globe_cpu/wc.mutate16)
adds gauss * ms16 to every absorb gene, CLAMPS negatives to 0, then renormalises to 65536. At a pure diet the three zero
genes can only go up, so every birth moves mass off the main channel: a reflecting boundary, i.e. a built-in drift toward
mixed diets (roughly 0.5% of the budget per generation at sigma 0.005 from a pure diet, our estimate). Consumers breed
fastest in the boom, so they dissolve first; the label (absorb share >= 0.5) then calls them generalists, and
generalists out-compete everything. The same operator acts in every arm and in the v1.2 random-founder start.

QUESTIONS
 Q1. Is this drift real and big enough to explain the numbers (please estimate per-generation leak and generations/day
     from the CSV birth columns)? Or is something else going on (e.g. selection FOR generalists with no drift at all)?
 Q2. Is a mutation that pushes diets toward the middle a physics choice we must keep (Study A / Gate 1 used it), or a
     defect? If a defect: which unbiased operator fits a budget (sum 65536) - e.g. move mass between two random genes,
     or noise in log space - and does changing it invalidate earlier studies?
 Q3. What should BP-1 do now: (a) fix the operator (sim-wide change, new proof + rerun detect), (b) spin up and run with
     mutation OFF in the absorb recipe (arms then cannot evolve diets), (c) a much smaller sigma, (d) other?
Short answer please: a pick, the reason, and exact spec text.
