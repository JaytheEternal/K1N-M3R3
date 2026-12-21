# 000 watcher - DONE
BRANCH: agy/work @ ce04494, pushed yes
CHANGED:
- tools/agy/watch_inbox.py: new CPU-only Python stdlib watcher polling PROJECTS/agy/inbox for top-level *.md files (default interval 30 s, minimum 30 s unless --allow-fast, stable 10 s, min-bytes 1, ignores subdirectories like done/).
- tools/agy/test_watch_inbox.py: new CPU-only self-test suite covering default plan, interval guard, missing inbox, ignoring non-.md/empty/done/, settling after growth, and --new-only.
CHECKS:
- python -B tools/agy/test_watch_inbox.py -> PASS (`WATCH_INBOX TEST: OK (0 failed)`, 7/7 checks passed).
- python -B tools/agy/watch_inbox.py --print-plan -> PASS (`WATCH <KINMERE>\PROJECTS\agy\inbox`, `SETTINGS stable=10 interval=30 timeout=0 new_only=False min_bytes=1`).
GPU USED: 0 min, none booked (CPU-only).
NOTES:
- Pre-commit hook emitted existing MEMORY LINT WARNING (15 findings on COMPACT-SUMMARY.md, KINMERE-DOCKET.md, LOCAL-TEAM-SCORECARD.md, NK-NOTES.md); commit proceeded normally.
- Ready and waiting for briefs in PROJECTS/agy/inbox/.
