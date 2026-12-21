# Review: spec BV2 v2 block (12/18), one review

Reviewer: fresh Claude thread, 12/18. Read: proofwork/spec-BV2.txt (all; v1 text = spec-BV2.v1.txt byte-identical
apart from line 1), the v2 block (= PROJECTS/spec-BV2-v2-block.txt apart from V8's "fresh reviewer thread" wording),
proofwork/spec-BP1.txt v1.7, PROJECTS/consults/18-*answer*, gpu/senses.py, gpu/globe_gpu.py, and to check
buildability gpu/brain.py, gpu/savegame.py, gpu/bp_ladder.py, gpu/particles_globe.wgsl, proofwork/bv2/*.py,
runs/bp-d4-v14/branch.npz and every runs/bp-*/*.csv. Nothing edited except this file.

## Verdict

C1-C4 are carried over faithfully and the W7 read rule is unchanged in its pass bars. The per-birth numbers
(28 + 28 at I32 H32) are right, and so is the 1M conclusion. The block is NOT buildable as written yet: 4 must-fix
items (R1-R4) block a job or leave a result ambiguous, 5 should-fix items (R5-R9) change wording or numbers, and
4 are nits. None of them needs a new Owner choice. R2 is the only one that touches a science result (M/V), and the
spec already points to the answer (CS 23: "mutation rate per birth"). It only has to say so for the V1b run.

## What checks out

| Check | Result |
|---|---|
| C1 (calibrate in BP world, then the unchanged rule) | V1 matches consult 18 C1: bank rebuilt from the seed-1 v1.4 day-0 save, then the CS 23 Q3 diagnostic with its pre-written rule, then W7 on fresh founders + CS3. The save's settings match V1's list exactly (branch.npz: sun_split16 32768, bp_on 1, bp_link 1, bp_hz16 0, energy_cap 4, mut_sigma 0, forests 1, brains 0, taxis_gain 0, chem_k 0; t = 51600 = 12 days x 4300). |
| C2 (slopes for all 4 channels) | V2 rows 1-2, 11-16 = u/v slopes on ch0-ch3, "here" rows for ch1-ch3 within the row budget, no 'harm' row, no diet-weighted row. Matches. 20 rows fit in senses.py's MAX_ROWS 32 and fit I 32. |
| C3 (brains evolve in spin-up, diets frozen) | V3 matches. The code fact is correct: brain mutation uses brain_rate16 / brain_size (globe_gpu.py 668-672), apart from mut_sigma, and set_bp_dials touches only mut_sigma. |
| C4 (F5 on 1, 7, 8, 9 + scrambled control) | V6 matches: hz 0 and 1/4 (16384 = 65536/4 is right), P1-P3 unchanged, F6 labels, one scrambled arm per seed at 1/4, predictions written first. |
| W7 read rule | Unchanged: study-1 groups are still food slope (slots 1-2, ch0), cover (4) and neighbour slope (9-10). Bars, smallest-H rule, H32 preference and NO PICK route are untouched. See R5 for the one gap (slots 11-12). |
| Per-birth numbers | I32 H32 int8 weights = 1024 + 1024 + 512 + 256 = 2816. 2816 x 655/65536 = 28.1 and 2816/100 = 28.2, so 28 + 28 is right. |
| Energy row | senses.py: kind `energy at_split=31` reads 4 x split as 124, and B8's cap 4 = 4 x split_at. That holds for the GPU linear kind (but see R3). |
| 1M memory | Consult table: I64 H32 = 4,416 B/slot, 4.42 GB at 1M on a 16 GB card. brain.py splits the table into at most 4 blocks of <= max-storage-binding (2.1 GB): at 1M I64 H32 needs 3 blocks, which is OK. At 2M it needs 5, which fails the `nblocks <= 4` assert. That confirms 1M from the code side. |

## Must fix before the jobs start

**R1. V1 cannot load its own save at 1M.** branch.npz holds `capacity 2000000` and `parts (19, 2000000)`.
savegame.load rejects any save whose parts shape is not (NROWS, capacity) (savegame.py:81), so
`bv2_sense.py --from-save ... --capacity 1000000` (V8 step 2) fails. V1 also says both "exactly as saved" and
"Capacity 1M". Fix (pick one): (a) calibrate at the save's own 2M. Brains are 0 in the bank run, so there is no brain
memory and 2M is only parts (152 MB), and the sense values do not depend on capacity. Or (b) add a re-capacity load
(compact living slots + fam to 1M) to BV2-SENSE2's job text. (a) is simpler and keeps "exactly as saved" true.
The brain-era spin-ups (V3) start fresh at 1M, so they don't hit this.

**R2. V1b does not say which mutation rule it runs.** W7 is unchanged, but its failing bar was M/V, and M (mean
|r_child - r_parent|) is set directly by how many weights a birth changes. V4 says only that V1b "reports results per
birth AND per mutated weight". That names the measures, not the mutation process. At I32 H32 the two rules give the
same count, but they differ for H16, H64 and the CS3 re-run at I64 (41 vs 28 per birth). So the pass/fail of exactly
the designs the read rule picks between depends on a choice the block leaves open. proofwork/bv2/brain_v2_ref.py
copy_mutate is per-weight only (`hit = h < rate16` per weight).
Fix: state that V1b runs every design with V4's per-birth counts (CS 23's "GPU design regardless: mutation rate
per birth"), with per-weight kept as a reported secondary. Add a small CPU job ("BV2-REF2: per-birth copy_mutate in
brain_v2_ref.py + selftest") to V8 before step 3. Without it, V1b either runs per-weight and the GPU later runs
something else, or someone improvises.

**R3. GPU job (e) is much bigger than "kinds exist".** V8 (4e) says rel_u/rel_v/level exist for ch0-ch3 and only
'crowd' is missing. Checked against senses.py and the WGSL:
- `level` is `shift` only. The v2 answer key's level rows are CENTRED (CS 21 CS1: c = (raw - MED) x 32, value =
  sign(c) x (|c| // DIV)). The GPU needs a new centred-level kind with MED and DIV per row, for light, energy, cover,
  ch0-ch3 "here" and crowd. The existing `energy` kind is linear, so "cap 4 needs no rescale" holds only for a kind
  the answer key doesn't use. The energy row needs centring like the others.
- 'trees' (cover, slot 4) is also NOT_YET in senses.py, not only 'crowd'.
- 'crowd' needs a per-square living-count pass on the GPU (new kernel or buffer). Slots 9-10 (crowd slope) then need
  rel_u/rel_v on that layer.
- CPU rel_sense uses floor division on |x| with the sign restored. WGSL rel_sense uses i64 `/`, which truncates toward
  zero. For these two they agree, but the job should carry a CPU = GPU row test on the saved bank, like F-e.
Fix: rewrite (4e) as: new centred-level kind (MED, DIV); 'trees' layer; 'crowd' count layer + slopes; the 20-row
table text from the V1 calibration; CPU = GPU match test.

**R4. F5 reporting is blocked in brain worlds.** V6 requires F1-F3 columns, and the V8 step-5 check asks for "intake
per guild". These come from F3-lite's guild labels and totals. globe_gpu.py:556 raises `set_guild_labels: only bp_on
worlds without brains`, because the labels ride on the bp births log (blog) and blog = 0 when brains are on. bp_ladder
and bp_detect also have no brain settings at all (no `brain` anywhere in either file).
Fix: add to (4) a job (g) for guild labels + totals in brain worlds (children take the label through the brain
births LIST), and a job (h) for bp_ladder brain-era options: brains on, H/I, sense table, brain_push, the V4 counts,
the scrambled arm, capacity 1M, and saving brains in branch.npz (savegame FORMAT_BRAINS exists, but it loads
brain.layout(p.brain_H) and needs job (a)'s v2 header).

## Should fix

**R5. Slots 11-12 (ch2 slope) are no longer covered by any rule.** V2 says that ch2 rows "lose 'provisional' status",
and that slots 13-19 are reported outside every bar. It says nothing about where 11-12 stand now. CS4's only reason
for keeping them out was "provisional", so a reader could think they joined the bars. Add "slots 11-12 too" to the
reported-only sentence, so W7 stays exactly 1-2, 4, 9-10.

**R6. V5's peak number skips the spin-ups.** The 381,865-408,875 range is from the ladder arms only. The seeded
spin-ups that V3 now re-runs with brains peak higher: 512,867 (seed 1, bp-d4-v14/spinup.csv), 513,951 (s7),
524,249 (s8), 520,697 (s9). That gives 1M about 1.9x headroom in the spin-up, not 2.4x. The conclusion still
holds. Correct the numbers and say that the overflow flag applies to brain-era spin-ups too. Also state that an H64
pick (10.3 GB at 1M) fails brain.py's 4-block limit at 1M (about 850k max at 2.1 GB per block), so an H64 pick would
force a lower capacity.

**R7. Per-birth draw pool and the "tested" baseline.** V4 says "spread over whatever weights exist". V2 says W_r rows
0, 3 and 20+ are "never mutated". These conflict unless the pool leaves those W_r weights out. State the pool:
W_in + W_hh + W_out + W_r (informative rows only). Note what this means. The prototype's 2816 included 21 dead W_r
rows (168 weights whose hits were discarded, brain_v2_ref.py:123), so it actually landed about 26.5 small steps per
birth. With the v2 table the dead W_r is 14 x 8 = 112. At I 64, half of W_in (reserved rows 32-63, input 0) takes
hits that do nothing until a row grows there. That is neutral drift, but the "~28 effective changes" is then about
21 on live weights. Report "mutations on weights with a live input" next to per-birth so W1b(b)'s confound stays
visible. Also say whether 28 is a fixed count or a mean (the tested rule was Binomial(2816, 0.01)). Fixed is fine;
just state it.

**R8. Define the scrambled control so it can't reuse the old flag.** The existing `scramble=1` (LS1 B1,
particles_globe.wgsl:674) keeps each value's size and randomises its sign. V6 means a different control: shuffled
across creatures. Spell out the job (f) rule, for example: for each step, creature i reads ALL its informative rows
from donor = LIST[hash3(salt, t, i) mod n_alive] (one donor per creature, so cross-row structure is kept; with
replacement, since a true permutation is costly on the GPU). Also say whether row 6 (own energy, not about the square)
is scrambled. "Every informative row" includes it. That seems right, but it should be deliberate.

**R9. Two settings that decide F5 are not stated.** (a) brain_push. The save carries 0.25 (v0.5 default), and the
brain push competes with noise 0.1 and sets how much behaviour matters at all. (b) brain_round. The save has 0, while
the v2 answer key and CS2's "today" use rounding on. State both for every brain-era world, plus smell 0 (taxis_gain 0)
for the F5 worlds, not just the bank run.

## Nits

- N1. V8 order leaves out CS 21 CS5 (recalibrate the rows once after the first GPU v2 run). Put it between step (5) and
  the brain-era spin-ups. If it comes after them, lineages that evolved under the old scales get new scales mid-run.
- N2. V8 step (5) has no bar ("brains must move toward their diet's food"). Either register a number first (for
  example, per-guild intake full / scrambled > 1 for at least 3 of 4 guilds) or label it a smoke check that supports
  no claim.
- N3. Pre-brain F4 arms ran at 2M and brain-era arms at 1M. Slot-indexed hashes make runs differ beyond the brain
  itself. That is harmless statistically (capacity is never reached), but worth a line in V6, along with "report
  day-0 guild shares, brain-era vs pre-brain". Brains in the spin-up change abundances even with diets frozen, and
  the v1.3 day-0 guard (< 2% guild -> no study run) should apply to brain-era spin-ups too.
- N4. W2/F2's reflex-size reasoning ("11 random-sign rows ~ 13 units") now covers 18 rows (about 17 units). F2's
  saturation flag still guards the pick, so this is a wording update only.

## GPU job list as it should read (V8 step 4)

(a) layout v2 + save version (I, H, O, R header; OUT buffer and read_outputs to O = 16), (b) reflex, (c) leak,
(d) per-birth mutation + jumps (V4 pool per R7), (e) the sense rows per R3, (f) scrambled senses per R8,
(g) guild labels/totals with brains (R4), (h) bp_ladder brain-era options + brain saves (R4). Each zero = identical.
CPU before step 3: BV2-SENSE2 (20 rows, from-save at the save's capacity per R1) and BV2-REF2 (per-birth, R2).
