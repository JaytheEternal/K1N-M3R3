$k  = '<KINMERE>\.claude\worktrees\kinmere-fresh-session-e13eb4'
$bf = '<HANDOFFS>\GPU-BOOKING.md'
$st = '<CODER-BENCH>\prompts\stamp.py'
function Add-BookLine([string]$line) {
    $b = [IO.File]::ReadAllBytes($bf)
    $t = [Text.Encoding]::UTF8.GetString($b)
    if ($t.Length -gt 0 -and $t[0] -eq [char]0xFEFF) { $t = $t.Substring(1) }
    if (-not $t.EndsWith("`r`n")) { $t += "`r`n" }
    $t += $line + "`r`n"
    [IO.File]::WriteAllText($bf, $t, (New-Object Text.UTF8Encoding($true)))
}
function Remove-BookLine([string]$label) {
    $b = [IO.File]::ReadAllBytes($bf)
    $t = [Text.Encoding]::UTF8.GetString($b)
    if ($t.Length -gt 0 -and $t[0] -eq [char]0xFEFF) { $t = $t.Substring(1) }
    $keep = ($t -split "`r`n") | Where-Object { $_ -notlike "*| $label" }
    [IO.File]::WriteAllText($bf, ($keep -join "`r`n"), (New-Object Text.UTF8Encoding($true)))
}

# Docket 1-3 (Owner OK 12/13 3:41 AM): competition test (spec CT1: followers 10/50/90 %, 2 seeds), then the whole-world
# smell gains 0 / 0.1 / 0.25 / 0.5 x 3 seeds with per-day ledger (mechanism check + gentler gains). No-brain, 1 year each.
$busy = (Get-Content $bf | Select-Object -Skip 1 | Where-Object { $_.Trim() -ne '' })
if ($busy) { Write-Host "BUSY: $busy"; exit 3 }
$lab = 'kinmere-competition-test'
$since = & python $st
Add-BookLine "KINMERE | none (sim) | $since | ~+45 min | $lab"
Write-Host "BOOK $since $lab"
Set-Location "$k"
$jobs = @()
foreach ($s in 1, 2) { foreach ($f in 1, 5, 9) { $jobs += ,@('--mode', 'compete', '--follow', "$f", '--seed', "$s") } }
foreach ($g in '0.0', '0.5', '0.25', '0.1') { foreach ($s in 1, 2, 3) { $jobs += ,@('--mode', 'world', '--taxis', $g, '--seed', "$s") } }
try {
    foreach ($j in $jobs) {
        $t0 = Get-Date
        & python -B proofwork\run_ct.py @j | Select-Object -Last 1
        $stamp = & python $st
        Write-Host ("{3} RUN {0} exit {1} {2:N0} s" -f ($j -join ' '), $LASTEXITCODE, ((Get-Date) - $t0).TotalSeconds, $stamp)
    }
} finally { Remove-BookLine $lab; Write-Host "RELEASED $lab" }
Write-Host "PHASE CT DONE"
