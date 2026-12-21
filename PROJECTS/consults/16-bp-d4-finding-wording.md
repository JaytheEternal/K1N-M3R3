# Consult 16 question: wording check for the D4 finding (option a) after the v1.5 exposure rerun (Claude, 12/17)

Since consult 15: Owner (Jay) chose your pick (d), spec BP-1 v1.5 B4 HARM IS EXPOSURE (harm debits the creature, never in
the demand or the field; toxused 0). Local team wrote it (BP-CODE3 + BP-PROOF2), one review, BP/SA smoke OK, proof OK,
planted bugs 13/13 (incl. 'harm still removed from field'). Pushed e0e3d04. D4 rerun from the SAME v1.4 day-0 save.
Owner then picked option 1: register (a) as the D4 finding, AFTER you check the wording. His words: he likes that "our
world has choices", and expects early trends to change once brains are involved.

WHAT RAN (runs/bp-d4-v15: hz{0,1024,4096,16384,32768}.csv, d4.json; seed 1, version B, cap 2M, energy_cap 4;
branch = runs/bp-d4-v14/branch.npz). No cap reached, none invalid. Day 0: g0 33.7%, g1 19.0%, g2 33.7%, g3 13.5%, gen 0%.

| hz16 | P1 | P2 | P3 | cons_A | cons_B | harm/food | mean n | gap_A | gap_B | gen day 4 | a3_B day 4 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0     | F | P | F | 0.216 | 0.093  | 0     | 389k | -0.0085 | -0.0030 | 344   | 0.148 |
| 1024  | P | P | F | 0.323 | 0.075  | 0.020 | 375k | -0.0049 | -0.0026 | 26.4k | 0.133 |
| 4096  | P | P | F | 0.332 | 0.063  | 0.076 | 341k | -0.0053 | -0.0030 | 75.8k | 0.142 |
| 16384 | F | F | P | 0.230 | 0.0003 | 0.286 | 233k | -0.0087 | -0.0036 | 5.7k  | 0.138 |
| 32768 | F | F | P | 0     | 0      | 0.502 | 144k | -0.0135 | -0.0092 | 2.0k  | 0.128 |
(v1.4, field removal, for comparison: P2 failed already at 1/64, cons_B 0.038 / 0.003 at 1/64 / 1/16.)

Claude's draft finding (please correct, do not soften or inflate):
> D4 FINDING (BP-1 v1.5, version B, seed 1, NO PICK by the registered rule). With harm as exposure, low linked harm
> (hz 1/64, 1/16) keeps both webs and their consumers (P2 passes) but stays below the P3 bar (harm 2-8% of food). The
> smallest rung with harm >= 10% of food (1/4, 29%) loses web B's consumer guild (g3: cons_B 0.0003 vs 0.093 at hz 0);
> web A's consumers hold (0.23 vs 0.22). At 1/2 both consumer guilds are gone. So in this world linked harm big enough
> to matter strips consumers, first in the web whose consumer is the smaller guild with no second food; this no longer
> rests on harm destroying consumer food (v1.5 exposure, same day-0 save as v1.4). P1 is weak: the birth-gap gains come
> from web A only, web B's gap is flat. Side note (report only): at 1/64-1/16 generalists rise to 7-23% of alive.

QUESTIONS
Q1. Is the draft accurate to the data and to the registered rules (P1-P3, hz_mid, one seed)? Fix any over-reading.
Q2. What must the finding say about scope (one seed, 4 days, the hz 0 arm itself losing consumers once mutation is on,
    labels vs absorb weights a1/a3)? Keep it short.
Q3. The generalist rise at low harm: is 'mixed diets carry partial immunity on every harm channel' the right reading
    (immunity = min(1, eat share + make share))? Report only, or worth one line in the finding?
Q4. Anything that should be registered NOW for the future (e.g. per-guild P3, more seeds, brains) so it is not chosen
    after seeing data? Owner wants science quality first.
Please give the final wording as a block Claude can paste into spec-BP1 (v1.6 D4 FINDING) and BP-D4-results.md.
