# batch 12/13 FB: Qwen4 stays loaded. FB-CODE (GPU forest pass) -> FB-PROOF (spec-only proof); then BT-CODE (batch tool) or Claude unloads.
# FB-PROOF only runs if FB-CODE's selftest really prints FB SELFTEST OK (checked here, not trusted from the worker).
$k = '<KINMERE>\.claude\worktrees\kinmere-fresh-session-e13eb4'
$j = '<CODER-BENCH>\prompts\run-job-priority.ps1'
$env:UNSLOTH_API_KEY = [Environment]::GetEnvironmentVariable('UNSLOTH_API_KEY', 'User')

& $j -Window KINMERE -PromptFile "$k\briefs\brief-FB-CODE.txt" -WorkDir "$k\proofwork\fb_code" -Label kinmere-fb-code-qwen4 -Model qwen4-64k -MaxTurns 40 -TestCmd "python -B forest_gpu.py --selftest" -StallMinutes 14 -MaxMinutes 60 -KeepLoaded -AfterKeepLoaded -Note "FB-CODE: GPU forest pass == forest_ref (batch 2/3)"

Push-Location "$k\proofwork\fb_code"
$out = & python -B forest_gpu.py --selftest 2>&1 | Out-String
Pop-Location
Write-Host "BATCH selftest tail:" ($out.Trim() -split "`n" | Select-Object -Last 2)
if ($out -notmatch 'FB SELFTEST OK') {
    Write-Host "BATCH STOP: FB-CODE selftest not OK; FB-PROOF skipped (model left loaded: unload it)"
    exit 3
}
Copy-Item "$k\proofwork\fb_code\forest.wgsl", "$k\proofwork\fb_code\forest_gpu.py" "$k\proofwork\fb_proof\" -Force

& $j -Window KINMERE -PromptFile "$k\briefs\brief-FB-PROOF.txt" -WorkDir "$k\proofwork\fb_proof" -Label kinmere-fb-proof-qwen4 -Model qwen4-64k -MaxTurns 30 -TestCmd "python -B test_forest_gpu.py" -StallMinutes 14 -MaxMinutes 45 -KeepLoaded -AfterKeepLoaded -Note "FB-PROOF: spec-only proof of forest_gpu (batch 3/4; BT-CODE next, else Claude unloads)"
Write-Host "BATCH DONE"
