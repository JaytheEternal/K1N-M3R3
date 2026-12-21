# 4 code reviews, ONE PER CHANGE (Owner rule), each a fresh load (run-review.ps1 unloads after each). No typed paths.
$r = Join-Path (Split-Path $PSScriptRoot -Parent) 'tools\run-review.ps1'
foreach ($k in 'RB', 'BM', 'WC', 'PF') {
    powershell -NoProfile -ExecutionPolicy Bypass -File $r -Prompt "reviews/code-GUARD-$k-review-prompt.txt" -Out "reviews/code-GUARD-$k-review.txt"
}
Write-Host "CODE REVIEWS DONE"
