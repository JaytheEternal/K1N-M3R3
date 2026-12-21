# batch 12/11 d: Qwen4 fixes the two bugs the independent proofs found (proofs FROZEN: the coder cannot edit its judge)
$k = '<KINMERE>\.claude\worktrees\kinmere-fresh-session-e13eb4'
$j = '<CODER-BENCH>\prompts\run-job.ps1'
& $j -Window KINMERE -PromptFile "$k\briefs\brief-CODELINT-FIX.txt" -WorkDir "$k\proofwork\codelint" -Label tools-codelint-fix-qwen4 -Model qwen4-64k -MaxTurns 20 -TestCmd "python -B test_code_lint.py" -FreezeTest "$k\proofwork\codelint\test_code_lint.py" -StallMinutes 10 -MaxMinutes 20 -KeepLoaded -Note "code linter COPY base in the same folder (batch d 1/2)"
& $j -Window KINMERE -PromptFile "$k\briefs\brief-MEMLINT-FIX.txt" -WorkDir "$k\proofwork\memlint" -Label tools-memlint-fix-qwen4 -Model qwen4-64k -MaxTurns 20 -TestCmd "python -B test_mem_lint.py" -FreezeTest "$k\proofwork\memlint\test_mem_lint.py" -StallMinutes 10 -MaxMinutes 20 -Note "memory linter --also None crash (batch d 2/2)"
Write-Host "BATCH D DONE"
