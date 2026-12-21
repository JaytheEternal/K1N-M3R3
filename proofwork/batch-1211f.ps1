# batch 12/11 f: Qwen4 fixes the bug the independent NOW proof found (proof FROZEN: the coder cannot edit its judge)
$k = '<KINMERE>\.claude\worktrees\kinmere-fresh-session-e13eb4'
$j = '<CODER-BENCH>\prompts\run-job.ps1'
& $j -Window KINMERE -PromptFile "$k\briefs\brief-NOW-FIX.txt" -WorkDir "$k\proofwork\now" -Label tools-now-fix-qwen4 -Model qwen4-64k -MaxTurns 20 -TestCmd "python -B test_mem_lint_now.py" -FreezeTest "$k\proofwork\now\test_mem_lint_now.py" -StallMinutes 10 -MaxMinutes 20 -Note "mem_lint now_check missing step 3 (no git HEAD) found by proof check 10 (batch f 1/1)"
Write-Host "BATCH F DONE"
