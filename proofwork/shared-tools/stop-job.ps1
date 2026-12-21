# stop-job.ps1 - clean up after a run-job / run-job-priority job that was KILLED (spec SHARED-TOOLS v2 T5.7).
# WHAT TO CHANGE FOR YOUR PROJECT: the default paths in param() ($BookingFile, $RunsCsv) and $StudioUrl.
#   The LEFTOVER safety words (step 4) skip only 'unsloth'; do NOT add words that appear in user paths or flags
#   ('claude' and 'studio' both hid real leftovers on this PC, 12/12). Labels under 6 characters are never killed.
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File stop-job.ps1 -Window KINMERE -Label job-x [-Who Owner] [-Reason "why"] [-Kill]
# Prints RELEASE / NO LINE, ROW added / ROW exists / ROW skipped, UNLOAD ..., LEFTOVER / KILLED, STOP <Label> DONE. Exit 0; 2 = no booking file.
param(
    [Parameter(Mandatory = $true)][string]$Window,
    [Parameter(Mandatory = $true)][string]$Label,
    [string]$Who = 'Claude',
    [string]$Reason = '',
    [string]$BookingFile = '<HANDOFFS>\GPU-BOOKING.md',
    [string]$RunsCsv = '<DSH> Outputs\local-agent\runs.csv',
    [string]$StudioUrl = 'http://127.0.0.1:8888',
    [switch]$NoStudio,
    [switch]$KeepLoaded,
    [switch]$Kill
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

# == STEP 1 LINE GOES HERE ==
if (-not (Test-Path -LiteralPath $BookingFile)) {
    Write-Host "ERROR no booking file $BookingFile"
    exit 2
}
$lines = Read-Booking
$keep = @()
$released = @()
foreach ($ln in $lines) {
    if ($ln.StartsWith("$Window |")) {
        $parts = $ln -split ' \| '
        if ($parts[$parts.Count - 1].Trim() -eq $Label) {
            $released += $ln
            continue
        }
    }
    $keep += $ln
}
if ($released.Count -gt 0) {
    Write-Booking -Lines $keep
    foreach ($r in $released) { Write-Host "RELEASE $r" }
} else {
    Write-Host "NO LINE for $Label"
}

# == STEP 2 ROW GOES HERE ==
if (-not (Test-Path -LiteralPath $RunsCsv)) {
    Write-Host "ROW skipped (no file)"
} else {
    $rowExists = $false
    foreach ($row in @(Import-Csv -LiteralPath $RunsCsv)) {
        if ($row.label -eq $Label) { $rowExists = $true; break }
    }
    if ($rowExists) {
        Write-Host "ROW exists"
    } else {
        if ($released.Count -gt 0) {
            $f = $released[0] -split ' \| '
            $modelCol = ''
            if ($f.Count -ge 2) { $modelCol = $f[1].Trim() }
        } else {
            $modelCol = ''
        }
        $notes = "BACKFILLED: STOPPED by $Who"
        if ($Reason) { $notes += "; $Reason" }
        $rowObj = [PSCustomObject]@{
            when_est    = Get-Date -Format 'yyyy-MM-dd HH:mm'
            label       = $Label
            role        = 'stopped'
            model       = $modelCol
            exit        = 'stopped'
            watcher     = 'manual'
            secs        = ''
            turns       = ''
            in_new      = ''
            in_cached   = ''
            out_tokens  = ''
            tool_errors = ''
            subtype     = ''
            test_cmd    = ''
            notes       = $notes
        }
        $mutex = New-Object System.Threading.Mutex($false, 'Local\run-local-agent-runs-csv')
        try {
            $null = $mutex.WaitOne()
            $rowObj | Export-Csv -LiteralPath $RunsCsv -Append -NoTypeInformation -Encoding UTF8 -ErrorAction Stop
            Write-Host "ROW added"
        } finally {
            $mutex.ReleaseMutex()
        }
    }
}

# == STEP 3 UNLOAD GOES HERE ==
if ($released.Count -eq 0) {
    Write-Host "UNLOAD skipped: no booking line, the model may not be ours."
} elseif ($NoStudio) {
    Write-Host "UNLOAD off (-NoStudio)"
} elseif ($KeepLoaded) {
    Write-Host "UNLOAD off (-KeepLoaded)"
} else {
    $key = [Environment]::GetEnvironmentVariable('UNSLOTH_API_KEY', 'User')
    $hd = @{ Authorization = "Bearer $key" }
    try {
        $st = Invoke-RestMethod "$StudioUrl/api/inference/status" -Headers $hd -TimeoutSec 10
        if ($st.model_identifier) {
            $body = ConvertTo-Json @{ model_path = $st.model_identifier }
            Invoke-RestMethod -Method Post "$StudioUrl/api/inference/unload" -Headers $hd -ContentType 'application/json' -Body $body -TimeoutSec 60 | Out-Null
            Write-Host "UNLOAD $($st.model_identifier)"
        } else {
            Write-Host "UNLOAD none"
        }
    } catch {
        Write-Host "UNLOAD failed: $($_.Exception.Message)"
    }
}

# == STEP 4 LEFTOVERS GOES HERE ==
$escapedLabel = [regex]::Escape($Label)
$tokenPattern = "(^|[\s""'=])$escapedLabel($|[\s""'])"
$skipIds = @{}
$skipIds[$PID] = $true
$cursor = $PID
while ($true) {
    $parent = Get-CimInstance Win32_Process -Filter "ProcessId = $cursor" -ErrorAction SilentlyContinue
    if (-not $parent) { break }
    $ppid = $parent.ParentProcessId
    if ($ppid -eq 0 -or $skipIds.ContainsKey($ppid)) { break }
    $skipIds[$ppid] = $true
    $cursor = $ppid
}
$procs = @(Get-CimInstance Win32_Process -Filter "Name = 'python.exe' OR Name = 'powershell.exe' OR Name = 'pwsh.exe'" | Where-Object {
    $_.ProcessId -ne $PID -and
    $_.CommandLine -and
    ($_.CommandLine -match $tokenPattern) -and
    (-not $skipIds.ContainsKey($_.ProcessId)) -and
    (-not ($_.CommandLine -match 'unsloth'))
})
foreach ($p in $procs) {
    Write-Host "LEFTOVER $($p.ProcessId) parent $($p.ParentProcessId) $($p.Name)"
}
if ($Kill) {
    if ($Label.Length -lt 6) {
        Write-Host "KILL refused: label too short"
    } else {
        foreach ($p in $procs) {
            try { Stop-Process -Id $p.ProcessId -Force -ErrorAction Stop } catch { }
            Write-Host "KILLED $($p.ProcessId)"
        }
    }
}

Write-Host "STOP $Label DONE"
exit 0
