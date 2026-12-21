# copied from run-job.ps1 (coder-bench/prompts) on 12/12 9:56 AM; changed: GPU priority, wait loop, idle lines free, loaded-model check, STOP HELP (spec SHARED-TOOLS v2 T5)
# WHAT TO CHANGE FOR YOUR PROJECT: the default paths in param() ($RunnerScript, $AfterRunScript, $LintScript,
#   $FreezeDir, $PriorityFile, the booking file) and $StudioUrl. The GPU priority order lives in ONE shared file,
#   Claude-Handoffs\GPU-PRIORITY.txt (first non-empty line = the priority window): change it there, not here.
# run-job.ps1 - one-command wrapper for a local-agent job: book the GPU in GPU-BOOKING.md, run the worker, run a check, call after-run, release the booking, unload the model.
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File run-job.ps1 -Window KINTEST -PromptFile C:\work\brief.txt -WorkDir C:\work -Label job-x -Model qwen4-32k
# It prints Write-Host lines (BUSY, STUDIO DOWN, BOOK, RUN, CHECK, AFTER-RUN, RELEASE, UNLOAD, JOB <Label> DONE exit <code>) and exits 0/1/3/4/5.
# 5 = the brief failed coder-bench\tools\brief_lint.py (checked FIRST: nothing booked, nothing run; -SkipLint to override).
# T5: new params -WaitMinutes -PollSeconds -GraceSeconds -PriorityFile -AfterKeepLoaded -StatusJson; new printed words PRIORITY, WAIT, GRACE, FREE, STOP HELP; exit 2 when -StatusJson is given without -NoStudio.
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
    [string]$FreezeDir = '<DSH> Outputs\local-agent',
    [int]$WaitMinutes = 0,       # 0 = today: busy -> exit 3 at once. N = keep checking for up to N minutes.
    [int]$PollSeconds = 30,      # pause between checks while waiting
    [int]$GraceSeconds = 90,     # NON-priority windows only (T5.5)
    [string]$PriorityFile = '<HANDOFFS>\GPU-PRIORITY.txt',
    [switch]$AfterKeepLoaded,    # the model loaded now is OURS (the previous job of this batch used -KeepLoaded)
    [string]$StatusJson = ''     # TEST HOOK ONLY: read the Studio status from this JSON file instead of HTTP
)

if ($StatusJson -and -not $NoStudio) {
    Write-Host "ERROR -StatusJson needs -NoStudio"
    Write-Host "JOB $Label DONE exit 2"
    exit 2
}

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

# T5.2 PRIORITY: priority name = first non-empty line of $PriorityFile, trimmed.
# Missing file or no non-empty line = '' (no priority).
function Get-PriorityName {
    if (-not (Test-Path -LiteralPath $PriorityFile)) { return '' }
    foreach ($ln in @(Get-Content -LiteralPath $PriorityFile)) {
        $t = "$ln".Trim()
        if ($t) { return $t }
    }
    return ''
}

# T5.3 BOOKING LINES: a line is ACTIVE OTHER when it does not start with '#', contains ' | ',
# does not start with "$Window |", and does NOT match 'IDLE since|idle until' (-match, case-insensitive).
function Get-ActiveLines {
    param([string[]]$Lines)
    $active = @()
    foreach ($ln in $Lines) {
        if ($ln.StartsWith('#')) { continue }
        if (-not $ln.Contains(' | ')) { continue }
        if ($ln.StartsWith("$Window |")) { continue }
        if ($ln -match 'IDLE since|idle until') { continue }
        $active += $ln
    }
    return $active
}

# T5.4 ONE CHECK, in this order: 1 booking lines, 2 Studio status, 3 model identifier.
function Invoke-OneCheck {
    $active = @(Get-ActiveLines -Lines (Read-Booking))
    if ($active.Count -gt 0) {
        return @{ Busy = $true; Kind = 'lines'; Lines = $active }
    }
    $status = $null
    if (-not $NoStudio) {
        $script:key = [Environment]::GetEnvironmentVariable('UNSLOTH_API_KEY', 'User')
        $script:hd = @{ Authorization = "Bearer $($script:key)" }
        try {
            $status = Invoke-RestMethod "$StudioUrl/api/inference/status" -Headers $script:hd -TimeoutSec 10
        } catch {
            Write-Host "STUDIO DOWN $($_.Exception.Message)"
            Write-Host "JOB $Label DONE exit 4"
            exit 4
        }
    } elseif ($StatusJson) {
        $status = Get-Content -Raw $StatusJson | ConvertFrom-Json
    }
    if ($status) {
        $id = "$($status.model_identifier)".Trim()
        if ($id -and -not $AfterKeepLoaded) {
            return @{ Busy = $true; Kind = 'model'; Model = $id }
        }
    }
    return @{ Busy = $false }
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
# T5.2: print PRIORITY once, before the first check
$script:priority = Get-PriorityName
if ($script:priority) { Write-Host "PRIORITY $($script:priority)" } else { Write-Host "PRIORITY none" }
$script:isPriority = ($script:priority -eq $Window)

# T5.5 THE WAIT LOOP (runs after lint/freeze, before booking; replaces today's single busy check)
function Exit-Busy {
    param($Check)
    if ($Check.Kind -eq 'model') { Write-Host "BUSY model $($Check.Model)" }
    else { foreach ($l in $Check.Lines) { Write-Host "BUSY $l" } }
    Write-Host "JOB $Label DONE exit 3"
    exit 3
}
$script:firstCheck = Get-Date
$script:deadline = $script:firstCheck.AddMinutes($WaitMinutes)
$script:waited = $false
$script:lastWait = ''
$script:proceed = $false
while (-not $script:proceed) {
    $check = Invoke-OneCheck
    while ($check.Busy) {
        $script:waited = $true
        if ($WaitMinutes -eq 0) { Exit-Busy $check }
        if ((Get-Date) -ge $script:deadline) { Exit-Busy $check }
        if ($check.Kind -eq 'model') { $reason = "model $($check.Model)" } else { $reason = $check.Lines -join '; ' }
        if ($reason -ne $script:lastWait) {
            Write-Host "WAIT $reason"
            $script:lastWait = $reason
        }
        Start-Sleep -Seconds $PollSeconds
        $check = Invoke-OneCheck
    }
    if ($script:isPriority -or -not $script:priority) { $script:proceed = $true; break }
    Write-Host "GRACE $GraceSeconds s"
    Start-Sleep -Seconds $GraceSeconds
    $check = Invoke-OneCheck
    if (-not $check.Busy) { $script:proceed = $true; break }
}
if ($script:waited) {
    $secs = [int][Math]::Round(((Get-Date) - $script:firstCheck).TotalSeconds)
    Write-Host "FREE after $secs s"
}
$lines = Read-Booking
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
Write-Host "STOP HELP: if this job is killed, run stop-job.ps1 -Window $Window -Label $Label"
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
