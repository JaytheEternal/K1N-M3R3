# STUDIO step against the normal JOB step, 12/25

Three small tasks, same task text, same model (qwen4-128k), one run each. The hidden tests (proofwork/studio/compare/hidden)
were kept outside the folders until all six runs were done.

| Task | JOB (Claude Code worker) | STUDIO (Unsloth tools) |
|---|---|---|
| A fix pay.py | hidden test OK, 106 s with model load | hidden test OK, 30 s |
| B write rings.py | hidden test OK, 30 s | hidden test OK, about 87 s |
| C write batchlog.py | 1 miss: accepts `JOB a DONE exit 0 extra` | hidden test OK, about 4 min with model load |

- Both setups wrote correct code. STUDIO says it wrote extra checks of its own on B and C; that took the extra time.
- Three tasks with one run each cannot show which is better. Load times fall on different jobs, so only the B times compare.
- Use: JOB stays the default. STUDIO for jobs that need the web, or where rare edge cases matter more than speed.
- Not tested: Muse and Flint, larger jobs, jobs that change existing Kinmere files.
