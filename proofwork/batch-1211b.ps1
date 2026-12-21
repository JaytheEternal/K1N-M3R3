# batch 12/11 b: Qwen4 (watchdog compact fix, unlimited watchdog re-review, MP4) then Qwen3.8 (watchdog proof, timelapse proof + full suite)
$k  = '<KINMERE>\.claude\worktrees\kinmere-fresh-session-e13eb4'
$j  = '<CODER-BENCH>\prompts\run-job.ps1'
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

# ---- Qwen4 batch ----
& $j -Window KINMERE -PromptFile "$k\briefs\brief-WATCHDOG-COMPACT-CODE.txt" -WorkDir "$k\proofwork\watchdog" -Label tools-watchdog-compact-code-qwen4 -Model qwen4-64k -MaxTurns 30 -TestCmd "python -B job_watchdog.py --selftest" -StallMinutes 14 -MaxMinutes 30 -KeepLoaded -Note "watchdog: compacting = FATAL (batch b 1/5)"

$lab = 'kinmere-watchdog-rereview-qwen4'
$since = & python $st
Add-BookLine "KINMERE | qwen4-64k | $since | ~+5 min | $lab"
Write-Host "BOOK KINMERE | qwen4-64k | $since | $lab"
$env:UNSLOTH_API_KEY = [Environment]::GetEnvironmentVariable('UNSLOTH_API_KEY', 'User')
& python -B '<CODER-BENCH>\prompts\tools\review_call.py' --model qwen4-64k --prompt-file "$k\proofwork\review-watchdog-ORIGINAL-prompt.txt" --max-tokens 12000 --timeout 1800 --out "$k\proofwork\review-watchdog-qwen4-out.txt"
Write-Host "REVIEW exit $LASTEXITCODE"
$env:UNSLOTH_API_KEY = $null
Remove-BookLine $lab
Write-Host "RELEASE $lab"

& $j -Window KINMERE -PromptFile "$k\briefs\brief-V5E-MP4-CODE.txt" -WorkDir "$k\gpu" -Label kinmere-V5E-mp4-code-qwen4 -Model qwen4-64k -MaxTurns 30 -TestCmd "python -B timelapse.py --selftest" -StallMinutes 14 -MaxMinutes 30 -Note "V5E mp4 option (batch b 3/5, last Qwen4)"

# ---- Qwen3.8 batch (probe: thinking cap via inherited env; the runner does not set or clear it) ----
$env:MAX_THINKING_TOKENS = '8000'
& $j -Window KINMERE -PromptFile "$k\briefs\brief-WATCHDOG-COMPACT-PROOF.txt" -WorkDir "$k\proofwork\watchdog" -Label tools-watchdog-compact-proof-qwen38 -Model qwen3.8-27b-32k -MaxTurns 25 -TestCmd "python -B test_job_watchdog.py" -StallMinutes 14 -MaxMinutes 40 -KeepLoaded -Note "watchdog compacting proof check10 (batch b 4/5; MAX_THINKING_TOKENS 8000 probe)"
& $j -Window KINMERE -PromptFile "$k\briefs\brief-V5E-TIMELAPSE-PROOF.txt" -WorkDir "$k\gpu" -Label kinmere-V5E-timelapse-proof2-qwen38 -Model qwen3.8-27b-32k -MaxTurns 35 -TestCmd "python -B test_timelapse.py" -StallMinutes 14 -MaxMinutes 50 -CheckCmd "python -B run_checks.py" -Note "V5E timelapse + mp4 proof RERUN (batch b 5/5, full suite; MAX_THINKING_TOKENS 8000 probe)"
$env:MAX_THINKING_TOKENS = $null
Write-Host "BATCH B DONE"
