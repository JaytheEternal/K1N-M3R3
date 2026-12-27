# Gemini adversarial review: 2df5f95..HEAD

- Model: gemini-4-hydrogen (gemini-4-hydrogen)
- Range: `2df5f95..HEAD` paths: PROJECTS/agy
- Specs: none
- Tokens: prompt 5709, output 2212, thinking 15964, total 23885
- Finish: STOP, 299.7 s
- Date: 2026-12-26 20:48

---

**Verdict:** Not ready as-is. The launcher has real failure modes in branch/base setup (unvalidated `git fetch`, single-branch fetch, and a multiline regex bug on empty `BASE:`), process cleanup on timeout (`$p.Kill()` misses grandchild processes and can crash on `$p.ExitCode`), and a direct contradiction between `FOR-CLAUDE.md` and `README.md` over GPU checks in briefs; fix those before relying on unattended runs.

## Findings

1. **Major | Category 1 (Bug) | `PROJECTS/agy/run-agy.ps1:44-45`**
   - **What is wrong:**
     ```powershell
     if (-not $p.WaitForExit(($Minutes + 2) * 60000)) { $p.Kill(); 'AGY STOP: time ran out' }
     "EXIT $($p.ExitCode)"
     ```
     In Windows PowerShell 5.1 (.NET Framework 4.x), `$p.Kill()` only kills `agy.exe`, not child/grandchild processes it spawned, and `Kill()` is asynchronous. Reading `$p.ExitCode` immediately without `$p.WaitForExit()` can throw `InvalidOperationException`, and the timeout branch neither exits non-zero nor kills the process tree.
   - **Failure scenario:** A test run by AGY hangs; after `$Minutes + 2` minutes `$p.Kill()` kills `agy.exe`, the Python test process stays alive holding locks/files in `mail\tmp`, `"EXIT $($p.ExitCode)"` throws before quota/outbox/status output or `$lock.ReleaseMutex()`, and if it doesn't throw, the script exits `0` despite timing out.
   - **Confidence:** High.
   - **Smallest fix:** On timeout, run `taskkill /PID $($p.Id) /T /F 2>$null; $p.WaitForExit()`, set a timed-out flag, let the summary/cleanup run, and `exit 1`.

2. **Major | Category 1 (Bug) | `PROJECTS/agy/run-agy.ps1:23-27`**
   - **What is wrong:**
     ```powershell
     $m = [regex]::Match((Get-Content $file[0].FullName -Raw), '(?m)^BASE:\s*(\S+)')
     $base = if ($m.Success) { $m.Groups[1].Value } else { 'origin/main' }
     git -C $agy fetch -q origin main
     git -C $agy switch -q -c "agy/$name" --no-track $base
     ```
     Three issues: (a) `git fetch` exit code is ignored, so a failed fetch silently branches from stale `origin/main`; (b) only `origin main` is fetched, so `BASE: origin/<other>` or `BASE: main` uses stale refs; (c) `\s*` matches `\r\n`, so an empty `BASE:` line captures the first token of the next line (e.g., `TASK:`). Also, if the brief file is 0 bytes, `Get-Content -Raw` returns `$null` and `[regex]::Match` throws.
   - **Failure scenario:** Brief has `BASE:\r\nTASK: fix` or `BASE: origin/feature-x`, or network is down during `fetch`; `run-agy.ps1` either fails trying to create a branch from `TASK:` or silently starts AGY on a stale base commit.
   - **Confidence:** High.
   - **Smallest fix:** Guard empty file content (`"" + (Get-Content ... -Raw)`), use `(?m)^BASE:[ \t]*(\S+)`, fetch the remote ref when `$base -like 'origin/*'` (or `git fetch -q origin`), and check `if ($LASTEXITCODE -ne 0) { Stop-Run 'git fetch failed' }`.

3. **Major | Category 2 (Contradictory instructions) | `PROJECTS/agy/FOR-CLAUDE.md:24-26` vs `PROJECTS/agy/README.md:5,14-15,18`**
   - **What is wrong:** `FOR-CLAUDE.md` instructs Claude to put GPU checks in `ACCEPTANCE` (`Mark each GPU or CPU`, `GPU: yes/no, expected minutes`), while `README.md` rule 2 tells AGY `"run every check it lists"`, `Never` says `"Run anything that uses the GPU"`, and rule 5 says `"a rule and the brief disagree ... write mail\outbox\NNN-name.blocked.md ... and stop."`
   - **Failure scenario:** A brief following `FOR-CLAUDE.md`'s template includes a GPU acceptance check; AGY strictly follows `README.md` rules 2 + 5 + Never and immediately stops with `.blocked.md` instead of running the CPU checks and leaving the GPU check for Claude.
   - **Confidence:** High.
   - **Smallest fix:** In `PROJECTS/agy/README.md:5`, change `"run every check it lists"` to `"run every CPU check it lists (skip GPU checks; Claude runs those)"`.

4. **Minor | Category 1 (Bug) | `PROJECTS/agy/run-agy.ps1:15-27,52`**
   - **What is wrong:** `Stop-Run` calls `exit 1` and early exceptions skip `$lock.ReleaseMutex()` on line 52.
   - **Failure scenario:** Running `run-agy.ps1` twice in the same PowerShell session after a `Stop-Run` failure (e.g., dirty worktree) fails on the second run with `another AGY job is running` because the mutex was never released.
   - **Confidence:** High.
   - **Smallest fix:** Wrap lines 19–52 in `try { ... } finally { if ($mine) { try { $lock.ReleaseMutex() } catch {} }; $lock.Dispose() }`.

5. **Minor | Category 1 / Security | `PROJECTS/agy/run-agy.ps1:30,36`**
   - **What is wrong:** The env scrub `KEY|TOKEN|SECRET|PASS` misses variables like `GOOGLE_APPLICATION_CREDENTIALS`, `*CREDENTIAL*`, `*AUTH*`, `*PAT*`, `*COOKIE*`, `SSH_AUTH_SOCK`, and mutates the caller's environment if not launched in a subshell. In `settings.json`, `permissions.deny` blocks `.ssh`, but omits `.git-credentials`, `.gnupg`, and `$env:LOCALAPPDATA` / `$env:APPDATA` (where CLI sign-in tokens typically live) if `allowNonWorkspaceAccess = $false` has any tool gap.
   - **Failure scenario:** A credential variable like `GOOGLE_APPLICATION_CREDENTIALS` or `GH_PAT` survives into the child process environment (or an agent inspects `.git-credentials` if a tool bypasses workspace restriction).
   - **Confidence:** Medium (depends on `agy.exe` sandbox enforcement).
   - **Smallest fix:** Expand the regex to `KEY|TOKEN|SECRET|PASS|CREDENTIAL|AUTH|PAT|COOKIE|SSH_AUTH_SOCK` and add `.git-credentials` and `.gnupg` to `permissions.deny`.

6. **Minor | Category 1 (Stale state) | `PROJECTS/agy/run-agy.ps1:22,40,50`**
   - **What is wrong:** `mail/` is gitignored, so `git status --porcelain` does not catch leftover `mail\outbox\$name.done.md` or `.blocked.md` from a previously aborted/re-run brief of the same `$name`.
   - **Failure scenario:** Re-running a brief after deleting its branch without clearing `mail\outbox` causes AGY (told to stop when `.done.md` or `.blocked.md` is written) or line 50 to read stale output.
   - **Confidence:** High.
   - **Smallest fix:** Before starting `$exe`, stop if `mail\outbox\$name.done.md` or `.blocked.md` already exists (or remove/rename them).

## Untested paths
- Timeout branch (`$p.WaitForExit(...)` returning `$false`) in `PROJECTS/agy/run-agy.ps1:44-45` (not exercised; commit 1569a83/374f496 only mention brief 005 sandbox checks).
- Brief with explicit `BASE:` (or empty `BASE:`) in `PROJECTS/agy/run-agy.ps1:23-26`.
- Unclean `agy` worktree / missing brief / second concurrent `run-agy.ps1` invocation (`Stop-Run` + mutex paths, lines 16–27).
- Re-running after a failed run where `agy/$name` branch or `mail\outbox\$name.{done,blocked}.md` already exists.
- `AGY_EXE` env-var override and `$Model` / `$Minutes` non-default values (e.g., `-Minutes <= 0`).

## Questions for the author
1. Does `agy.exe usage` require any environment variable or only its local profile store, and does `agy.exe` need `settings.json`'s `permissions.deny` paths in forward-slash `C:/Users/...` format on Windows?
2. Is `run-agy.ps1` expected to exit non-zero when `$p.ExitCode -ne 0` or only on `AGY STOP:` failures?
3. Does `gpu/kin_tmp.py` honor `$env:KINMERE_TMP` unconditionally (since `README.md:20` still mentions `tests use gpu/kin_tmp.py` alongside `FOR-CLAUDE.md:13` saying `Test temp files go to mail\tmp`)?