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

# PHASE C RE-RUN WITH FOOD EATEN (spec RF1 eaten.csv; same settings, so log.csv must equal the first batch byte for
# byte = a free determinism check). Original header: PHASE C (spec-S1 section G + pre-run amendments 12/12 6:40 PM; Owner asked for the runs 12/12 ~6:40 PM while away):
# S1-H64, S1-H96, S0-H64 x seeds 1-3, all brain_gain 90, one sim year each, Owner world (N 128, sun 6000, cap 450000,
# n0 5), saves at days 4/8/12. Seeds outermost so a stopped batch still has balanced arms.
$busy = (Get-Content $bf | Select-Object -Skip 1 | Where-Object { $_.Trim() -ne '' })
if ($busy) { Write-Host "BUSY: $busy"; exit 3 }
$lab = 'kinmere-phase-C2'
$since = & python $st
Add-BookLine "KINMERE | none (sim) | $since | ~+120 min | $lab"
Write-Host "BOOK $since $lab"
Set-Location "$k\gpu"
try {
    foreach ($s in 1, 2, 3) {
        foreach ($arm in @(@('s1', 64, 1), @('s1', 96, 1), @('s0', 64, 0))) {
            $n = "cr_$($arm[0])_h$($arm[1])_s$s"
            $t0 = Get-Date
            & python -B baseline_run.py --brains 1 --brain-H $arm[1] --brain-gain 90 --brain-senses $arm[2] --seed $s --name $n --save-every 51600 | Select-Object -Last 1
            $stamp = & python $st
            Write-Host ("{3} RUN {0} exit {1} {2:N0} s" -f $n, $LASTEXITCODE, ((Get-Date) - $t0).TotalSeconds, $stamp)
        }
    }
} finally { Remove-BookLine $lab; Write-Host "RELEASED $lab" }
Write-Host "PHASE C2 DONE"
