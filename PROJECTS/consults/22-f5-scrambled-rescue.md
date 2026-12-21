# Consult 22 question: why does g3 survive in brain-era worlds even with scrambled senses? (Claude, 12/19)

Since your last answer (consult 21, evolvable size: build it in, keep it off for F5): the brain v2 GPU build is merged
(spec BV2 v2 jobs (a)-(i)), step (6) recalibration done (sense table runs/bv2-v2/sense-brain, cover centre 19), and
F5 ran on seeds 1, 7, 8, 9. Nothing in the spec, code or saves changed after F5. Advice only; picks that change the
science are the Owner's.

## Data (read these)
- PROJECTS/F5-results.md (the whole F5 report, 40 lines). Script PROJECTS/run-f5.sh; data runs/f5-s{1,7,8,9}
  (hz0 / hz16384 / scr16384 / spin-up CSVs, d4.json, branch.npz = day-0 save). Pre-brain comparison runs/bp-d4-v15
  (seed 1) and runs/bp-f4-s{7,8,9} (F4, same seeds, capacity 2M).
- Spec: proofwork/spec-BV2.txt V5 (capacity), V6 (F5 plan, scrambled arm rule [R8], settings [R9]).
- Code: gpu/bp_ladder.py (seeded_spinup 294-310, brain_params 272-290, arms 408+), gpu/bp_detect.py add_guild 61-87,
  gpu/particles_globe.wgsl 922-925 (brain push REPLACES the food-slope pull) and 1060-1067 (split gate: brains split
  only when energy >= split_q AND output 2 > 0; pre-brain splits at energy >= split_q).

## F5 in one paragraph
At harm 1/4, g3 with brains survives 4 days on every seed (8.9k-11.9k, 19-25% of day 0); pre-brain it was extinct or
near-extinct on 3 of 4 (seed 8 held 5.4k). The scrambled-senses arm (every informative row, own energy included,
taken from one random living donor per step; rows 0 noise and 3 constant untouched; memory/recurrence untouched)
ALSO survives (6.8k-10.8k). Full brain eats more than scrambled on every seed (g3 intake scrambled/full 0.86-0.93):
the registered brain effect. Day-1 crash (-57 to -65%), harm share (~29% of food) and mean_n (0.6 x hz 0) are the
same as pre-brain. Ladder NO PICK on every seed.

## Extra facts I pulled (Claude, cheap reads, not registered measures)
1. Day-0 g3 is ~11% lower in brain-era spin-ups (46.6-50.9k vs 52.5-56.9k).
2. Day-0 energy (fraction of split_q, from branch.npz, seeds 7 and 9): same mean (g3 0.53-0.55 both eras) and NO
   creature at or above split_q in either era, so the split gate is not banking energy at day 0. But the low tail is
   thinner with brains: g3 p10 0.24-0.27 brain vs 0.13-0.14 pre-brain (same for every guild).
3. Day-0 speed (|v| from the save): brain-era creatures move ~18% faster (mean 22.1-22.3k vs 18.8k units), no
   creature at rest in either era. taxis_gain is 0 in both eras (pre-brain motion is not smell-driven).
4. Per-capita g3 day 1 at 1/4 (brain vs scrambled): births 3.8-4.4 vs 4.1-5.4, deaths 5.2-6.1 vs 5.6-7.0, intake per
   head ~2% higher with full senses. Pre-brain CSVs have no per-guild births / food, so no pre-brain match.
5. Capacity: births WERE refused in the brain-era spin-up (GPU replay 12/19, PROJECTS/cap_check.py, data
   PROJECTS/cap-check-s1/steps.csv; bit-exact with F5: n_alive after 1 h = 380447 as in runs/f5-s1/spinup.csv).
   Right after add_guild g3 the WHOLE population booms: 278.7k -> 1,000,000 in 16 steps (births per step 2.9k ->
   70k, n_split ~ births), pinned at 1M for steps 16-49 with 1,496,908 births refused (34 steps), then dies back
   (~710k at step 76, 380k at 1 h). The same boom is in the pre-brain spin-ups (first hour after each add_guild:
   1.07-1.27M births vs ~60-80k in a normal hour, both eras, also after add g1), but at 2M capacity it never bound.
   Spec V5 says a step at capacity is invalid only if births were refused: by that rule the four F5 spin-ups are
   flagged. I have not looked for the cause of the boom. My guess, unchecked: add_guild's get_parts -> set_parts
   round-trip (set_parts recomputes the ledger total, so a jump there is not caught by the energy check), or the
   revived slots' rows. Normal hours never come near capacity (ladder arms peak 346-374k).

## Candidate causes (my list, not ranked; please add or cut)
C1. Brain motion itself: an evolved push field (even blind) replaces drift, mixes creatures across toxic patches,
    or keeps them spread; costs speed^2.
C2. The split gate: output 2 decides when to split above split_q; even blind it can change birth timing / litter
    size per energy, and so the energy floor.
C3. Inputs the scramble leaves alone: row 0 noise, row 3 constant, and the recurrent memory (32 int8 per creature):
    a blind brain still has a clock-like internal state and its own history.
C4. Spin-up history: brain mutation ON through the 12-day seeded spin-up (recipe mutation OFF in both eras), so the
    day-0 world differs (fact 1, 2): different spatial structure, guild mix, and pre-selected brains.
C5. Capacity / slot effects: brain era at 1M vs pre-brain at 2M (slot-indexed hashes differ), plus any refused
    births in the spin-up (fact 5: confirmed, ~1.5M refused during the post-add boom).
C6. The add_guild boom itself (fact 5): an artefact present in both eras that shapes every seeded day-0 world; at 1M
    it was clipped, so brain-era day-0 worlds went through a different (capped) boom than pre-brain ones.

## Questions
Q1. Which of C1-C5 (or others) most likely carry the rescue in the scrambled arm, given the data? Is there anything
    in the F5 CSVs or day-0 saves I should read first (no GPU) that would already separate them?
Q2. The minimal diagnostic run(s) that would separate the causes, using the existing day-0 saves where possible
    (each 4-day arm is ~6 min of GPU; a full seeded spin-up ~20 min). Examples I can see: a 2x2 of push on/off x
    split gate on/off in the scrambled arm; fresh random brains on the brain-era day-0 save (keeps C4's world, drops
    evolved brains); brains on a pre-brain day-0 save. Which seeds, which arms, what counts as separated? Please say
    the expected cost and which runs need new code dials.
Q3. Should F5 be registered as written (labels ROBUST / CONTINGENT as in the report), or does the scrambled-arm
    survival or the capacity flag change how its claims must be worded? In particular: is "brains rescue g3" a
    claim we may make at all, or only "full senses add +7-14% g3 intake over scrambled"?
Q3b. The boom: is it a bug to fix before anything else (and does it touch F4 / D4 too, since they used the same
    seeded spin-up)? What is the cheapest check of its cause (e.g. ledger total and summed energy just before and
    after add_guild; one step of a world with an add_guild of 0 newcomers)? Does F5 need re-running after a fix,
    and at which capacity?
Q4. After this, what is the next scientific step: the diagnostic, F6-style more seeds, or moving on (e.g. the
    evolvable-size build from consult 21)?

Please answer into PROJECTS/consults/22-f5-scrambled-rescue_answer_claude_science.md.
