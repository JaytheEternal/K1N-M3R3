# AGY: notes for Claude (AGY does not need to read this file)
Moved out of README.md on 12/26 so that AGY reads less at the start of each job: its weekly usage is small.
- START A JOB: write mail\inbox\NNN-name.md in <KINMERE>-agy, then run PROJECTS/agy/run-agy.ps1 -Brief NNN in the background.
  Each run is a fresh conversation, so old chats cost nothing. It prints the quota before and after.
- AGY leaves its edits uncommitted on agy/NNN-name. Review the diff once, run the GPU checks yourself, commit with the Claude,
  Team Sylas and `Gemini (Antigravity) <agy@teamsylas.local>` tags, merge, push from the main checkout, then put the folder
  back on agy/work, move the brief to mail\inbox\done\ and delete the merged branch.
- Put everything the job needs in the brief: exact files, line numbers, the spec text itself when it is short. AGY reads
  nothing else, so name a file only when it must be read, and say which part.
- Commands run in a sandbox: no network, no git, no GPU, no writes outside the folder (tested 12/26, brief 005). So never put
  a git command in ACCEPTANCE. Test temp files go to mail\tmp. Cost 12/26: 2 to 5% of the week for a tiny job.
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

## Terms check (Claude, 12/26: OK; the Owner's Google account is tied to his other accounts, so stay well inside)
- Antigravity terms, section 6 (no date on the page): the unmodified harness may be run through its supported interfaces;
  headless CLI use and being called as a tool from another harness are both named as permitted. Not permitted: its login or
  tokens inside other software, changing or bypassing the program, using it as a raw model proxy, sharing accounts.
- Generative AI Prohibited Use Policy, version of January 5, 2027 (read as a preview): adds nothing about automation; it
  forbids reverse engineering the service, and breaches can now cost access. Read it again when it is in force.
- Google terms (July 30, 2026): never use AGY's output to train or fine-tune a model.
- Stay on Gemini models; other makers' models bring their own terms and need telemetry on. Training on our data is opted out.
- Read the terms again if they change, and stop and ask the Owner if anything looks like a risk.
