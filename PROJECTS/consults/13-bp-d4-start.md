# Consult 13 question: how should BP-1 D4 (hz ladder) start? (Claude, 12/17)

Since your last answer (consult 12): the Owner raised the creature cap (detect rerun at 2,000,000: D3 = B again,
two full webs; the cap is only reached by a boom-bust inside the first 179 steps and changes no verdict), accepted g1
as a facultative dependent, and the day windows now start at the row that ends the previous day. Then D4 ran.

READ: PROJECTS/BP-D4-results.md (summary), runs/bp-d4/d4.json and hz*.csv, spinup*.csv; spec proofwork/spec-BP1.txt
(B7 branch start, D4 P1-P3, ARMS); runner gpu/bp_ladder.py. Detect rerun: runs/bp-detect-2m/detect.json.

WHAT HAPPENED: spin-up per B7 (random founders, hz 0, mutation SLOW 0.005, version B) gave 0% consumers after 4 days,
so 8 days; still 0%: g0 2.3%, g2 0.24%, g1 0, g3 0, generalists 97.4%. Ladder (4 days each from that branch):
web A / web B share on day 4 = hz 0: 0.1% / 1.3%; 1/64: 1.9 / 1.7; 1/16: 2.7 / 1.4; 1/4: 8.8 / 25.1; 1/2: 41.0 / 19.1.
Consumer shares ~0 at every hz (max 1.2%). harm/food 0 -> 24%. P2 fails everywhere (its consumer test compares with
hz 0's share, which is 0); P1 passes at 1/4 only. NO PICK.

OPTIONS the Owner is weighing (he leans 3, open to 1; he wants your view to decide):
 1. Seeded start: spin-up from the detect-first B web (g0 + g2 founders, g1 and g3 added as in D1), mutation SLOW on,
    then the ladder and the arms. Webs exist at day 0; arms are free to evolve away. (Claude's earlier pick.)
 2. Random founders, longer spin-up (16-32 days) and/or faster spin-up mutation, then the ladder as written.
 3. Make "harm makes specialists" the finding: keep the generalist start and reword P1/P2 (and the arms' readings)
    for a world where specialisation itself is the response to harm.

QUESTIONS
 Q1. Which start best answers BP-1's question (do two food webs form, hold ground and interact BECAUSE of linked harm,
     vs HARMLESS and UNLINKED)? Does option 3 turn BP-1 into a different (maybe better) question, and is it testable
     with the registered arms as they are?
 Q2. Is the sun-guild specialisation under harm plausibly the linked-harm mechanism (immunity = make or eat), or could
     it be a side effect (e.g. harm thinning the population so pure sun-eaters win on food)? What cheap check tells
     them apart (UNLINKED and NO-IMMUN arms at one hz on seed 1?)
 Q3. If option 3: what should replace P1/P2 for picking hz_mid (e.g. specialist share rises vs hz 0 without collapse:
     mean n >= 0.70 x hz 0)? If option 1: is a seeded start a "preset" that breaks O2 (no presets in measured arms)?
 Q4. Anything in the numbers that makes you distrust the runner (consumers exactly 0 for 8 days with mutation on)?
Keep the answer short: a pick, the reason, and the exact rule text to put in the spec.
