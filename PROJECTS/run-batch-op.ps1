# PROJECTS helper (Claude, 12/16): run a Kinmere batch with UNSLOTH_API_KEY taken from 1Password, never printed.
# Same as tools/run-batch.ps1, except the key comes from the 1Password Environment "App Production Environment"
# through `op run` instead of the Windows user variable. The child drops every other secret from that Environment,
# so the local model's tools only ever see UNSLOTH_API_KEY.
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File PROJECTS/run-batch-op.ps1 -Batch proofwork/batch-xxx.batch
param([Parameter(Mandatory = $true)][string]$Batch, [switch]$Child)
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root
if (-not $Child) {
    op run --environment <1PASSWORD-ENV-ID> -- powershell -NoProfile -ExecutionPolicy Bypass -File $PSCommandPath -Batch $Batch -Child
    exit $LASTEXITCODE
}
foreach ($n in 'BOT_TOKEN','RIOT_API_KEY','SPOTIFY_CLIENT_ID','SPOTIFY_SECRET_KEY','STEAM_API_KEY','MODAL_TOKEN',
        'MODAL_TOKEN_ID','MODAL_TOKEN_SECRET','KAGGLE_API_KEY','YOUTUBE_CLIENT_ID','YOUTUBE_CLIENT_SECRET',
        'YOUTUBE_ORG_CLIENT_ID','YOUTUBE_ORG_CLIENT_SECRET','YOUTUBE_CHANNEL_ID') {
    Remove-Item "env:$n" -ErrorAction SilentlyContinue
}
if (-not $env:UNSLOTH_API_KEY) { 'BATCH STOP: UNSLOTH_API_KEY not loaded from 1Password'; exit 4 }
$log = $Batch -replace '\.batch$', '.log'
python -B (Join-Path $root 'tools/run_batch.py') $Batch 2>&1 | Tee-Object -FilePath $log
exit $LASTEXITCODE
