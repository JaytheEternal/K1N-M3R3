# launcher: FC-PROOF3 (add C12), qwen4-128k autoloads. No -CheckCmd: the suite runs AFTER unload
# (12/14 lesson: the suite run with 128k still loaded fails on GPU memory).
$k = '<KINMERE>\.claude\worktrees\kinmere-fresh-session-e13eb4'
$env:UNSLOTH_API_KEY = [Environment]::GetEnvironmentVariable('UNSLOTH_API_KEY', 'User')
Set-Location $k
& "<CODER-BENCH>\prompts\run-job-priority.ps1" -Window KINMERE -PromptFile "$k\briefs\brief-FC-PROOF3.txt" -WorkDir "$k\proofwork\fc_wire" -Label kinmere-fc-proof3-qwen4 -Model qwen4-128k -MaxTurns 20 -TestCmd "python -B test_fc.py" -StallMinutes 14 -MaxMinutes 30 -Note "FC-PROOF3: add C12 world-level overflow (planted bug missed)"
Write-Host "JOB exit $LASTEXITCODE"
