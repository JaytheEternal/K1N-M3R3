# batch-proof3.ps1 - T3 finish: code fix skip_names, proof fixture fix, proof parts 5-6: Qwen4 ONE slot.
# Each job goes through the proven coder-bench run-job.ps1 (booking, lint, run, check, after-run, release).
# Qwen4 stays loaded between jobs (-KeepLoaded); the LAST job unloads. A job is skipped when the job before it failed. Log: batch-proof3.log.
$here = '<KINMERE>\.claude\worktrees\kinmere-fresh-session-e13eb4\proofwork\shared-tools'
$rj = '<CODER-BENCH>\prompts\run-job.ps1'
$log = Join-Path $here 'batch-proof3.log'
$prevCode = 0
$needUnload = $false
$jobs = @(
    @('T3-FIX2', 'python -B smoke_t3.py'),
    @('T3-PROOF2B', 'python -B test_test_check.py'),
    @('T3-PROOF3', 'python -B test_test_check.py')
)
for ($i = 0; $i -lt $jobs.Count; $i++) {
    $name = $jobs[$i][0]
    $cmd = $jobs[$i][1]
    $label = 'kin-st-' + $name.ToLower() + '-1'
    $args2 = @{
        Window = 'KINMERE'; PromptFile = (Join-Path $here "fix\brief-$name.txt"); WorkDir = $here
        Label = $label; Model = 'qwen4-64k'; Role = 'coder'; MaxTurns = 40; StallMinutes = 8; MaxMinutes = 35
        TestCmd = $cmd; CheckCmd = $cmd; Note = "shared tools $name (Qwen4, 1 slot)"
    }
    if ($i -lt $jobs.Count - 1) { $args2.KeepLoaded = $true }
    if ($name -ne 'T3-FIX2' -and $prevCode -ne 0) {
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
        if ($i -gt 0 -and $code -eq 5) {
            # lint stop: nobody else involved, the previous job kept OUR Qwen4 loaded: unload it (key only in this process)
            $key = [Environment]::GetEnvironmentVariable('UNSLOTH_API_KEY', 'User')
            try {
                $hd = @{ Authorization = "Bearer $key" }
                $st = Invoke-RestMethod 'http://127.0.0.1:8888/api/inference/status' -Headers $hd -TimeoutSec 10
                if ($st.model_identifier) {
                    $body = ConvertTo-Json @{ model_path = $st.model_identifier }
                    Invoke-RestMethod -Method Post 'http://127.0.0.1:8888/api/inference/unload' -Headers $hd -ContentType 'application/json' -Body $body -TimeoutSec 60 | Out-Null
                    Add-Content -LiteralPath $log -Value "UNLOAD $($st.model_identifier)"
                }
            } catch {
                Add-Content -LiteralPath $log -Value "UNLOAD failed: $($_.Exception.Message)"
            } finally {
                $key = $null; $hd = $null
            }
        }
        break
    }
}
if ($needUnload) {
    # the job before the skip kept OUR Qwen4 loaded (-KeepLoaded) and released its booking line: unload it
    $key = [Environment]::GetEnvironmentVariable('UNSLOTH_API_KEY', 'User')
    try {
        $hd = @{ Authorization = "Bearer $key" }
        $st = Invoke-RestMethod 'http://127.0.0.1:8888/api/inference/status' -Headers $hd -TimeoutSec 10
        if ($st.model_identifier) {
            $body = ConvertTo-Json @{ model_path = $st.model_identifier }
            Invoke-RestMethod -Method Post 'http://127.0.0.1:8888/api/inference/unload' -Headers $hd -ContentType 'application/json' -Body $body -TimeoutSec 60 | Out-Null
            Add-Content -LiteralPath $log -Value "UNLOAD after skip $($st.model_identifier)"
        }
    } catch {
        Add-Content -LiteralPath $log -Value "UNLOAD after skip failed: $($_.Exception.Message)"
    } finally {
        $key = $null; $hd = $null
    }
}
Add-Content -LiteralPath $log -Value 'BATCH DONE'
