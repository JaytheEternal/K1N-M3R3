# Track A + B spec reviews, ONE each (runbook 1A step 3), via the template launcher (unloads after each). No typed paths.
$r = Join-Path (Split-Path $PSScriptRoot -Parent) 'tools\run-review.ps1'
foreach ($k in 'CH1B', 'BV2') {
    powershell -NoProfile -ExecutionPolicy Bypass -File $r -Prompt "reviews/spec-$k-review-prompt.txt" -Out "reviews/spec-$k-review.txt"
}
Write-Host "TRACK REVIEWS DONE"
