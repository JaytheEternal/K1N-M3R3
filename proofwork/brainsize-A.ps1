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

# BRAIN-SIZE STUDY phase A (Owner OK 12/11 PM): S0 brains H16/H32/H48 x seeds 1-3, one sim year each on the recorder,
# Owner world (N=128, F=4, sun 6000, cap 450000, n0 5). H64 x 3 = runs/impact_b1_s* (bit-for-bit repeatable).
$busy = (Get-Content $bf | Select-Object -Skip 1 | Where-Object { $_.Trim() -ne '' })
if ($busy) { Write-Host "BUSY: $busy"; exit 3 }
$lab = 'kinmere-brainsize-A'
$since = & python $st
Add-BookLine "KINMERE | none (sim) | $since | ~+60 min | $lab"
Write-Host "BOOK $since $lab"
Set-Location "$k\gpu"
try {
    foreach ($s in 1, 2, 3) {
        foreach ($h in 16, 32, 48) {
            $n = "size_h$($h)_s$s"
            $t0 = Get-Date
            & python -B baseline_run.py --brains 1 --brain-H $h --seed $s --name $n --save-every 51600 | Select-Object -Last 1
            Write-Host ("RUN {0} exit {1} {2:N0} s" -f $n, $LASTEXITCODE, ((Get-Date) - $t0).TotalSeconds)
        }
    }
} finally { Remove-BookLine $lab; Write-Host "RELEASED $lab" }
Write-Host "PHASE A DONE"
