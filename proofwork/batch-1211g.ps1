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

# batch 12/11 g: BIGGER BRAINS (H up to 128). Qwen4 codes from the reviewed spec (KeepLoaded), Qwen3.8 proves from the spec.
Remove-BookLine 'kinmere-specreview-big'
$j = '<CODER-BENCH>\prompts\run-job.ps1'
& $j -Window KINMERE -PromptFile "$k\briefs\brief-BIG-CODE.txt" -WorkDir "$k\gpu" -Label sim-big-code-qwen4 -Model qwen4-64k -MaxTurns 25 -TestCmd "python -B brain.py --selftest" -StallMinutes 10 -MaxMinutes 25 -KeepLoaded -Note "brains up to H128: workgroup + scratch arrays follow H (batch g 1/2)"
& $j -Window KINMERE -PromptFile "$k\briefs\brief-BIG-PROOF.txt" -WorkDir "$k\gpu" -Label sim-big-proof-qwen38 -Model qwen3.8-27b-32k -MaxTurns 30 -TestCmd "python -B test_brain_big.py" -StallMinutes 14 -MaxMinutes 30 -Note "bigger brains proof from the spec (batch g 2/2)"
Write-Host "BATCH G DONE"
