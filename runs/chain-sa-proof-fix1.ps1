Set-Location "<DEV-ROOT>\Documents\deepseek-harness\Kinmere\.claude\worktrees\kinmere-phase-c2-analysis-277842"
powershell -NoProfile -ExecutionPolicy Bypass -File tools/run-review.ps1 -Prompt reviews/task-SA-PROOF-FIX1-review-prompt.txt -Out reviews/task-SA-PROOF-FIX1-review.txt -Tokens 60000 *> runs\wrap-review-task-sa-proof-fix1.log
$r = (Get-Content reviews\task-SA-PROOF-FIX1-review.txt -Raw).Trim()
if ($r -eq 'TASKS OK') {
    powershell -NoProfile -ExecutionPolicy Bypass -File tools/run-batch.ps1 -Batch proofwork/batch-1215-sa-proof-fix1.batch *> runs\wrap-sa-proof-fix1.log
    "batch exit=$LASTEXITCODE"
} else { "NOT RUN: review has findings" }
