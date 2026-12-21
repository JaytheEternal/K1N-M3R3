# batch 12/13 c: Qwen4 cold load. BT-FIX (one-line parse fix, proof frozen) -> FB-PROOF2 (knife-edge check 9, unloads).
# Each next step is gated on a real test run here, not on the worker's word (job exit 0 = worker finished, NOT test passed).
$k = '<KINMERE>\.claude\worktrees\kinmere-fresh-session-e13eb4'
$j = '<CODER-BENCH>\prompts\run-job-priority.ps1'
$env:UNSLOTH_API_KEY = [Environment]::GetEnvironmentVariable('UNSLOTH_API_KEY', 'User')

& $j -Window KINMERE -PromptFile "$k\briefs\brief-BT-FIX.txt" -WorkDir "$k\proofwork\bt_code" -Label kinmere-bt-fix-qwen4 -Model qwen4-64k -MaxTurns 20 -TestCmd "python -B test_run_batch.py" -StallMinutes 14 -MaxMinutes 25 -FreezeTest "$k\proofwork\bt_code\test_run_batch.py" -KeepLoaded -Note "BT-FIX: no-JOB parse error (batch c 1/2)"

Push-Location "$k\proofwork\bt_code"
$out = & python -B test_run_batch.py 2>&1 | Out-String
Pop-Location
Write-Host "BATCH BT proof tail:" ($out.Trim() -split "`n" | Select-Object -Last 1)

& $j -Window KINMERE -PromptFile "$k\briefs\brief-FB-PROOF2.txt" -WorkDir "$k\proofwork\fb_proof" -Label kinmere-fb-proof2-qwen4 -Model qwen4-64k -MaxTurns 30 -TestCmd "python -B test_forest_gpu.py" -StallMinutes 14 -MaxMinutes 40 -AfterKeepLoaded -Note "FB-PROOF2: knife-edge check 9 (batch c 2/2, unloads)"
Write-Host "BATCH DONE"
