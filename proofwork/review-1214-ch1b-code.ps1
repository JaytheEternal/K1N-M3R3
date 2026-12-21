# CH1b code reviews, ONE PER CHANGE (runbook 1A step 5), via the template launcher (unloads after each). No typed paths.
$r = Join-Path (Split-Path $PSScriptRoot -Parent) 'tools\run-review.ps1'
foreach ($k in 'CODE', 'PROOF') {
    powershell -NoProfile -ExecutionPolicy Bypass -File $r -Prompt "reviews/code-CH1B-$k-review-prompt.txt" -Out "reviews/code-CH1B-$k-review.txt"
}
Write-Host "CH1B CODE REVIEWS DONE"
