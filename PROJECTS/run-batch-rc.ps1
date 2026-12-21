# PROJECTS helper (Claude, 12/16): tools/run-batch.ps1 for a Projects Remote Control thread. That session's PATH has
# no claude.cmd (no npm install on this PC), so put the PROJECTS/bin shim (-> the desktop app's bundled claude.exe) first.
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File PROJECTS/run-batch-rc.ps1 -Batch proofwork/batch-xxx.batch
param([Parameter(Mandatory = $true)][string]$Batch)
$env:Path = (Join-Path $PSScriptRoot 'bin') + ';' + $env:Path
& (Join-Path (Split-Path $PSScriptRoot -Parent) 'tools/run-batch.ps1') -Batch $Batch
exit $LASTEXITCODE
