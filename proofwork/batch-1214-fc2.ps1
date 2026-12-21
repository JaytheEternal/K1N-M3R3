# launcher for proofwork/batch-1214-fc2.batch: key into THIS process only, Qwen4 already loaded by the spec review.
$k = '<KINMERE>\.claude\worktrees\kinmere-fresh-session-e13eb4'
$env:UNSLOTH_API_KEY = [Environment]::GetEnvironmentVariable('UNSLOTH_API_KEY', 'User')
Set-Location $k
python -B tools\run_batch.py proofwork\batch-1214-fc2.batch --after-keep-loaded
Write-Host "RUN_BATCH exit $LASTEXITCODE"
