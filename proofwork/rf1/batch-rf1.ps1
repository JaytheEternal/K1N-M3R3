# batch-rf1.ps1 - spec RF1 (recorder: food eaten -> eaten.csv): Qwen4 ONE slot, 2 jobs: code, proof.
# Each job goes through the proven coder-bench run-job.ps1 (booking, lint, run, check, after-run, release).
# Qwen4 stays loaded between jobs (-KeepLoaded); the LAST job unloads. The proof is skipped when the code job failed,
# and then Qwen4 is unloaded. Log: batch-rf1.log.
$here = '<KINMERE>\.claude\worktrees\kinmere-fresh-session-e13eb4\proofwork\rf1'
$gpu = '<KINMERE>\.claude\worktrees\kinmere-fresh-session-e13eb4\gpu'
$rj = '<CODER-BENCH>\prompts\run-job.ps1'
$log = Join-Path $here 'batch-rf1.log'
$prevCode = 0
$needUnload = $false
$jobs = @(
    @('RF1-CODE', 'python -B ../proofwork/rf1/smoke_rf1.py', 25, 15),
    @('RF1-PROOF', 'python -B test_recorder_eaten.py', 50, 40)
)
function Unload-Ours([string]$why) {
    # key only in this process variable, never printed
    $key = [Environment]::GetEnvironmentVariable('UNSLOTH_API_KEY', 'User')
    try {
        $hd = @{ Authorization = "Bearer $key" }
        $st = Invoke-RestMethod 'http://127.0.0.1:8888/api/inference/status' -Headers $hd -TimeoutSec 10
        if ($st.model_identifier) {
            $body = ConvertTo-Json @{ model_path = $st.model_identifier }
            Invoke-RestMethod -Method Post 'http://127.0.0.1:8888/api/inference/unload' -Headers $hd -ContentType 'application/json' -Body $body -TimeoutSec 60 | Out-Null
            Add-Content -LiteralPath $log -Value "UNLOAD $why $($st.model_identifier)"
        }
    } catch {
        Add-Content -LiteralPath $log -Value "UNLOAD $why failed: $($_.Exception.Message)"
    } finally {
        $key = $null; $hd = $null
    }
}
for ($i = 0; $i -lt $jobs.Count; $i++) {
    $name = $jobs[$i][0]
    $cmd = $jobs[$i][1]
    $label = 'kin-' + $name.ToLower() + '-1'
    $args2 = @{
        Window = 'KINMERE'; PromptFile = (Join-Path $here "brief-$name.txt"); WorkDir = $gpu
        Label = $label; Model = 'qwen4-64k'; Role = 'coder'; MaxTurns = $jobs[$i][2]; StallMinutes = 10
        MaxMinutes = $jobs[$i][3]; TestCmd = $cmd; CheckCmd = $cmd; Note = "RF1 food eaten $name (Qwen4, 1 slot)"
    }
    if ($i -lt $jobs.Count - 1) { $args2.KeepLoaded = $true }
    if ($i -gt 0 -and $prevCode -ne 0) {
        Add-Content -LiteralPath $log -Value "SKIP ${name} and the rest: previous job exit $prevCode"
        $needUnload = $true
        break
    }
    $stamp = & python <CODER-BENCH>\prompts\stamp.py
    Add-Content -LiteralPath $log -Value "$stamp START $name $label"
    $out = & $rj @args2 *>&1 | ForEach-Object { "$_" }
    $code = $LASTEXITCODE
    $prevCode = $code
    $out | Add-Content -LiteralPath $log
    $stamp = & python <CODER-BENCH>\prompts\stamp.py
    Add-Content -LiteralPath $log -Value "$stamp END $name exit $code"
    if ($code -eq 3 -or $code -eq 4 -or $code -eq 5) {
        Add-Content -LiteralPath $log -Value "$stamp BATCH STOPPED at $name (exit ${code}: busy / Studio down / lint)"
        if ($i -gt 0 -and $code -ne 5) {
            Add-Content -LiteralPath $log -Value "NOT UNLOADED: exit $code means another window may own the loaded model now - Claude checks by hand"
        }
        if ($i -gt 0 -and $code -eq 5) { Unload-Ours 'after lint stop' }
        break
    }
}
if ($needUnload) { Unload-Ours 'after skip' }
Add-Content -LiteralPath $log -Value 'BATCH DONE'
