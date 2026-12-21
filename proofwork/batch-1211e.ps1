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

# batch 12/11 e: KEEP + NOW linter features. Qwen4 codes both (old proofs = regression, FROZEN), Qwen3.8 proves both from the spec.
Remove-BookLine 'kinmere-specreview-keepnow'
$j = '<CODER-BENCH>\prompts\run-job.ps1'
& $j -Window KINMERE -PromptFile "$k\briefs\brief-KEEP-CODE.txt" -WorkDir "$k\proofwork\keep" -Label tools-keep-code-qwen4 -Model qwen4-64k -MaxTurns 25 -TestCmd "python -B test_code_lint.py" -FreezeTest "$k\proofwork\keep\test_code_lint.py" -StallMinutes 10 -MaxMinutes 25 -KeepLoaded -Note "code_lint keep list (batch e 1/4)"
& $j -Window KINMERE -PromptFile "$k\briefs\brief-NOW-CODE.txt" -WorkDir "$k\proofwork\now" -Label tools-now-code-qwen4 -Model qwen4-64k -MaxTurns 25 -TestCmd "python -B test_mem_lint.py" -FreezeTest "$k\proofwork\now\test_mem_lint.py" -StallMinutes 10 -MaxMinutes 25 -Note "mem_lint --now-check (batch e 2/4)"
& $j -Window KINMERE -PromptFile "$k\briefs\brief-KEEP-PROOF.txt" -WorkDir "$k\proofwork\keep" -Label tools-keep-proof-qwen38 -Model qwen3.8-27b-32k -MaxTurns 30 -TestCmd "python -B test_code_lint_keep.py" -StallMinutes 14 -MaxMinutes 30 -KeepLoaded -Note "keep list proof from the spec (batch e 3/4)"
& $j -Window KINMERE -PromptFile "$k\briefs\brief-NOW-PROOF.txt" -WorkDir "$k\proofwork\now" -Label tools-now-proof-qwen38 -Model qwen3.8-27b-32k -MaxTurns 30 -TestCmd "python -B test_mem_lint_now.py" -StallMinutes 14 -MaxMinutes 30 -Note "now-check proof from the spec (batch e 4/4)"
Write-Host "BATCH E DONE"
