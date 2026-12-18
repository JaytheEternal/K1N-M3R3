# TRACKS - every parallel work track, one row each (spec-GUARDS G5). tools/preflight.py flags an ACTIVE track whose
# last step is older than 3 h as QUIET. Update the row in the SAME turn a step finishes (stamp.py time).

| track | state | last step | next step | waiting on |
|---|---|---|---|---|
| G guards (memory + scripts) | DONE | 12/14 12:46 PM - 4 tools installed + proven on real files; lints 0 | - | - |
| A chemistry (Gate 1 -> poison -> Study A -> BP-1) | DONE | 12/18 - BP-1 wrapped (spec v1.7, main 532736d) | F5 rerun belongs to track B | - |
| B brain v2 | ACTIVE (BP-1 done 12/18) | 12/18 - V10 centred cover: V1b rerun seed 3 per birth PICK H16 L0 R0 J1 (I64 PASS), prediction held; PROJECTS/BV2-V10-results.md ; V11 evolvable size (consult 21 B) built in, off for F5, AGY size ref merged f81e60e | GPU jobs (a)-(h) + (i) upkeep for H16 L0 R0 J1 in the HMAX 32 layout | Owner go on the build |
| V viewer update (next after B) | QUEUED (Owner 12/18: the viewer is the end user's way into the sim) | 12/18 - Owner: update it once brain v2 is completed and tested | scope the update (brain v2 outputs, BP guilds; F-d tint folds in) | track B done + tested |
| side: F-d viewer tint | PAUSED (track A done, can run any time) | 12/14 3:47 AM - spec-FD written | review + jobs | Owner's call |
| M memory consolidation | DONE | 12/14 2:52 PM - runbook 1A + PARTNERS.md; Owner: no more tooling (scatter-lint idea shelved) | - | - |
