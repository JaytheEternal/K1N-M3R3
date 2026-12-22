# PROJECTS helper (Claude, 12/16): tools/run-batch.ps1 for a Projects Remote Control thread. That session's PATH has
# no claude.cmd (no npm install on this PC), so put the PROJECTS/bin shim (-> the desktop app's bundled claude.exe) first.
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File PROJECTS/run-batch-rc.ps1 -Batch proofwork/batch-xxx.batch
# ONE BATCH AT A TIME (Owner 12/21; two at once crashed the GPU driver): exits 5 without starting while another batch runs.
# The lock is a named Windows mutex, not a file: Windows frees it when its owner dies, so a crash leaves nothing behind.
param([Parameter(Mandatory = $true)][string]$Batch)
try {
    $lock = New-Object System.Threading.Mutex($false, 'Global\KinmereLocalModelBatch')
    $mine = $lock.WaitOne(0)
}
catch [System.Threading.AbandonedMutexException] { $mine = $true }   # the last batch crashed; the lock is ours now
catch [UnauthorizedAccessException] { $mine = $false }   # held by a batch started as administrator
if (-not $mine) { 'BATCH STOP: another local-model batch is running (lock held). Start this one when it ends.'; exit 5 }
$code = 1
try {
    # The lock alone misses a runner that outlived its launcher, or one started by another launcher.
    $running = @(Get-CimInstance Win32_Process -Filter "Name like 'py%'" | Where-Object { $_.CommandLine -match 'run_batch\.py' })
    if ($running.Count) {
        "BATCH STOP: a batch runner is still running (pid $($running.ProcessId -join ', ')). Start this one when it ends."
        $code = 5
    } else {
        $env:Path = (Join-Path $PSScriptRoot 'bin') + ';' + $env:Path
        & (Join-Path (Split-Path $PSScriptRoot -Parent) 'tools/run-batch.ps1') -Batch $Batch
        if ($null -ne $LASTEXITCODE) { $code = $LASTEXITCODE }
    }
} finally { $lock.ReleaseMutex() }
exit $code
