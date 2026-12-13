# Land-rush trait check (Claude Science 05 Q2) - CPU only, from logged data

Written 12/13 6:48 AM, BEFORE running proofwork/bg_landrush.py.

## Question
In the 10,000-founder gate, one family takes ~20 % of the world by day 0.25, and in 4/8 seeds the SAME founder leads at day 1 in
both arms. What decides which founder wins the land rush?

## Method
- For each of the 16 runs: per founder, y = log(count + 1) at day 0.25 (counts row 1) and day 1 (row 4).
- Traits, rebuilt from the seed (founder positions and chemistry come from gc.make_initial_parts, which the GPU uploads
  as-is, globe_gpu.py:386; brains from CpuBrains.randomize, already asserted equal to the GPU's):
  - light0: sunlight on the start square at t = 0;
  - light_q: mean sunlight on the start square over the first quarter day (22 samples);
  - sun_angle: angle from the lit centre at t = 0 (degrees);
  - a0 / w0: share of channel 0 in the absorb / w recipe (a = what it eats, per spec);
  - loud: mean |push| (Step-A settings, sense on);
  - split: share of think steps with out[2] > 0 (ready to split);
  - r_f: founder response (founders_s<seed>.npy).
- Spearman rho (average ranks) per run, then the mean over 8 seeds per arm, and how many seeds share the sign.
- Top-10 founders by day-1 count: their mean trait vs all founders.
- Hitchhiking check: Spearman of r_f with loud and split over all founders (explains a negative SCR S if nonzero).

## Predictions
- Claude Science: starting light and a0 dominate.
- Claude-Project: same, with light_q > light0 (the sun moves west, so a square just east of the terminator at t = 0 gets the
  whole morning). I also predict split matters (a founder that splits often doubles faster), likely as much as a0.

## Read rule (fixed before running)
- A trait "matters" if its mean rho at day 0.25 is >= 0.10 in absolute value with the same sign in >= 7/8 seeds in BOTH arms.
- "Birthplace/chemistry dominate" if the largest |rho| belongs to light0, light_q, sun_angle, a0 or w0.
- "Brain traits matter" if loud or split matters by the rule above.

## What each outcome changes (experiment rule 1)
- Birthplace/chemistry dominate, brain traits don't matter: the full-start gate (runs/brain_gate_full) runs as planned.
- Brain traits (loud or split) matter: the full-start gate's read ALSO reports S with r_f residualised on loud/split
  (hitchhiking control), because those traits would then compete with r_f in steady state too.
- If the read rule breaks (e.g. a trait matters in one arm only): report it plainly and treat it as "matters" for the
  hitchhiking control (the conservative choice).

## Results (bg_landrush.py, 8 seeds)

| trait | day | S1 mean rho | S1 same sign | SCR mean rho | SCR same sign | matters (rule) |
|---|---|---|---|---|---|---|
| light0 | 0.25 | +0.248 | 8/8 | +0.249 | 8/8 | YES |
| light0 | 1.00 | +0.095 | 8/8 | +0.098 | 8/8 | no |
| light_q | 0.25 | +0.201 | 8/8 | +0.206 | 8/8 | YES |
| light_q | 1.00 | +0.082 | 8/8 | +0.084 | 8/8 | no |
| sun_angle | 0.25 | -0.236 | 8/8 | -0.237 | 8/8 | YES |
| sun_angle | 1.00 | -0.090 | 8/8 | -0.092 | 8/8 | no |
| a0 | 0.25 | +0.141 | 8/8 | +0.139 | 8/8 | YES |
| a0 | 1.00 | +0.079 | 8/8 | +0.081 | 8/8 | no |
| w0 | 0.25 | +0.001 | 5/8 | -0.001 | 4/8 | no |
| w0 | 1.00 | -0.000 | 3/8 | -0.001 | 6/8 | no |
| loud | 0.25 | -0.084 | 8/8 | -0.089 | 8/8 | no |
| loud | 1.00 | -0.036 | 8/8 | -0.038 | 8/8 | no |
| split | 0.25 | +0.010 | 6/8 | +0.009 | 6/8 | no |
| split | 1.00 | +0.005 | 5/8 | +0.005 | 6/8 | no |
| r_f | 0.25 | +0.014 | 8/8 | +0.005 | 6/8 | no |
| r_f | 1.00 | +0.006 | 7/8 | -0.001 | 4/8 | no |

Top-10 founders by day-1 count (both arms pooled) vs all founders:

| trait | top-10 mean | all mean |
|---|---|---|
| light0 | 1.598e+05 | 6.436e+04 |
| light_q | 1.397e+05 | 6.408e+04 |
| sun_angle | 48.1 | 89.83 |
| a0 | 0.4562 | 0.249 |
| w0 | 0.2334 | 0.2494 |
| loud | 41.52 | 46.22 |
| split | 0.5059 | 0.497 |
| r_f | -0.1859 | -0.01295 |

Hitchhiking: Spearman over all founders, mean of seeds: r_f vs loud -0.001, r_f vs split -0.004

Largest |rho| at day 0.25 (arms pooled): light0 (0.249). Traits that matter by the rule: light0, light_q, sun_angle, a0

## Read (12/13 6:53 AM, rules applied as written)
- **Birthplace and chemistry dominate.** light0 leads (rho +0.25, 8/8 seeds, both arms); sun_angle -0.24, light_q +0.20,
  a0 +0.14, all 8/8 in both arms. The top-10 founders start with 2.5x the light, ~42 degrees closer to the lit centre,
  and an eat recipe 1.8x richer in channel 0. Claude Science's prediction holds.
- **Brain traits don't matter by the rule.** loud is consistent (-0.084 / -0.089, 8/8 in both arms: quieter founders do
  slightly better, likely the speed^2 movement cost) but below the 0.10 bar. split and r_f ~0.
- **My predictions were both wrong:** light0 beats light_q (the t=0 square matters more than the whole morning), and split
  share does nothing.
- **Hitchhiking:** r_f is uncorrelated with loud (-0.001) and split (-0.004), so these two do NOT explain the negative SCR S.
  That stays open (the r_f of winners is just the luck of 1-in-10,000 lotteries).
- **Effect fades by day 1** (all |rho| <= 0.10): the land rush picks the early leaders, then local competition reshuffles.
- **Outcome per the pre-written plan:** the full-start gate runs as planned. Because loud is consistent (just under the bar),
  its RESULT will also report a loudness-residualised S as a DESCRIPTIVE extra (not gating).
