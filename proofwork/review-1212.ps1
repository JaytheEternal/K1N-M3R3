# 12/12: Qwen4 spec reviews, one booking: S1 sense stage + shared tools (T5/T2/T1). Busy check: an IDLE line is free.
$k  = '<KINMERE>\.claude\worktrees\kinmere-fresh-session-e13eb4'
$bf = '<HANDOFFS>\GPU-BOOKING.md'
$st = '<CODER-BENCH>\prompts\stamp.py'
$rc = '<CODER-BENCH>\prompts\tools\review_call.py'
function Add-BookLine([string]$line) {
    $b = [IO.File]::ReadAllBytes($bf)
    $t = [Text.Encoding]::UTF8.GetString($b)
    if ($t.Length -gt 0 -and $t[0] -eq [char]0xFEFF) { $t = $t.Substring(1) }
    if (-not $t.EndsWith("`r`n")) { $t += "`r`n" }
    $t += $line + "`r`n"
    [IO.File]::WriteAllText($bf, $t, (New-Object Text.UTF8Encoding($true)))
}
function Remove-BookLine([string]$label) {
    $b = [IO.File]::ReadAllBytes($bf)
    $t = [Text.Encoding]::UTF8.GetString($b)
    if ($t.Length -gt 0 -and $t[0] -eq [char]0xFEFF) { $t = $t.Substring(1) }
    $keep = ($t -split "`r`n") | Where-Object { $_ -notlike "*| $label" }
    [IO.File]::WriteAllText($bf, ($keep -join "`r`n"), (New-Object Text.UTF8Encoding($true)))
}

$busy = (Get-Content $bf | Select-Object -Skip 1 | Where-Object { $_.Trim() -ne '' -and $_ -notmatch 'IDLE since|idle until' })   # Owner 12/12: an IDLE line = GO; Kinmere has priority
if ($busy) { Write-Host "BUSY: $busy"; exit 3 }
$lab = 'kinmere-specreview-1212'
$since = & python $st
Add-BookLine "KINMERE | qwen4-64k | $since | ~+25 min | $lab"
Write-Host "BOOK $since $lab"
$env:UNSLOTH_API_KEY = [Environment]::GetEnvironmentVariable('UNSLOTH_API_KEY', 'User')
try {
    foreach ($n in @('s1', 'tools')) {
        & python -B $rc --model qwen4-64k --prompt-file "$k\proofwork\review-$n-prompt.txt" --max-tokens 12000 --timeout 1800 --out "$k\proofwork\review-$n-qwen4-out.txt"
        Write-Host "REVIEW $n exit $LASTEXITCODE"
    }
} finally {
    $env:UNSLOTH_API_KEY = $null
    Remove-BookLine $lab
    Write-Host "RELEASED $lab (Claude unloads Qwen4 next via MCP)"
}
