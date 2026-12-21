# batch-1212.ps1 - shared tools build batch (spec SHARED-TOOLS v2): Qwen4 ONE slot, code jobs first, then proofs.
# Each job goes through the proven coder-bench run-job.ps1 (booking, lint, run, check, after-run, release).
# Qwen4 stays loaded between jobs (-KeepLoaded); the LAST job unloads. Results: batch-1212.log in this folder.
$here = '<KINMERE>\.claude\worktrees\kinmere-fresh-session-e13eb4\proofwork\shared-tools'
$rj = '<CODER-BENCH>\prompts\run-job.ps1'
$log = Join-Path $here 'batch-1212.log'
$jobs = @(
    @('T2-CODE', 'python -B smoke_t2.py'),
    @('T1-CODE', 'python -B smoke_t1.py'),
    @('T5-CODE', 'python -B smoke_t5.py'),
    @('T2-PROOF', 'python -B test_brief_fix.py'),
    @('T1-PROOF', 'python -B test_brief_make.py'),
    @('T5-PROOF', 'python -B test_run_job_priority.py')
)
for ($i = 0; $i -lt $jobs.Count; $i++) {
    $name = $jobs[$i][0]
    $cmd = $jobs[$i][1]
    $label = 'kin-st-' + $name.ToLower() + '-1'
    $args2 = @{
        Window = 'KINMERE'; PromptFile = (Join-Path $here "briefs\brief-$name.txt"); WorkDir = $here
        Label = $label; Model = 'qwen4-64k'; Role = 'coder'; MaxTurns = 40; StallMinutes = 8; MaxMinutes = 40
        TestCmd = $cmd; CheckCmd = $cmd; Note = "shared tools $name (Qwen4, 1 slot)"
    }
    if ($i -lt $jobs.Count - 1) { $args2.KeepLoaded = $true }
    $stamp = & python <CODER-BENCH>\prompts\stamp.py
    Add-Content -LiteralPath $log -Value "$stamp START $name $label"
    $out = & $rj @args2 *>&1 | ForEach-Object { "$_" }
    $code = $LASTEXITCODE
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
