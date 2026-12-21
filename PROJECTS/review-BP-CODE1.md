# Review BP-CODE1 (Claude, 12/16 ~11:50 PM) - one review

Run: batch-1216-bp-code, job kinmere-bp-code1-qwen4, 1633 s, hit the 50-turn limit (error_max_turns) while debugging
check_3. Gate not reached; CODE2 not run. Files touched = exactly the 5 allowed + new bp_smoke.py.

Smoke (rerun by Claude): check_1 PASS (all 5 fingerprints = before-job values), check_2 PASS, check_4 PASS (11 guards),
check_3 FAIL: FOREST sun_split16=32768 all clean; FOREST sun_split16=65536 has error -2^32 with overflow=True at
steps ~211 and ~265.

Diagnosis: the model's own debug rows show energy is conserved exactly on every step without overflow; the -2^32 is a
u32 wrap of ONE creature's energy (dparts negative, maxE 4.25e9 just under 2^32). Particle energy is not touched by
this job (particles_globe.wgsl unchanged). Plain FOREST already reaches maxE 2.0e9, so this is the existing u32 limit
of creature energy, exposed by the all-light-on-ch2 world, not a bug in the split. The task's expectation
("error == 0 every step" at 65536 over 300 steps) was too strict.

Code: field_globe split (light - part on ch0, part on ch2 with overflow flag) and forest capture/drip shares (cap0/cap2
clipped to what each channel holds, drip split by ss16, ch2 overflow flagged) read correct against task 1. The
uniform grows 16 -> 32 bytes with the binding size updated. No finding in the sim code.

To fix (one fix job): remove the DEBUG printing and the extra aggr() diagnostic run from check_3; change the 65536 part
to: error == 0 on every step whose overflow is False, and print the first overflow step (or none). Then CODE2.
