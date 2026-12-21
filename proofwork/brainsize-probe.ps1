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

$busy = (Get-Content $bf | Select-Object -Skip 1 | Where-Object { $_.Trim() -ne '' })
if ($busy) { Write-Host "BUSY: $busy"; exit 3 }
$lab = 'kinmere-brainsize-probe'
$since = & python $st
Add-BookLine "KINMERE | none (sim probe) | $since | ~+5 min | $lab"
Write-Host "BOOK $since $lab"
try {
    foreach ($h in 16, 32, 48, 64) {
        & python -B "$k\proofwork\brain_size_probe.py" --H $h | Select-Object -Last 1
    }
} finally { Remove-BookLine $lab; Write-Host "RELEASED $lab" }
