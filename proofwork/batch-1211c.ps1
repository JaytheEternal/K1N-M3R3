$k  = '<KINMERE>\.claude\worktrees\kinmere-fresh-session-e13eb4'
$bf = '<HANDOFFS>\GPU-BOOKING.md'
$j  = '<CODER-BENCH>\prompts\run-job.ps1'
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

Remove-BookLine 'kinmere-specreview-linters'
Write-Host "RELEASE kinmere-specreview-linters (hand-off to run-job)"
& $j -Window KINMERE -PromptFile "$k\briefs\brief-CODELINT-CODE.txt" -WorkDir "$k\proofwork\codelint" -Label tools-codelint-code-qwen4 -Model qwen4-64k -MaxTurns 35 -TestCmd "python -B code_lint.py --selftest" -StallMinutes 14 -MaxMinutes 40 -KeepLoaded -Note "code-clean linter (batch c 1/4)"
& $j -Window KINMERE -PromptFile "$k\briefs\brief-MEMLINT-CODE.txt" -WorkDir "$k\proofwork\memlint" -Label tools-memlint-code-qwen4 -Model qwen4-64k -MaxTurns 35 -TestCmd "python -B mem_lint.py --selftest" -StallMinutes 14 -MaxMinutes 40 -Note "memory linter (batch c 2/4, last Qwen4)"
& $j -Window KINMERE -PromptFile "$k\briefs\brief-CODELINT-PROOF.txt" -WorkDir "$k\proofwork\codelint" -Label tools-codelint-proof-qwen38 -Model qwen3.8-27b-32k -MaxTurns 30 -TestCmd "python -B test_code_lint.py" -StallMinutes 14 -MaxMinutes 45 -KeepLoaded -Note "code-clean linter proof from spec (batch c 3/4)"
& $j -Window KINMERE -PromptFile "$k\briefs\brief-MEMLINT-PROOF.txt" -WorkDir "$k\proofwork\memlint" -Label tools-memlint-proof-qwen38 -Model qwen3.8-27b-32k -MaxTurns 30 -TestCmd "python -B test_mem_lint.py" -StallMinutes 14 -MaxMinutes 45 -Note "memory linter proof from spec (batch c 4/4)"
Write-Host "BATCH C DONE"
