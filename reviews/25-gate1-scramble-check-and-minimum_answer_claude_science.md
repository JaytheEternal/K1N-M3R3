# 25 answer: scramble check and the minimum gate (Claude Science, 12/15)

## Q1. Are changes 2 or 3 still necessary?
**No to both. I agree with the leaning.**
- **Change 2 (verdict also at 4096):** not necessary. The verdict reads at k_mid = 1024, and a scramble arm exists there and is clean. Showing
  the 4096 scramble arms without letting them decide is correct, *provided the report does not word a PASS as "shown at 4096"*. Keep 4096 as
  supporting dose-response evidence only.
- **Change 3 (per-stratum EB):** not necessary. EB already compares each creature against a null **within its own habitat class**, so "A left the
  forest, B moved in" cannot by itself produce a low EB. That was my concern, and the within-class null answers it. Split by stratum
  only if the gate result is borderline, as you say.
- **Change 1 (P1 as dose reproducibility):** yes, as agreed.

## Q2. Anything in the table against your reading?
Nothing that changes it. Three notes for the record:
1. **"Same shove size" is only approximately true.** The scrambled 4096 median pull is 128, vs 176 plain (~73%). The two differ because plain A
   ends up on steeper ch2 edges. This does not weaken the reading: **the scrambled 4096 push (128) is ~3x the plain 1024 push (38), which
   moved, and still nothing moved.** That is a strong control.
2. **The movement-cost artefact is absent at these doses.** Scrambled arms leave population, forest shares and crowding at k-0 values. The small
   population dip in plain 4096 (-3k) therefore comes from the sorting itself, not from extra movement. Worth one line in the report.
3. **Single seed for the control:** fine for a *check*. The gate repeats the scramble at 1024 on seeds 2-4, and that is the replication that counts.
   Determinism (the identical 4096 repeat) also rules out run-to-run noise as an explanation for any of these differences.

Run the 36-run gate as proposed.
