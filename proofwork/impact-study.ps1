# IMPACT STUDY v0.5: brains 0 vs 1, Owner world (N=128, sun 6000, cap 450000, n0 5, F=4), H=64, 1 sim year (51,600 steps).
# Numbers: seeds 1,2,3 x both arms on the recorder (baseline_run.py). Pictures: seed 1 x both arms on timelapse.py
# (frame every 1200 steps = 44 frames, ends exactly at the year end) + side-by-side pair. GPU booked as KINMERE, no model.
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
$lab = 'kinmere-impact-study'
$since = & python $st
Add-BookLine "KINMERE | none (sim) | $since | ~+60 min | $lab"
Write-Host "BOOK $since $lab"
Set-Location "$k\gpu"
try {
    foreach ($s in 1, 2, 3) {
        foreach ($b in 0, 1) {
            $n = "impact_b$($b)_s$s"
            $t0 = Get-Date
            & python -B baseline_run.py --brains $b --seed $s --name $n --save-every 51600 | Select-Object -Last 2
            Write-Host ("RUN {0} exit {1} {2:N0} s" -f $n, $LASTEXITCODE, ((Get-Date) - $t0).TotalSeconds)
        }
    }
    foreach ($b in 0, 1) {
        $t0 = Get-Date
        & python -B timelapse.py --brains $b --seed 1 --steps 51600 --every 1200 --out "$k\saves\impact_study\tl_b$($b)_s1" | Select-Object -Last 2
        Write-Host ("TL b{0} exit {1} {2:N0} s" -f $b, $LASTEXITCODE, ((Get-Date) - $t0).TotalSeconds)
    }
    & python -B timelapse.py --pair "$k\saves\impact_study\tl_b0_s1" "$k\saves\impact_study\tl_b1_s1" --out "$k\saves\impact_study\pair_s1" --labels "baseline (no brains)" "brains H64" | Select-Object -Last 1
    Write-Host "PAIR exit $LASTEXITCODE"
} finally {
    Remove-BookLine $lab
    Write-Host "RELEASE $lab"
}
Write-Host "IMPACT STUDY DONE"
