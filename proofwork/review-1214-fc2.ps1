# 12/14 FC spec review retry: medium reasoning (the 30000-token try spent everything thinking). Key into THIS process only.
$k = '<KINMERE>\.claude\worktrees\kinmere-fresh-session-e13eb4'
$rc = '<CODER-BENCH>\prompts\tools\review_call.py'
$env:UNSLOTH_API_KEY = [Environment]::GetEnvironmentVariable('UNSLOTH_API_KEY', 'User')
Set-Location $k
python -B $rc --model qwen4-64k --prompt-file reviews\spec-FC-review-prompt.txt --max-tokens 30000 --reasoning-effort medium --timeout 2400 --out reviews\spec-FC-review.txt
Write-Host "SPEC-FC review exit $LASTEXITCODE"
