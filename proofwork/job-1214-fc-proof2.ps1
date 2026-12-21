# launcher: FC-PROOF2 (fix job, retry ladder try 2), qwen4-128k autoloads. No -CheckCmd: the suite runs AFTER unload
# (12/14 lesson: the suite run with 128k still loaded fails on GPU memory).
$k = '<KINMERE>\.claude\worktrees\kinmere-fresh-session-e13eb4'
$env:UNSLOTH_API_KEY = [Environment]::GetEnvironmentVariable('UNSLOTH_API_KEY', 'User')
Set-Location $k
& "<CODER-BENCH>\prompts\run-job-priority.ps1" -Window KINMERE -PromptFile "$k\briefs\brief-FC-PROOF2.txt" -WorkDir "$k\proofwork\fc_wire" -Label kinmere-fc-proof2-qwen4 -Model qwen4-128k -MaxTurns 30 -TestCmd "python -B test_fc.py" -StallMinutes 14 -MaxMinutes 45 -Note "FC-PROOF2: fix C3 world, C6/C7 reference call, C10 note (retry ladder try 2)"
Write-Host "JOB exit $LASTEXITCODE"
