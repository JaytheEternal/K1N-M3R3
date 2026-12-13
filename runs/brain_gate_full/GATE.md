# FULL-START BRAIN GATE: written 12/13 6:59 AM, BEFORE any run
Sources:
- Owner OK 12/13 ~6:50 AM (order: land-rush check, colour-by-family, this gate while the Owner plays; then Owner OK 12/13
  ~7:00 AM to launch this gate first and spec colour-by-family during it).
- Claude Science 05 Q3 (reviews/05-brain-gate-results_answer_claude_science.md).
- Land-rush check (runs/brain_gate/LANDRUSH.md): with 10,000 founders, the early winner is decided by starting light and
  eat recipe (rho ~0.25 / 0.14, 8/8 seeds, both arms), not by the brain.
- Experiment rules 1-3 apply.

## Question
Same question as runs/brain_gate/GATE.md: can evolving brains with the S1 food-slope sense be SELECTED toward following food?
The one difference: the world starts FULL (n0 = 300,000 founders, one creature each), so there is no land rush. Placement
luck is spread over 300k founders, and selection must work through steady local competition.

## Fixed settings (identical to the first gate except n0)
- N128 F4 sun 6000 capacity 450,000, **n0 300,000**, H64, brain_gain 0, taxis 0 (ignored with brains anyway: brains replace
  the smell pull, spec v0.5 D4).
- Step-A pick: brain_noise 0, brain_const 64, sense_shift 10, brain_round 1.
- Arms: S1 (brain_senses 1) vs SCR (brain_senses 2, sign scrambled per creature, per step, per axis).
- 8 paired seeds (1-8), 4 days, a sample every quarter day.

## Measures (same definitions as the first gate)
- Founder response r_f: the same CPU twin test (bg_common.responses, 24 trials, 16 warm steps, felt-slope sample).
- S1 mean response = sum_f share_f(day 4) * r_f in arm S1.
- delta = S_S1(4) - S_SCR(4) per seed. Both arms have the same founders, so the mean_f(r_f) term cancels:
  delta = sum share_S1 * r_f - sum share_SCR * r_f.
- S itself (for the report) = sum share * r_f - mean_f(r_f), with mean_f estimated from a random sample of 20,000 founders.
- **Change in HOW r_f is computed (CPU cost, not definition):** the GPU runs log family counts only. After the runs, the CPU
  quizzes ONLY the founders whose family is alive at day 4 in either arm (those are the only ones with share > 0 at
  day 4), plus the 20,000-founder sample. The same founder gets the same r_f in both arms. Founder brains are rebuilt on
  the CPU from the seed; each run asserts GPU == CPU brains on 2,000 random founder slots spread over all 300k.
- Drift check: 2,000 living brains at day 4, twin-tested directly, vs their founders' r_f (signed mean).
- Supporting (not gate criteria): chemotactic index, mean speed, population, families alive, and (DESCRIPTIVE extra,
  promised in LANDRUSH.md) S with r_f residualised on loudness.

## Rule 1 - the decision each result leads to (thresholds identical to the first gate)
| result (8 paired seeds, day 4) | next brain work |
|---|---|
| GO: delta > 0 in >= 7/8 seeds AND S1 mean response >= +1.5 units | brains can use the sense; the land rush was the obstacle. Brain studies start full; no rework. More sim building. |
| REWORK-CHECK: delta > 0 in >= 7/8, S1 mean < +1.5 | selection works but the response is weak: the small rework (Claude Science 05: sense_shift 8, accept saturation, maybe brain_push 0.15) tested with this same full-start gate |
| BORDERLINE: delta > 0 in exactly 6/8 | 4 more paired seeds, re-read at 12 (8-9/12 -> REWORK-CHECK) |
| NO-GO: delta > 0 in <= 5/8 | the brain itself is the problem: brain rework (design choice for the Owner; his prediction below) |
Brain-free work (patches / moving sources, then poison) and colour-by-family + overflow guard go ahead in every row.

## Predictions (written before running)
- **Claude-Project:** REWORK-CHECK. Without the land-rush lottery, delta should be positive in 7-8/8 seeds (the first
  gate already leaned positive, mean +0.49, buried in lottery noise). But the S1 mean response will stay small, about
  +0.3 to +1.0 units: Step A showed only ~22 % of founders respond >= 3 units, and 4 days is short for steady competition.
- **Claude Science (05):** no number given; framing: GO means the land rush was the obstacle, NO-GO means the brain.
- **Owner (12/13 ~6:50 AM, verbatim):** "If our brains really can learn to follow food - more sim building of course. If
  not, we rework our little guys brains. I imagine we would need to be trading more sim speed for beefier/higher quality
  brains for the little fellas, but thats an incredibly early prediction."

## Read rule breaks
- Same as the first gate: one family > 50 % by day 1 (count the seed only if the top founder differs between arms);
  signed drift beyond +-0.5 units in S1 (gate on the direct day-4 sample instead); a run dies out or ledger error != 0
  (rerun once with the next seed number).
- GPU != CPU founder brains on the 2,000-slot check: the run stops (assert); no result is read until it is fixed.
- The quiz set is huge (> 150,000 founders per seed): costs time, not validity; run it anyway, overnight if needed.

## Cost (rule 2)
- GPU: 16 runs, about 5-8 min each at a full world (to be confirmed by the smoke run). One evening slot at most.
- CPU: the founder quiz after the GPU runs, one core.
- Within the cap (one overnight GPU slot).

## Smoke fact (12/13 7:01 AM, BEFORE any gate run; a fact, not a rule change)
- Smoke (S1 seed 1, a quarter day, output in TEMP): 300,000 founders -> 316,083 alive but only **6,944 families** at day 0.25;
  top family 6.5 % (first gate: ~20 %). So a full start still has a big early die-off (most founders leave no family
  within a quarter day, likely the dark side / bad recipes, per LANDRUSH.md). The lottery is ~30x wider, not gone.
- Consequence for the read: none of the thresholds change. The quiz set (families alive at day 4) will be small (thousands),
  so the CPU quiz is minutes. Run time: ~24 s per quarter day -> ~6-7 min per run, ~1h50 for 16 runs.
- GPU == CPU founder check passed on 2,000 slots; ledger error 0; drift picks all belong to living families.

## Analyzer notes (12/13 7:04 AM, batch running, no S / delta seen)
- proofwork/bgf_founders.py (quiz, one core, ~1 min/seed on the smoke) + proofwork/bgf_analyze.py (RESULT.md).
- Rule A applied automatically: a seed with one family > 50 % at day 1 (either arm) AND the same top founder in both arms is
  not counted.
- Rule B, clarified (the first gate's wording did not say per seed or all): if ANY counted seed has |signed S1 drift| > 0.5,
  ALL counted seeds are gated on the direct day-4 sample, so every seed is read on the same basis. Both bases are reported.
- Analyzer checks (planted, all caught): identical arms -> delta exactly 0; shuffled SCR counts -> delta != 0; a living family
  missing from the quiz -> the analyzer stops.

## Rule gap filled (12/13 8:21 AM, AFTER the 8-seed read-out was seen; flagged as such)
- The 8-seed read gave INCOMPLETE: rule A dropped seeds 3 and 8 (one founder > 50 % at day 1, same in both arms), leaving 6 counted.
  GATE.md (and the first gate's) said what to do for die-outs / ledger errors (rerun with the next seed number) but NOT for rule-A drops.
- Filled the same way as die-outs: dropped seeds are replaced by the next seed numbers (9, 10, ...) until 8 seeds are counted, at
  most 4 extra seeds (to 12). Thresholds unchanged. Same analyzer, same rules A and B over all seeds.
- Why this does not tilt the result: the replacement rule was chosen before seeds 9+ exist, and it is the existing die-out rule
  extended. Already fixed by arithmetic: GO is out of reach (the 6 counted seeds average +0.62; two more would need ~+4.2 each).
  The open question is only REWORK-CHECK (both new seeds positive) / BORDERLINE (one) / NO-GO (none).
- 12/13 8:40 AM: seeds 9 and 10 were BOTH dropped by rule A too (4 of 10 seeds dropped; RESULT-10seeds.md). Seeds 11-12 run next (the cap).
  Written before they exist: if fewer than 8 seeds are counted after seed 12, the verdict STAYS INCOMPLETE; no new verdict rule
  is invented by Claude-Project. The read then goes to the Owner + Claude Science with a DESCRIPTIVE all-seeds view (rule A off),
  clearly labelled as not the gate.

## Advice received (12/13 8:51 AM, Claude Science 07; advice, not an Owner decision)
- Stop here: let seeds 11-12 finish, append, no further reads. Verdict in words: "Brains feel the slope weakly and selection favours it
  slightly, but far too little to build behaviour on." (combined two gates ~p 0.01-0.02; ~+0.4 units = ~1/7 of the built-in smell).
- For FUTURE full-start gates: drop rule A; report effective families (1 / sum share^2) per arm, flag a seed if < ~3; add a
  family-level bootstrap CI for S.

## FINAL (12/13 9:00 AM): seeds 11-12 appended (both counted). RESULT.md = 12 seeds, 8 counted (rule A dropped 3, 8, 9, 10).
- **VERDICT (pre-registered rules + the labelled replacement-seed fill): REWORK-CHECK** - delta > 0 in 7/8 counted seeds (direct
  basis, rule B), mean S1 response +0.26 units (GO needs +1.5), mean delta +0.46.
- Predictions scored: Claude-Project REWORK-CHECK - held. Owner (if not, rework, trading speed for beefier brains) - the rework
  part holds; the evidence so far points to adjustments, not size (Claude Science 06-07). Per Claude Science 07 no further reads.
- Branch action per the table: the 05 tune (sense_shift 8 + brain_push 0.15) first - now bundled into the patches study
  (Owner OK 12/13 ~8:57 AM, docket sec 0).
