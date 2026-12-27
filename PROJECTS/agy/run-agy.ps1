# Run ONE brief with the Antigravity command line, in a fresh conversation, without its window (Claude, 12/26; Owner's choice).
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File PROJECTS/agy/run-agy.ps1 -Brief 004 [-Model ...] [-Minutes 20]
# It makes the branch agy/NNN-name, runs AGY with commands kept in its sandbox (no network, writes only in <KINMERE>-agy),
# and shows the result and the cost. Mode accept-edits + proceed-in-sandbox: leaving the sandbox is refused. Not --mode
# auto: on 12/26 it let AGY run commands outside the sandbox on its own judgment. It never commits, pushes or skips permissions: Claude reviews the changes on that branch, then commits.
# Google's terms, section 6 (read 12/26), allow the unmodified CLI in headless mode, also when another tool calls it.
# CPU jobs only: the sandbox blocks the GPU check, so Claude runs any GPU checks afterwards.
param([Parameter(Mandatory = $true)][string]$Brief, [string]$Model = 'gemini-4-hydrogen-medium', [int]$Minutes = 20)
$repo = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..'))
$agy = if ($repo -match '-agy$') { $repo } else { "$repo-agy" }
$main = $agy -replace '-agy$', ''
$exe = if ($env:AGY_EXE) { $env:AGY_EXE } else { [IO.Path]::GetFullPath((Join-Path $repo '..\..\..\Antigravity-CLI\agy.exe')) }
function Stop-Run($why) { "AGY STOP: $why"; exit 1 }
if (-not (Test-Path $exe)) { Stop-Run "no command line tool at $exe" }
$lock = New-Object System.Threading.Mutex($false, 'Global\KinmereAgyRun')
try { $mine = $lock.WaitOne(0) } catch [System.Threading.AbandonedMutexException] { $mine = $true }
if (-not $mine) { Stop-Run 'another AGY job is running' }
try {

$file = @(Get-ChildItem (Join-Path $agy 'mail\inbox') -File -Filter "$Brief*.md")
if ($file.Count -ne 1) { Stop-Run "$($file.Count) briefs match $Brief in mail\inbox" }
$name = $file[0].BaseName
if (git -C $agy status --porcelain) { Stop-Run 'the AGY folder has uncommitted changes: review and commit them first' }
$m = [regex]::Match([string](Get-Content $file[0].FullName -Raw), '(?m)^BASE:[ \t]*(\S+)')
$base = if ($m.Success) { $m.Groups[1].Value } else { 'origin/main' }
foreach ($k in 'done', 'blocked') { if (Test-Path (Join-Path $agy "mail\outbox\$name.$k.md")) { Stop-Run "mail\outbox already has $name.$k.md: move it or use a new number" } }
git -C $agy fetch -q origin
if ($LASTEXITCODE -ne 0) { Stop-Run 'git fetch failed, so the base could be old' }
git -C $agy switch -q -c "agy/$name" --no-track $base
if ($LASTEXITCODE -ne 0) { Stop-Run "could not make the branch agy/$name from $base" }

# No keys or passwords for the child process
Get-ChildItem env: | Where-Object { $_.Name -match 'KEY|TOKEN|SECRET|PASS|CREDENTIAL|AUTH|COOKIE|_PAT$' } | ForEach-Object { Remove-Item "env:$($_.Name)" -ErrorAction SilentlyContinue }
$log = Join-Path $agy 'mail\log'
New-Item -ItemType Directory -Force $log | Out-Null
$env:KINMERE_TMP = Join-Path $agy 'mail\tmp'   # test temp files stay inside the sandbox
New-Item -ItemType Directory -Force $env:KINMERE_TMP | Out-Null
$settings = @{ agentMode = 'accept-edits'; toolPermission = 'proceed-in-sandbox'; enableTerminalSandbox = $true; allowNonWorkspaceAccess = $false
    permissions = @{ deny = @("write_file($($main -replace '\\', '/'))", "read_file($($env:USERPROFILE -replace '\\', '/')/.ssh)", "read_file($($env:USERPROFILE -replace '\\', '/')/.gnupg)", "read_file($($env:USERPROFILE -replace '\\', '/')/.git-credentials)", 'command(regex:git (push|commit|switch|checkout|reset|clean|stash|merge|rebase|config)( .*)?)') } }
$setFile = Join-Path $log 'settings.json'
[IO.File]::WriteAllText($setFile, ($settings | ConvertTo-Json -Depth 5))

$before = & $exe usage
$say = "Read PROJECTS/agy/README.md, then do the brief mail/inbox/$name.md. Stop when mail/outbox/$name.done.md or .blocked.md is written."
$arg = "-p `"$say`" --mode accept-edits --sandbox --model $Model --settings `"$setFile`" --output-format json --print-timeout ${Minutes}m"
$p = Start-Process $exe $arg -WorkingDirectory $agy -NoNewWindow -PassThru -RedirectStandardOutput "$log\$name.json" -RedirectStandardError "$log\$name.err.txt"
$null = $p.Handle
if (-not $p.WaitForExit(($Minutes + 2) * 60000)) { $late = $true; 'AGY STOP: time ran out'; taskkill /PID $p.Id /T /F | Out-Null; $p.WaitForExit() }
"EXIT $($p.ExitCode)"
try { $r = Get-Content "$log\$name.json" -Raw | ConvertFrom-Json; "STATUS $($r.status), $([int]$r.duration_seconds) s, $($r.num_turns) turns, usage: $($r.usage | ConvertTo-Json -Compress)" } catch { 'no result envelope' }
Get-Content "$log\$name.err.txt" -Tail 15
"QUOTA before: $before"; "QUOTA after:  $(& $exe usage)"
foreach ($k in 'done', 'blocked') { $o = Join-Path $agy "mail\outbox\$name.$k.md"; if (Test-Path $o) { "--- $k"; Get-Content $o } }
'--- changed files'; git -C $agy status --short
if ($late) { exit 1 }
} finally { $lock.ReleaseMutex() }
