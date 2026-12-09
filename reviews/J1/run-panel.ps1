# J1 review panel (DeadLeagueBot method). Qwen4 = one question per call (the copy already loaded, 64K);
# other families get the all-questions prompt.txt. Mirrors local-agent-pilot\bK\reviewK3\run-panel.ps1.
$env:UNSLOTH_API_KEY = [Environment]::GetEnvironmentVariable("UNSLOTH_API_KEY", "User")
$rc = "<DEV-ROOT>\Documents\coder-bench\prompts\tools\review_call.py"
$d = "<DEV-ROOT>\Documents\deepseek-harness\Kinmere\reviews\J1"
foreach ($q in "Q1","Q2","Q3","Q4") {
  $t0 = Get-Date
  python -X utf8 -B $rc --model "unsloth/Qwen4-35B-A3B-GGUF" --prompt-file "$d\prompt-$q.txt" --max-tokens 12000 --timeout 1800 --out "$d\review-qwen4-$q.txt"
  "qwen4 $q exit $LASTEXITCODE $([int]((Get-Date) - $t0).TotalSeconds) s"
}
$t0 = Get-Date
python -X utf8 -B $rc --model gpt-oss-64k --reasoning-effort medium --prompt-file "$d\prompt.txt" --max-tokens 12000 --timeout 1800 --out "$d\review-gptoss-medium.txt"
"gptoss exit $LASTEXITCODE $([int]((Get-Date) - $t0).TotalSeconds) s"
$t0 = Get-Date
python -X utf8 -B $rc --model gemma4-12b-64k --prompt-file "$d\prompt.txt" --max-tokens 16000 --timeout 1800 --out "$d\review-gemma4.txt"
"gemma4 exit $LASTEXITCODE $([int]((Get-Date) - $t0).TotalSeconds) s"
$t0 = Get-Date
python -X utf8 -B $rc --model ministral-3-8b-32k --prompt-file "$d\prompt.txt" --max-tokens 4000 --out "$d\review-ministral.txt"
"ministral exit $LASTEXITCODE $([int]((Get-Date) - $t0).TotalSeconds) s"
"PANEL J1 DONE"
