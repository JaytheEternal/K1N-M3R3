param([int]$Noise = 127, [int]$Const = 0, [int]$Shift = 10, [int[]]$Seeds = @(1, 2, 3, 4, 5, 6, 7, 8), [switch]$Smoke)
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

# Brain gate (runs/brain_gate/GATE.md; Owner OK 12/13 4:49 AM + Claude Science consult 03). Paired arms s1 / scr per seed.
$busy = (Get-Content $bf | Select-Object -Skip 1 | Where-Object { $_.Trim() -ne '' })
if ($busy) { Write-Host "BUSY: $busy"; exit 3 }
$lab = if ($Smoke) { 'kinmere-brain-gate-smoke' } else { 'kinmere-brain-gate' }
$since = & python $st
$eta = if ($Smoke) { '~+5 min' } else { "~+$(10 * $Seeds.Count) min" }
Add-BookLine "KINMERE | none (sim) | $since | $eta | $lab"
Write-Host "BOOK $since $lab"
Set-Location "$k"
$set = @('--noise', "$Noise", '--const', "$Const", '--shift', "$Shift")
try {
    if ($Smoke) {
        $out = "$env:TEMP\kinmere-bg-smoke"
        & python -B proofwork\run_bg.py --arm s1 --seed 1 --days 0.25 --sample 300 --out $out @set
        Write-Host "SMOKE exit $LASTEXITCODE"
    } else {
        foreach ($s in $Seeds) {
            foreach ($arm in 's1', 'scr') {
                $t0 = Get-Date
                & python -B proofwork\run_bg.py --arm $arm --seed $s @set | Select-Object -Last 1
                $stamp = & python $st
                Write-Host ("{3} RUN {0} s{1} exit {2} {4:N0} s" -f $arm, $s, $LASTEXITCODE, $stamp, ((Get-Date) - $t0).TotalSeconds)
            }
        }
    }
} finally { Remove-BookLine $lab; Write-Host "RELEASED $lab" }
Write-Host "PHASE BG DONE"
