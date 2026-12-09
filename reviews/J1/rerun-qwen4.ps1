# Rerun of the two EMPTY Qwen4 answers (Q1, Q4) with a bigger token budget (diagnoser setting 30000).
$env:UNSLOTH_API_KEY = [Environment]::GetEnvironmentVariable("UNSLOTH_API_KEY", "User")
$rc = "<DEV-ROOT>\Documents\coder-bench\prompts\tools\review_call.py"
$d = "<DEV-ROOT>\Documents\deepseek-harness\Kinmere\reviews\J1"
foreach ($q in "Q1","Q4") {
  $t0 = Get-Date
  python -X utf8 -B $rc --model "unsloth/Qwen4-35B-A3B-GGUF" --prompt-file "$d\prompt-$q.txt" --max-tokens 30000 --timeout 2400 --out "$d\review-qwen4-$q.txt"
  "qwen4 $q (30K) exit $LASTEXITCODE $([int]((Get-Date) - $t0).TotalSeconds) s"
}
"RERUN DONE"
