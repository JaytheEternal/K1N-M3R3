# gpg-unlock.ps1: load the GPG passphrase into gpg-agent so signed commits
# work without a prompt until the agent stops (reboot/logoff).
# Source: the Windows user env var GPG_PASSPHRASE; if that is empty, the
# 1Password Environment (set -EnvironmentId or the default below).
# The passphrase only travels as an env var of a child process into the stdin
# of gpg-preset-passphrase. It is never printed, logged, or put on a command line.
# Safe to run at login or before commits: it exits early if already unlocked.
param(
    [string]$EnvironmentId = "PASTE-ENVIRONMENT-ID-HERE",
    [switch]$Quiet
)

$ErrorActionPreference = "Stop"
$KeyId   = "6AD1BA5FFBC17756"
$Keygrip = "BB038F879824F6D3DE4B26E0547C43FC57B4AF20"
$GitUsr  = "C:/Program Files/Git/usr"
$Bash    = "$GitUsr/bin/bash.exe"
$Gpg     = "$GitUsr/bin/gpg.exe"
$GpgConf = "$GitUsr/bin/gpgconf.exe"

function Test-Unlocked {
    # PS 5.1 turns native stderr into an error record; with Stop that aborts.
    $ErrorActionPreference = "Continue"
    "check" | & $Gpg --batch --pinentry-mode error -u $KeyId --clearsign 2>$null | Out-Null
    return ($LASTEXITCODE -eq 0)
}
function Say([string]$msg, [string]$color = "Gray") { if (-not $Quiet) { Write-Host $msg -ForegroundColor $color } }

# gpg-agent must allow presetting. Add the line once; restart the agent only then.
$conf = Join-Path $env:USERPROFILE ".gnupg\gpg-agent.conf"
if (-not (Test-Path $conf) -or -not (Select-String -Path $conf -Pattern '^\s*allow-preset-passphrase' -Quiet)) {
    Add-Content -Path $conf -Value "allow-preset-passphrase" -Encoding ascii
    & $GpgConf --kill gpg-agent
}
& $GpgConf --launch gpg-agent

if (Test-Unlocked) { Say "GPG already unlocked." "Green"; exit 0 }

# printf %s: no trailing newline, so nothing extra lands in the passphrase.
# PATH: the preset tool needs Git's msys DLLs from /usr/bin.
$inner = 'export PATH="/usr/bin:$PATH"; printf %s "$GPG_PASSPHRASE" | "/usr/lib/gnupg/gpg-preset-passphrase.exe" --preset ' + $Keygrip

$fromUser = [Environment]::GetEnvironmentVariable("GPG_PASSPHRASE", "User")
if ($fromUser) {
    $env:GPG_PASSPHRASE = $fromUser          # this process and its child only
    try { & $Bash -c $inner } finally { Remove-Item Env:GPG_PASSPHRASE -ErrorAction SilentlyContinue; $fromUser = $null }
} elseif ($EnvironmentId -notlike "PASTE*") {
    & op run --environment $EnvironmentId -- $Bash -c $inner
} else {
    Say "No GPG_PASSPHRASE user env var and no 1Password Environment ID set." "Red"; exit 1
}

if (Test-Unlocked) { Say "GPG unlocked: signed commits will work until reboot." "Green"; exit 0 }
Say "Unlock failed: passphrase not accepted. Check the GPG_PASSPHRASE value." "Red"; exit 1
