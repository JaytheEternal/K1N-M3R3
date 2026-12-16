Set-Location "<DEV-ROOT>\Documents\deepseek-harness\Kinmere\.claude\worktrees\kinmere-phase-c2-analysis-277842"
powershell -NoProfile -ExecutionPolicy Bypass -File tools/run-review.ps1 -Prompt reviews/task-SA-RUN-review-prompt.txt -Out reviews/task-SA-RUN-review.txt -Tokens 60000 *> runs\wrap-review-task-sa-run.log
$r = (Get-Content reviews\task-SA-RUN-review.txt -Raw).Trim()
if ($r -eq 'TASKS OK') {
    powershell -NoProfile -ExecutionPolicy Bypass -File tools/run-batch.ps1 -Batch proofwork/batch-1215-sa-run.batch *> runs\wrap-sa-run.log
    "batch exit=$LASTEXITCODE"
} else { "NOT RUN: review has findings" }
