# launcher: CH-CODE (chem_world.py, spec CH1 file 1), qwen4-128k autoloads. No -CheckCmd: the suite runs AFTER unload
# (12/14 lesson: the suite run with 128k still loaded fails on GPU memory).
$k = '<KINMERE>\.claude\worktrees\kinmere-fresh-session-e13eb4'
$env:UNSLOTH_API_KEY = [Environment]::GetEnvironmentVariable('UNSLOTH_API_KEY', 'User')
Set-Location $k
& "<CODER-BENCH>\prompts\run-job-priority.ps1" -Window KINMERE -PromptFile "$k\briefs\brief-CH-CODE.txt" -WorkDir "$k\proofwork\ch_code" -Label kinmere-ch-code-qwen4 -Model qwen4-128k -MaxTurns 40 -TestCmd "python -B chem_world.py --selftest" -StallMinutes 14 -MaxMinutes 60 -Note "CH-CODE: chemistry gains, preset, calibration maths (spec CH1)"
Write-Host "JOB exit $LASTEXITCODE"
