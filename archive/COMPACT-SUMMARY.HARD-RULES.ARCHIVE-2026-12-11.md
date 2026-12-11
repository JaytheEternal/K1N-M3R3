# COMPACT-SUMMARY section 2 HARD RULES - full text before the 12/11 trim (archived 12/11 1:19 PM, verbatim)
Still-valid rules live on (shortened) in COMPACT-SUMMARY.md sec 2; workflow/housekeeping/snapshots/repo -> sec 3.
History kept here only: rules-on-trial list, co-author history (commits before 1d17f3b), Team Sylas + Cloud Council,
PRODUCT decisions (brains ON default, M1N1 idea; also in KINMERE-DOCKET), "session starts here from 12/9".

## 2. HARD RULES (Owner)
- Work ONLY in <DEV-ROOT>\Documents\deepseek-harness\Kinmere (from 12/9 the session itself starts here).
  Kinmere memory = this file + NK-NOTES.md + KINMERE-DOCKET.md; NEVER the shared bot memory folder.
- The Owner decides everything and COMMITS (Claude never commits). Claude gives a paste-ready commit command at each
  passing job, then PUSHES after every Owner commit and checks the anonymous view = 404 (private repo
  github.com/JaytheEternal/K1N-M3R3, branch main, MIT 'Jay the Eternal'; gh = "/c/Program Files/GitHub CLI/gh.exe").
  Ask before irreversible repo actions (delete, make public, rename, revert a worker's change).
- Local models write ALL sizeable Python and WGSL. Claude writes specs, briefs, reviews, docs, and small run/check
  scripts; Claude may do mechanical file setup (placeholders, copies, assembling proven pieces) and add a missing
  proof check when planted bugs expose a gap in Claude's own spec.
- Retry ladder: try 1-2 whole job, try 3 = the job split into smaller pieces (local team), then Sonnet/Haiku or Claude,
  whichever costs less usage.
- PROOF RULE (Owner 12/9): claims (AI or human) count only when tested; every check must be able to fail. When Claude
  disagrees, Claude TESTS it. Picture checks must call the REAL code and compare with physics.
- Never read .env/keys/credentials; never print a key (UNSLOTH_API_KEY only into a process variable). No downloads/
  installs/GPU model loads without OK, EXCEPT the MCP free-use tools studio_status, list_models, plan_load, load_model,
  unload_model, chat, cancel. Other Studio tools (e.g. download_model): ask every time.
- Never touch ACLs/admin/blocked folders (<UNSLOTH-DIR>, Ollama, "DONT LOOK HERE"); never edit the bot repo or the
  fine-tune project. Shared files (runbook, coder-bench): change only the needed lines, back up before rewriting, tell
  the Owner. Runbook = rules EVERY window follows; Kinmere-only practice (spec review, reviewer lineup, proofs) lives
  in KINMERE-DOCKET + NK-NOTES (Owner 12/11).
- Owner is not a coder: paste-ready commands (one per powershell block) or numbered clicks. Every technical result =
  table technical | value | plain English. Explanatory style with Insight blocks. Report own slips openly. SPEAK UP
  about choices and blockers (Owner 12/11: "don't be afraid to speak up"); when blocked, ASK.
- !!! END OF DAY (Owner 12/10): before the Owner logs off, REMIND him to screenshot usage (5-hour + weekly); at session
  start ask for one too. Late sessions: one gentle bedtime reminder.
- Usage: the WEEKLY limit matters; the 5-hour one only for not stopping work. Delegate to the local team.
- Science partnership: translate the Owner's real-world ideas into accurate sim physics; correct facts gently.
- Snapshots: every milestone -> snapshots/NN_date_milestone/ + row in snapshots/PROGRESS.md + SendUserFile (file cards
  are the Owner's preferred way to watch along: timelapse MP4s, pictures, reports).
- EFFORT (Owner 12/9): assume the effort shown in the Owner's latest usage screenshot. Routine runs/logs = medium, specs
  + GPU/maths reviews = high, big architecture calls = max. Say when to switch.
- MEMORY FIRST (Owner 12/9): memory/rules/protocol work comes before project work. No 'Continue in project' (Projects Beta).
- PRODUCT (Owner 12/11): the shipped viewer has BRAINS ON by default (--brains 0 = the control group; recorder and
  timelapse keep default 0). CPU/GPU co-development ENDED at v0.5: the CPU sim is FROZEN (answer key for what it has);
  new features are GPU-only and need other proof anchors (energy ledger, bit-exact replay, brute-force tiny worlds,
  planted bugs). Public idea: CPU sim ships separately as K1N-M3R3-M1N1.
- TABLE ACCURACY is extremely important to the Owner: every run (also killed/stopped) has a runs.csv row.
RULES ON TRIAL -> PERMANENT (Owner 12/11 after the audit): stamp.py timestamps, Qwen3.8 proof writer, co-author line,
  junk-delete OK. New rules start on trial again: at each housekeeping audit report used? helped? confused?
CURRENT LOCAL-TEAM WORKFLOW (FLIP, default since 12/11; details runbook sec 5-6 + NK-NOTES):
  spec (Claude; ~10 s PROBE for anything comparing runs or testing a limit; name exact edge values) -> Qwen4 spec
  review inside its batch (spec + WHOLE functions it touches, "AT MOST 5, most serious first"; gpt-oss-64k medium as a
  2nd reviewer for BIG/high-stakes specs only, tune its prompt to cut false alarms) -> Claude fixes the spec -> Qwen4
  codes from the spec -> Qwen3.8 writes the proof FROM THE SPEC without reading the code (no file reads on 32K, write in
  parts) -> mutate.py planted bugs judge the proof (a miss = usually Claude's spec gap: add the check) -> install.
  ALL local work BATCHED BY MODEL (-KeepLoaded on every job but the last); the FULL suite (-CheckCmd) once, on the last
  job of a batch. Every brief ends with the SPEC PROBLEM line (linter enforces). The job watchdog kills doomed runs.
  The local team also writes TOOLS for Claude (linters, wrapper, watchdog) to remove variance. 'Don't suffer in
  silence': when the workflow gets bothersome, say so and brainstorm a fix. The Owner may ask 'how is the local setup
  going?': answer with an honest table.
HOUSEKEEPING (Owner 12/10): the CODE gets the same periodic care as the memory (economical to read and write, for a
  human AND for Claude, not overbuilt). One HOUSEKEEPING PASS = (a) memory audit + (b) code tidy: list old/unneeded
  tests, dead code, superseded *.CC1/*.SNAP1/*.TW copies, stray scripts, stale briefs/runs; table per item (keep /
  archive / delete + why); Owner OKs the list; deletions via the Owner's commit (frozen-test copies only after the code
  they guard is retired). WHEN: at each version boundary or when a file/folder feels hard to read; never mid-experiment.
- CO-AUTHOR (Owner 12/9: "we're a team"): EVERY commit command ends with
  -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>". Commits before 1d17f3b lack it; never rewrite history
  for it unless the Owner asks. "Sylas" = TEAM SYLAS (Owner + local team + all Claude-Project variants); no separate
  Qwen4 credit line. Cloud Council = brainstorm/research advisors, not contributors.
- JUNK (Owner 12/9): Claude may delete junk files (worker leftovers, stray scratch scripts) without asking; look first,
  say what went. Generated output folders go in .gitignore instead (gpu/snaps/, saves/, proofwork/).
- Owner setup note: start Unsloth Studio BEFORE Claude (the MCP link connects only at session start).

