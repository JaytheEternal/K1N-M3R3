# TRACKS - every parallel work track, one row each (spec-GUARDS G5). tools/preflight.py flags an ACTIVE track whose
# last step is older than 3 h as QUIET. Update the row in the SAME turn a step finishes (stamp.py time).

| track | state | last step | next step | waiting on |
|---|---|---|---|---|
| G guards (memory + scripts) | DONE | 12/14 12:46 PM - 4 tools installed + proven on real files; lints 0 | - | - |
| A chemistry (Gate 1) | ACTIVE | 12/14 1:24 PM - CH1b DONE + installed (planted 8/8, suite 34/35 + flaky) | Gate 1 job spec (gate1_measures M1-M6 + selftest, gate1_run, gate1_report, .batch: calibration + 30 runs + 3 B-only) -> one review -> code batch | Claude (job spec) |
| B brain v2 CPU prototype | ACTIVE | 12/14 1:22 PM - Owner: prototype I 32, real brains I >= 64 (W1b); spec-BV2 V2 fixes F1-F6 written after ONE review | job specs + task texts for BV2-REF (answer key, I setting, identity at I 64, growth 32->64), BV2-PROOF, BV2-SENSE, BV2-EVO -> one task review -> code batch | Claude (task texts) |
| side: F-d viewer tint, F-e forest saves | PAUSED | 12/14 3:47 AM - spec-FD written | review + jobs | tracks A/B |
| M memory consolidation | DONE | 12/14 2:52 PM - runbook 1A + PARTNERS.md; Owner: no more tooling (scatter-lint idea shelved) | - | - |
