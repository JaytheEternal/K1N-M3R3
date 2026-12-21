# batch-proof2.ps1 - shared tools PROOF add-on batch (T1 PREFIX case, T5 case 10d, T3 proof parts 3-6): Qwen4 ONE slot.
# Each job goes through the proven coder-bench run-job.ps1 (booking, lint, run, check, after-run, release).
# Qwen4 stays loaded between jobs (-KeepLoaded); the LAST job unloads. T3-PROOF3 is skipped when T3-PROOF2 failed. Log: batch-proof2.log.
$here = '<KINMERE>\.claude\worktrees\kinmere-fresh-session-e13eb4\proofwork\shared-tools'
$rj = '<CODER-BENCH>\prompts\run-job.ps1'
$log = Join-Path $here 'batch-proof2.log'
$prevCode = 0
$jobs = @(
    @('T1-PROOF2', 'python -B test_brief_make.py'),
    @('T5-PROOF2', 'python -B test_run_job_priority.py'),
    @('T3-PROOF2', 'python -B test_test_check.py'),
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
    if ($name -eq 'T3-PROOF3' -and $prevCode -ne 0) {
        Add-Content -LiteralPath $log -Value "SKIP T3-PROOF3: T3-PROOF2 exit $prevCode (no runner to extend)"
        continue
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
Add-Content -LiteralPath $log -Value 'BATCH DONE'
