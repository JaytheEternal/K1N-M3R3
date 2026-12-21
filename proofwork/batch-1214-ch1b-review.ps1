# launcher for proofwork/batch-1214-ch1b-review.batch: key into THIS process only, Qwen4-128k autoloads (64k unloaded first).
$k = '<KINMERE>\.claude\worktrees\kinmere-fresh-session-e13eb4'
$env:UNSLOTH_API_KEY = [Environment]::GetEnvironmentVariable('UNSLOTH_API_KEY', 'User')
Set-Location $k
python -B tools\run_batch.py proofwork\batch-1214-ch1b-review.batch
Write-Host "RUN_BATCH exit $LASTEXITCODE"
