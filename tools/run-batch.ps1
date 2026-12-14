# run-batch.ps1 - the ONE launcher for every batch file (spec-GUARDS G3). Never copy a launcher per batch again.
# No typed paths: the repo root is the parent of this tools/ folder.
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File tools/run-batch.ps1 -Batch proofwork/batch-xxx.batch
param([Parameter(Mandatory = $true)][string]$Batch)
$root = Split-Path $PSScriptRoot -Parent
$env:UNSLOTH_API_KEY = [Environment]::GetEnvironmentVariable('UNSLOTH_API_KEY', 'User')
Set-Location $root
$log = $Batch -replace '\.batch$', '.log'
Write-Host "ROOT $root"
python -B (Join-Path $PSScriptRoot 'run_batch.py') $Batch 2>&1 | Tee-Object -FilePath $log
$code = $LASTEXITCODE
"RUN_BATCH exit $code" | Tee-Object -FilePath $log -Append
