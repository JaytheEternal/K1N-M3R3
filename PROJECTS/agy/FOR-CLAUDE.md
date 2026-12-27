# AGY: notes for Claude (AGY does not need to read this file)
Moved out of README.md on 12/26 so that AGY reads less at the start of each job: its weekly usage is small.
- START A JOB: write mail\inbox\NNN-name.md in <KINMERE>-agy, then run PROJECTS/agy/run-agy.ps1 -Brief NNN in the background.
  Each run is a fresh conversation, so old chats cost nothing. It prints the quota before and after.
- AGY leaves its edits uncommitted on agy/NNN-name. Review the diff once, run the GPU checks yourself, commit with the Claude,
  Team Sylas and `Gemini (Antigravity) <agy@teamsylas.local>` tags, merge, push from the main checkout, then put the folder
  back on agy/work, move the brief to mail\inbox\done\ and delete the merged branch.
- Put everything the job needs in the brief: exact files, line numbers, the spec text itself when it is short. AGY reads
  nothing else, so name a file only when it must be read, and say which part.
- Never edit or switch branches in <KINMERE>-agy while a job runs (12/26: our own edits there blocked its first test).
- The command line program sits outside the repo (Antigravity-CLI\agy.exe, or AGY_EXE) and uses the Owner's own sign-in.
  Never copy or read its tokens, never modify it, never use --dangerously-skip-permissions.

## Brief format (mail\inbox\NNN-short-name.md)
```
# NNN short-name
BASE: the commit or branch to start from (default: origin/main).
TASK: what to build or fix, in plain words.
SPEC: paths to the spec text (usually proofwork\... or specs\... in your worktree), with section names.
FILES ALLOWED: the exact files you may edit or create. Everything else stays byte-identical.
ACCEPTANCE: numbered checks, each with the exact command and the expected output (e.g. "SELFTEST OK", byte-identical
            CSV columns). Mark each GPU or CPU.
GPU: yes/no, expected minutes.
OUT OF SCOPE: what not to touch or decide.
```

## Terms-of-service check (before your FIRST job, and again if Google changes the terms)
The Owner's Google account must not be put at risk: his Anthropic account is tied to the same email. Read Google's
CURRENT Antigravity terms (https://antigravity.google/terms?hl=en) plus any acceptable-use or prohibited-use policy
they link to, and check them against this setup:
- The Owner runs you in the official Antigravity app, on his own code (public since 12/21), on his own PC.
- It is a buddy system: Claude and you never send prompts to each other and no tool calls the other. You only read
  briefs that Claude writes as files in mail\inbox\ and write notes to mail\outbox\; the Owner points you at the inbox.
- Nothing on our side uses Antigravity's login, OAuth tokens or entitlements, or calls Antigravity from other software.
- You run your own file watcher (a local script, no Google service calls). You do not push.
- The Owner has opted out of AGY model training (12/18).
Done 12/18, verdict OK: PROJECTS\agy\outbox\000-tos-check.md. That page announced a new prohibited-use policy for January 5,
2027, so redo this check at your first job after that date. Write `mail\outbox\000-tos-check.md`: verdict OK / RISK / UNSURE; for each point above, the clause that allows or limits it
(quote at most a sentence, with the section number); anything in this README or your planned work that could breach
the terms, and how to avoid it; and the date and version of the terms you read. If the verdict is RISK, stop and wait
for the Owner before doing any job.
