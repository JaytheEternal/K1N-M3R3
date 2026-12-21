# launcher: CH-PROOF2 (real push cases + savegame guard), qwen4-128k autoloads. No -CheckCmd: the suite runs AFTER unload
# (12/14 lesson: the suite run with 128k still loaded fails on GPU memory).
$k = '<KINMERE>\.claude\worktrees\kinmere-fresh-session-e13eb4'
$env:UNSLOTH_API_KEY = [Environment]::GetEnvironmentVariable('UNSLOTH_API_KEY', 'User')
Set-Location $k
& "<CODER-BENCH>\prompts\run-job-priority.ps1" -Window KINMERE -PromptFile "$k\briefs\brief-CH-PROOF2.txt" -WorkDir "$k\proofwork\ch_wire" -Label kinmere-ch-proof2-qwen4 -Model qwen4-128k -MaxTurns 30 -TestCmd "python -B test_ch.py" -StallMinutes 14 -MaxMinutes 45 -Note "CH-PROOF2: G3/G4 push cases were all zero + savegame tmpdir bug (8 planted bugs missed)"
Write-Host "JOB exit $LASTEXITCODE"
