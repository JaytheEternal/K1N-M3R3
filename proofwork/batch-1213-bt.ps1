# batch 12/13 BT: follows batch-1213-fb (Qwen4 still loaded = ours). BT-CODE (batch tool) -> BT-PROOF (spec-only, unloads).
# BT-PROOF only runs if the real dry run of example.batch prints the expected plan (checked here, not trusted).
$k = '<KINMERE>\.claude\worktrees\kinmere-fresh-session-e13eb4'
$j = '<CODER-BENCH>\prompts\run-job-priority.ps1'
$env:UNSLOTH_API_KEY = [Environment]::GetEnvironmentVariable('UNSLOTH_API_KEY', 'User')

& $j -Window KINMERE -PromptFile "$k\briefs\brief-BT-CODE.txt" -WorkDir "$k\proofwork\bt_code" -Label kinmere-bt-code-qwen4 -Model qwen4-64k -MaxTurns 40 -TestCmd "python -B run_batch.py example.batch --dry-run" -StallMinutes 14 -MaxMinutes 50 -KeepLoaded -AfterKeepLoaded -Note "BT-CODE: batch tool run_batch.py (batch 4/5)"

Push-Location "$k\proofwork\bt_code"
$out = & python -B run_batch.py example.batch --dry-run 2>&1 | Out-String
Pop-Location
Write-Host "BATCH dry-run tail:" ($out.Trim() -split "`n" | Select-Object -Last 1)
if ($out -notmatch 'PLAN 4 steps, 2 jobs, model qwen4-64k') {
    Write-Host "BATCH STOP: BT-CODE dry run not OK; BT-PROOF skipped (model left loaded: unload it)"
    exit 3
}
Copy-Item "$k\proofwork\bt_code\run_batch.py", "$k\proofwork\bt_code\book.py" "$k\proofwork\bt_proof\" -Force

& $j -Window KINMERE -PromptFile "$k\briefs\brief-BT-PROOF.txt" -WorkDir "$k\proofwork\bt_proof" -Label kinmere-bt-proof-qwen4 -Model qwen4-64k -MaxTurns 35 -TestCmd "python -B test_run_batch.py" -StallMinutes 14 -MaxMinutes 50 -AfterKeepLoaded -Note "BT-PROOF: spec-only proof of run_batch (batch 5/5, unloads)"
Write-Host "BATCH DONE"
