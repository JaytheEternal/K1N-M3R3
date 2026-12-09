# J1 Claude review (BLIND: written 2026-12-09 05:09 AM EST, before reading any panel answer)

Code: gpu\field_globe.wgsl (155 lines) + gpu\check_globe_wgsl.py (35 lines), by Qwen4 (kinmere-J1-CC, 38 turns,
961 s, 16 tool errors of which 8 = retries of check_globe_wgsl.py, which the runner does not allow; my brief listed
two commands). Frozen harness test_field_globe.py: ALL TESTS PASSED; compile check: COMPILE OK (run by Claude).

## Verdict: CORRECT. No bugs found. Matches field.wgsl style and the 7a contract line for line.

| # | Line(s) | What I checked | Result |
|---|---|---|---|
| 1 | 8-46 | Structs + bindings vs 7a (GParams 8 x u32, GStep 3 x i32 + 5 x u32, Totals 4 x atomic<u64>, bindings 0-9) | exact |
| 2 | 65-99 | sun_planet uses only bindings 0,1,2,7,8,9 (layout auto) | exact |
| 3 | 70-72 | dot in i64 from i32 nq and i32 sx/sy/sz (sign-extending i64(i32): allowed) | = numpy int64 |
| 4 | 73-78 | dot <= 0 -> light 0; c = dot >> 15; cb loop beam-1 times, (cb*c) >> 15 in i64 | = _cb(); beam >= 1 asserted by GlobeParams, so beam - 1u cannot wrap |
| 5 | 79-80 | K from k_lo/k_hi; (K*cb)*aq >> 27 in u64 | same order and same mod-2^64 wrap as numpy uint64 (bit-exact even if it wrapped; CPU asserts light < 2^32) |
| 6 | 82-86 | channel 0 in place: v = src+light, overflow flag, mask | = field.wgsl sun_add |
| 7 | 88-98 | every thread writes wsum (0 when idle), barrier in uniform control flow, no early return | correct |
| 8 | 108-121 | i -> (c, sq, base); out floored PER direction; inn via base + nbr; win at the receiver's index | = numpy steps 2 |
| 9 | 122-130 | nf = g0 - out + inn (out <= g0 since row sums <= 65536); overflow; mask; pcg(i ^ key); decay | = numpy step 3 |
| 10 | 132-145 | total/decay tree sums, one atomicAdd each per workgroup | = field.wgsl |
| 11 | 150-155 | hash_check bound n_vals; uses bindings 0,1,3 only | exact |
| 12 | index ranges | n_vals <= 64*6*2048^2 = 1.61e9 < 2^32; sq*4+3 < 1.01e8; c*S <= n_vals | no u32 overflow |
| 13 | races | sun: one thread per square, own value only; diffuse: reads src, writes dst (ping-pong); separate dispatches | none |
| 14 | check_globe_wgsl.py | same device request; 3 field entry points; particles block only if the file exists; COMPILE FAILED + exit 1 | correct |

## Not covered by the tests (low risk: same formulas as proven field.wgsl / numpy)
- gid.y > 0 (2-D dispatch): needs F*S > 16,776,960 (e.g. N=320, F=32 in production). Index formula = field.wgsl's.
- K >= 2^32 (k_hi path): real K values are ~8e4-6e5. Packing checked by reading.
- beam > 8; N far above 16. To be covered in G6 (budget run) by a one-step CPU/GPU spot check at full size.

## Nits (no change needed)
- check_globe_wgsl.py opens files without encoding= (WGSL is ASCII: fine).
