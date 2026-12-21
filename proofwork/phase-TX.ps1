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

# FREE TAXIS TEST (Claude Science code review 1a; Owner OK 12/13 ~2:30 AM): no-brain Owner world, taxis_gain 0, seeds 1-3,
# one sim year each (compare with runs/impact_b0_s1..3 at taxis 0.5). No gpu/ code change (proofwork/run_taxis.py).
$busy = (Get-Content $bf | Select-Object -Skip 1 | Where-Object { $_.Trim() -ne '' })
if ($busy) { Write-Host "BUSY: $busy"; exit 3 }
$lab = 'kinmere-taxis-test'
$since = & python $st
Add-BookLine "KINMERE | none (sim) | $since | ~+30 min | $lab"
Write-Host "BOOK $since $lab"
Set-Location "$k"
try {
    foreach ($s in 1, 2, 3) {
        $t0 = Get-Date
        & python -B proofwork\run_taxis.py --seed $s --taxis 0.0 | Select-Object -Last 1
        $stamp = & python $st
        Write-Host ("{3} RUN tx0_s{0} exit {1} {2:N0} s" -f $s, $LASTEXITCODE, ((Get-Date) - $t0).TotalSeconds, $stamp)
    }
} finally { Remove-BookLine $lab; Write-Host "RELEASED $lab" }
Write-Host "TAXIS TEST DONE"
