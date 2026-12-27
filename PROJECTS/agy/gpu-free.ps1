# AGY GPU check (Claude, 12/18). Prints FREE, or BUSY plus every reason. Exit 0 = free, 1 = busy.
# Run it right before AND after booking any GPU or local-model job (see PROJECTS/agy/README.md, rule 4).
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File PROJECTS/agy/gpu-free.ps1
$why = @()
$ws = if ($env:KINMERE_WORKSPACE) { $env:KINMERE_WORKSPACE } else { [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..\..\..')) }
$book = Join-Path $ws 'Claude-Handoffs\GPU-BOOKING.md'
if (Test-Path $book) {
    $lines = Get-Content $book | Where-Object { $_.Trim() -ne '' -and -not $_.TrimStart([char]0xFEFF).StartsWith('#') }
    foreach ($l in $lines) { $why += "booking: $l" }
} else { $why += "booking file missing: $book" }
# Any Python job that is not Unsloth Studio's own idle server (our sim runs are python -B <script>.py ...)
Get-CimInstance Win32_Process -Filter "Name like 'python%'" | ForEach-Object {
    $c = [string]$_.CommandLine
    # (file watchers, AGY's and ours, only look at folders: they are not GPU jobs, skip them)
    if ($c -and $c -notmatch '\\unsloth\\' -and $c -notmatch '^\S*python\S*\s+(-B\s+)?"?([^\s"]*[\\/])?(watch_inbox|watch_file)\.py("|\s|$)' -and $c -match '\.py') { $why += "python job pid $($_.ProcessId): $($c.Substring(0, [Math]::Min(120, $c.Length)))" }
}
# Our batch launcher (local team or review runs)
Get-CimInstance Win32_Process -Filter "Name like 'powershell%' or Name like 'pwsh%'" | ForEach-Object {
    $c = [string]$_.CommandLine
    if ($c -match 'run-batch') { $why += "batch launcher pid $($_.ProcessId)" }
}
# Free memory: a world needs about 2.1 GB, and on 12/26 the PC froze when memory ran out
$free = (Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1MB
if ($free -lt 4) { $why += ('memory: only {0:N1} GB free, needs 4' -f $free) }
if ($why.Count -eq 0) { 'FREE'; exit 0 }
'BUSY'; $why | ForEach-Object { "  $_" }; exit 1
