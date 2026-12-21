# 12/14 CH1 chemistry JOB spec review (spec-CH1-SKETCH + code excerpts). Model loaded beforehand via MCP. Key into THIS process only.
$k = '<KINMERE>\.claude\worktrees\kinmere-fresh-session-e13eb4'
$rc = '<CODER-BENCH>\prompts\tools\review_call.py'
$env:UNSLOTH_API_KEY = [Environment]::GetEnvironmentVariable('UNSLOTH_API_KEY', 'User')
Set-Location $k
python -B $rc --model qwen4-64k --prompt-file reviews\spec-CH1-job-review-prompt.txt --max-tokens 30000 --reasoning-effort medium --timeout 2400 --out reviews\spec-CH1-job-review.txt
Write-Host "SPEC-CH1 JOB review exit $LASTEXITCODE"
