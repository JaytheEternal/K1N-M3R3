# run-job.ps1 - one-command wrapper for a local-agent job: book the GPU in GPU-BOOKING.md, run the worker, run a check, call after-run, release the booking, unload the model.
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File run-job.ps1 -Window KINTEST -PromptFile C:\work\brief.txt -WorkDir C:\work -Label job-x -Model qwen4-32k
# It prints Write-Host lines (BUSY, STUDIO DOWN, BOOK, RUN, CHECK, AFTER-RUN, RELEASE, UNLOAD, JOB <Label> DONE exit <code>) and exits 0/1/3/4/5.
# 5 = the brief failed coder-bench\tools\brief_lint.py (checked FIRST: nothing booked, nothing run; -SkipLint to override).
param(
    [Parameter(Mandatory = $true)][string]$Window,
    [Parameter(Mandatory = $true)][string]$PromptFile,
    [Parameter(Mandatory = $true)][string]$WorkDir,
    [Parameter(Mandatory = $true)][string]$Label,
    [Parameter(Mandatory = $true)][string]$Model,
    [string]$Role = 'coder',
    [int]$MaxTurns = 30,
    [string]$TestCmd = '',
    [int]$StallMinutes = 6,
    [int]$MaxMinutes = 20,
    [string]$CheckCmd = '',
    [string]$Note = '',
    [string]$TestFile = '',
    [string]$ApprovedTest = '',
    [switch]$KeepLoaded,
    [switch]$NoStudio,
    [switch]$DryRun,
    [string]$RunnerScript = '<CODER-BENCH>\prompts\run-local-agent.ps1',
    [string]$AfterRunScript = '<CODER-BENCH>\prompts\after-run.ps1',
    [string]$BookingFile = '<HANDOFFS>\GPU-BOOKING.md',
    [string]$StudioUrl = 'http://127.0.0.1:8888',
    [string]$RunsCsv = '<DSH> Outputs\local-agent\runs.csv',
    [string]$LintScript = '<CODER-BENCH>\tools\brief_lint.py',
    [switch]$SkipLint,
    # -FreezeTest <fixed test>: copied BEFORE the run; after it, a changed test = exit 1 (and after-run's hash check)
    [string]$FreezeTest = '',
    [string]$FreezeDir = '<DSH> Outputs\local-agent'
)

$script:bomChecked = $false
$script:hadBom = $false

function Read-Booking {
    $bytes = [IO.File]::ReadAllBytes($BookingFile)
    $hasBom = ($bytes.Length -ge 3 -and $bytes[0] -eq 0xEF -and $bytes[1] -eq 0xBB -and $bytes[2] -eq 0xBF)
    if (-not $script:bomChecked) {
        $script:bomChecked = $true
        $script:hadBom = $hasBom
    }
    if ($hasBom) {
        $text = [Text.Encoding]::UTF8.GetString($bytes, 3, $bytes.Length - 3)
    } else {
        $text = [Text.Encoding]::UTF8.GetString($bytes)
    }
    $result = @()
    foreach ($ln in ($text -split "`r`n|`n")) {
        if ($ln -ne '') { $result += $ln }
    }
    return $result
}

function Write-Booking {
    param([string[]]$Lines)
    $text = ($Lines -join "`r`n") + "`r`n"
    $bytes = (New-Object Text.UTF8Encoding($false)).GetBytes($text)
    if ($script:hadBom) {
        $out = New-Object byte[] ($bytes.Length + 3)
        $out[0] = 0xEF
        $out[1] = 0xBB
        $out[2] = 0xBF
        [Array]::Copy($bytes, 0, $out, 3, $bytes.Length)
        [IO.File]::WriteAllBytes($BookingFile, $out)
    } else {
        [IO.File]::WriteAllBytes($BookingFile, $bytes)
    }
}

if (-not $SkipLint) {
    $lintArgs = @('-B', $LintScript, $PromptFile, '--model', $Model, '--workdir', $WorkDir)
    if ($TestCmd) { $lintArgs += @('--testcmd', $TestCmd) }
    $lintOut = & python @lintArgs 2>&1
    $lintCode = $LASTEXITCODE
    foreach ($ln in @($lintOut)) { Write-Host "LINT $ln" }
    if ($lintCode -ne 0) {
        Write-Host "JOB $Label DONE exit 5"
        exit 5
    }
}
if ($FreezeTest -and -not (Test-Path -LiteralPath $FreezeTest)) {
    Write-Host "FREEZE MISSING $FreezeTest"
    Write-Host "JOB $Label DONE exit 5"
    exit 5
}
$lines = Read-Booking
$others = @()
foreach ($ln in $lines) {
    if ($ln.StartsWith("$Window |")) { continue }
    if ($ln.StartsWith('#')) { continue }
    if ($ln.Contains(' | ')) { $others += $ln }
}
if ($others.Count -gt 0) {
    foreach ($o in $others) { Write-Host "BUSY $o" }
    Write-Host "JOB $Label DONE exit 3"
    exit 3
}
if (-not $NoStudio) {
    $key = [Environment]::GetEnvironmentVariable('UNSLOTH_API_KEY', 'User')
    $hd = @{ Authorization = "Bearer $key" }
    try {
        Invoke-RestMethod "$StudioUrl/api/inference/status" -Headers $hd -TimeoutSec 10 | Out-Null
    } catch {
        Write-Host "STUDIO DOWN $($_.Exception.Message)"
        Write-Host "JOB $Label DONE exit 4"
        exit 4
    }
}
$since = Get-Date -Format 'M/d h:mm tt'
$end = (Get-Date).AddMinutes($MaxMinutes + 5).ToString('h:mm tt')
$bookLine = "$Window | $Model | $since | ~$end | $Label"
if ($DryRun) {
    Write-Host "DRY book: $bookLine"
    Write-Host "DRY run: $RunnerScript $Label $Model"
    Write-Host "DRY check: $CheckCmd"
    Write-Host "DRY after-run: release $Window"
    Write-Host "DRY unload"
    if ($FreezeTest) { Write-Host "DRY freeze: $FreezeTest" }
    Write-Host "JOB $Label DONE exit 0"
    exit 0
}
$keep = @()
foreach ($ln in $lines) {
    if (-not $ln.StartsWith("$Window |")) { $keep += $ln }
}
$keep += $bookLine
Write-Booking -Lines $keep
Write-Host "BOOK $bookLine"
$frozen = ''
if ($FreezeTest) {
    $frozen = Join-Path $FreezeDir ("$Label.frozen" + [IO.Path]::GetExtension($FreezeTest))
    Copy-Item -LiteralPath $FreezeTest -Destination $frozen -Force
    Write-Host "FREEZE $FreezeTest -> $frozen"
}
$runExit = 0
$checkWord = 'none'
try {
    $global:LASTEXITCODE = 0
    # the real runner never calls exit: its exit code is in the runs.csv row it appends (fakes use exit instead)
    $csvBefore = 0
    if (Test-Path -LiteralPath $RunsCsv) { $csvBefore = @(Import-Csv -LiteralPath $RunsCsv | Where-Object { $_.label -eq $Label }).Count }
    try {
        & $RunnerScript -PromptFile $PromptFile -WorkDir $WorkDir -Label $Label -Role $Role -Model $Model -MaxTurns $MaxTurns -TestCmd $TestCmd -StallMinutes $StallMinutes -MaxMinutes $MaxMinutes
        $runExit = $LASTEXITCODE
        if (Test-Path -LiteralPath $RunsCsv) {
            $rows = @(Import-Csv -LiteralPath $RunsCsv | Where-Object { $_.label -eq $Label })
            if ($rows.Count -gt $csvBefore -and "$($rows[-1].exit)" -match '^-?\d+$') { $runExit = [int]$rows[-1].exit }
        }
    } catch {
        $runExit = 99
        Write-Host "RUN crashed: $($_.Exception.Message)"
    }
    Write-Host "RUN exit $runExit"
    if (-not $CheckCmd) {
        Write-Host "CHECK none"
    } else {
        Push-Location $WorkDir
        $out = cmd.exe /c "$CheckCmd 2>&1"
        $code = $LASTEXITCODE
        Pop-Location
        foreach ($ln in (@($out) | Select-Object -Last 5)) { Write-Host $ln }
        if ($code -eq 0) {
            $checkWord = 'PASS'
            Write-Host "CHECK PASS"
        } else {
            $checkWord = 'FAIL'
            Write-Host "CHECK FAIL (exit $code)"
        }
    }
} finally {
    if ($Note) {
        $fullNote = "$Note (check $checkWord)"
    } else {
        $fullNote = "auto (check $checkWord)"
    }
    $ar = @{ Label = $Label; Note = $fullNote; ReleaseBooking = $Window }
    if ($TestFile) { $ar.TestFile = $TestFile }
    if ($ApprovedTest) { $ar.ApprovedTest = $ApprovedTest }
    if ($frozen) { $ar.TestFile = $FreezeTest; $ar.ApprovedTest = $frozen }
    try {
        & $AfterRunScript @ar
    } catch {
        Write-Host "AFTER-RUN failed: $($_.Exception.Message)"
    }
    $keep = @()
    foreach ($ln in (Read-Booking)) {
        if (-not $ln.StartsWith("$Window |")) { $keep += $ln }
    }
    Write-Booking -Lines $keep
    Write-Host "RELEASE $Window"
    if (-not $KeepLoaded -and -not $NoStudio) {
        try {
            $st = Invoke-RestMethod "$StudioUrl/api/inference/status" -Headers $hd -TimeoutSec 10
            $body = ConvertTo-Json @{ model_path = $st.model_identifier }
            Invoke-RestMethod -Method Post "$StudioUrl/api/inference/unload" -Headers $hd -ContentType 'application/json' -Body $body -TimeoutSec 60 | Out-Null
            Write-Host "UNLOAD $($st.model_identifier)"
        } catch {
            Write-Host "UNLOAD failed: $($_.Exception.Message)"
        }
        $key = $null
        $hd = $null
    }
}
$testChanged = $false
if ($frozen -and (Test-Path -LiteralPath $frozen)) {
    $testChanged = (-not (Test-Path -LiteralPath $FreezeTest)) -or
        ((Get-FileHash -LiteralPath $FreezeTest).Hash -ne (Get-FileHash -LiteralPath $frozen).Hash)
    if ($testChanged) { Write-Host "FREEZE CHANGED: the worker edited the frozen test $FreezeTest (copy: $frozen)" }
}
if ($runExit -eq 0 -and $checkWord -ne 'FAIL' -and -not $testChanged) {
    $final = 0
} else {
    $final = 1
}
Write-Host "JOB $Label DONE exit $final"
exit $final
