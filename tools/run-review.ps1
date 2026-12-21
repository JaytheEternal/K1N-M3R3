# run-review.ps1 - ONE Qwen4 review, the way review-1214-ch1.ps1 worked (spec-GUARDS G3). No typed paths: the repo
# root is the parent of this tools/ folder, so a copy in another worktree uses ITS OWN root.
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File tools/run-review.ps1 -Prompt reviews/x-review-prompt.txt -Out reviews/x-review.txt
param(
    [Parameter(Mandatory = $true)][string]$Prompt,
    [Parameter(Mandatory = $true)][string]$Out,
    [int]$Tokens = 30000,
    [ValidateSet('low', 'medium', 'high')][string]$Effort = 'medium',
    [int]$Timeout = 2400,
    [string]$Model = 'qwen4-128k',
    [switch]$KeepLoaded,
    [int]$WaitMax = 120,
    [string]$Window = 'KINMERE'
)
$root = Split-Path $PSScriptRoot -Parent
$ws = if ($env:KINMERE_WORKSPACE) { $env:KINMERE_WORKSPACE } else { [IO.Path]::GetFullPath((Join-Path $root '..\..')) }
$rc = Join-Path $ws 'coder-bench\prompts\tools\review_call.py'
$env:UNSLOTH_API_KEY = [Environment]::GetEnvironmentVariable('UNSLOTH_API_KEY', 'User')
Set-Location $root
$log = $Out + '.log'
Write-Host "ROOT $root"
$book = Join-Path $PSScriptRoot 'book.py'
# Wait while OTHER windows hold the GPU (same foreign-line rule as run_batch.py: tools/book.py), then book our own line.
python -B $book wait $Window --max-min $WaitMax --poll 30 2>&1 | Tee-Object -FilePath $log
if ($LASTEXITCODE -ne 0) {
    "REVIEW NOT RUN: GPU still booked by another window after $WaitMax min (no line of ours was added)" | Tee-Object -FilePath $log -Append
    "REVIEW exit 3" | Tee-Object -FilePath $log -Append
    exit 3
}
$stem = [IO.Path]::GetFileNameWithoutExtension($Prompt)
$since = python -B (Join-Path $PSScriptRoot 'book.py') stamp
$bookLine = "$Window | $Model | $since | ~+$([int][Math]::Ceiling($Timeout / 60)) min | kinmere-review-$stem"
$booked = $false
$code = 1
try {
    python -B $book add $bookLine | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "book add exit $LASTEXITCODE" }
    $booked = $true
    "BOOK $bookLine" | Tee-Object -FilePath $log -Append
    python -B $rc --model $Model --prompt-file $Prompt --max-tokens $Tokens --reasoning-effort $Effort --timeout $Timeout --out $Out 2>&1 | Tee-Object -FilePath $log -Append
    $code = $LASTEXITCODE
} catch {
    "REVIEW NOT RUN: $($_.Exception.Message)" | Tee-Object -FilePath $log -Append
} finally {
    if ($booked) {
        python -B $book del $bookLine | Out-Null
        "RELEASE $bookLine" | Tee-Object -FilePath $log -Append
    }
}
# Unload after the review (12/14 slip: a model left loaded made the next batch's job wrapper report BUSY and stop).
if (-not $KeepLoaded) {
    try {
        $hd = @{ Authorization = "Bearer $($env:UNSLOTH_API_KEY)" }
        $st = Invoke-RestMethod 'http://127.0.0.1:8888/api/inference/status' -Headers $hd -TimeoutSec 10
        $body = ConvertTo-Json @{ model_path = $st.model_identifier }
        Invoke-RestMethod -Method Post 'http://127.0.0.1:8888/api/inference/unload' -Headers $hd -ContentType 'application/json' -Body $body -TimeoutSec 60 | Out-Null
        "UNLOADED $($st.model_identifier)" | Tee-Object -FilePath $log -Append
    } catch { "UNLOAD FAILED: $($_.Exception.Message)" | Tee-Object -FilePath $log -Append }
}
"REVIEW exit $code" | Tee-Object -FilePath $log -Append
