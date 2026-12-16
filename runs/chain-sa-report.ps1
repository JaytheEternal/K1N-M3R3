Set-Location "<DEV-ROOT>\Documents\deepseek-harness\Kinmere\.claude\worktrees\kinmere-phase-c2-analysis-277842"
powershell -NoProfile -ExecutionPolicy Bypass -File tools/run-review.ps1 -Prompt reviews/task-SA-REPORT-review-prompt.txt -Out reviews/task-SA-REPORT-review.txt -Tokens 60000 *> runs\wrap-review-task-sa-report.log
$r = (Get-Content reviews\task-SA-REPORT-review.txt -Raw).Trim()
if ($r -eq 'TASKS OK') {
    powershell -NoProfile -ExecutionPolicy Bypass -File tools/run-batch.ps1 -Batch proofwork/batch-1215-sa-report.batch *> runs\wrap-sa-report.log
    "batch exit=$LASTEXITCODE"
} else { "NOT RUN: review has findings" }
