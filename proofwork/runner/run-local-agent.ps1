# run-local-agent.ps1 -- Route 2: a headless Claude Code worker running on a LOCAL Unsloth model.
# Made 12/7 by Claude-Project (builder script). Usage (PowerShell tool, run_in_background):
#   & "<CODER-BENCH>\prompts\run-local-agent.ps1" -PromptFile <file> -WorkDir <scratch dir> -Label <label>
#     [-TestCmd "python -B test_x.py"] [-McpConfig <json>] [-Model <unsloth id>] [-MaxTurns 30] [-StallMinutes 6] [-MaxMinutes 20]
# Safety:
#   - separate CLAUDE_CONFIG_DIR: the worker never sees the Owner's Claude login, settings, MCP servers or memory.
#   - Anthropic credentials are removed from the worker's env; it talks ONLY to Unsloth (127.0.0.1:8888).
#   - tools: Read/Grep/Glob/Edit/Write. Shell ONLY for the exact -TestCmd (nothing else). No web/agents.
#     MCP only from an explicit -McpConfig file (e.g. our #19 webtool), never the Owner's servers.
#   - refuses to run in the bot repo or outside <WORKSPACE>. Never --yolo / bypassPermissions.
#   - the Unsloth key is read from the user env var into this process only; it is never printed or written.
# Built-in WATCHER: the worker writes a live stream-json log; no growth for -StallMinutes or past -MaxMinutes = killed.
# Afterwards: <label>.json (final result), <label>.log.jsonl (live log), a row in local-agent\runs.csv.
param(
    [Parameter(Mandatory)] [string]$PromptFile,
    [Parameter(Mandatory)] [string]$WorkDir,
    [Parameter(Mandatory)] [string]$Label,
    [ValidateSet('coder','reviewer','diagnoser','research','triage','pilot')] [string]$Role = 'coder',
    [string]$Model = 'unsloth/Qwen4-35B-A3B-GGUF',
    [int]$MaxTurns = 30,
    [string]$TestCmd = '',
    [string]$McpConfig = '',
    [int]$StallMinutes = 6,
    [int]$MaxMinutes = 20,
    [int]$ContextTokens = -1,   # job watchdog: the model's context size; -1 = from the model name (32k/64k/128k)
    # Lean (DEFAULT since 12/7): flags = --tools + --bare + --disable-slash-commands (~87% less input; worker gets Read, Edit, Bash only).
    # off = Claude Code defaults (big prompt; use only to compare). Old 'full' (own system prompt) dropped 12/7: no smaller, behaved worse.
    [ValidateSet('off','flags')] [string]$Lean = 'flags'
)
$ErrorActionPreference = 'Stop'
$docs   = '<WORKSPACE>'
$outDir = Join-Path $docs 'DSH Outputs\local-agent'
$cfgDir = Join-Path $docs 'local-agent-config'

$wd = (Resolve-Path -LiteralPath $WorkDir).Path
if (-not $wd.StartsWith($docs, [StringComparison]::OrdinalIgnoreCase)) { throw "WorkDir must be under $docs." }
if ($wd -match '\\deepseek-harness\\Twitch-Bot-Project(\\|$)') { throw "Refused: never run a local agent in the bot repo. Use a scratch copy." }
if (Test-Path -LiteralPath (Join-Path $wd '.env')) { throw "Refused: WorkDir contains a .env file." }
if ($Label -notmatch '^[A-Za-z0-9._-]+$') { throw "Label: letters, digits, . _ - only." }
if ($TestCmd -and $TestCmd -notmatch '^python -B [A-Za-z0-9_./ -]+$') { throw "TestCmd must look like: python -B <test file/args> (letters, digits, _ . / - and spaces only)." }
if ($McpConfig) { $McpConfig = (Resolve-Path -LiteralPath $McpConfig).Path }
New-Item -ItemType Directory -Force $outDir, $cfgDir | Out-Null

$key = [Environment]::GetEnvironmentVariable('UNSLOTH_API_KEY', 'User')
if (-not $key -or -not $key.StartsWith('sk-unsloth-')) { throw "UNSLOTH_API_KEY (user env) missing or malformed." }

# tool rules
# Read/Grep/Glob are NOT listed: Claude Code's default already allows them inside the working folder only (a bare 'Read' here let a worker read outside it, p3-lean 12/7)
$allowed    = 'Edit(./**),Write(./**)'
$disallowed = 'WebFetch,WebSearch,Agent,Task,NotebookEdit'
if ($TestCmd) { $allowed += ",Bash($TestCmd)" } else { $disallowed += ',Bash' }
$cliArgs = @('-p', '--model', 'sonnet', '--max-turns', "$MaxTurns", '--output-format', 'stream-json', '--verbose',
             '--permission-mode', 'acceptEdits', '--strict-mcp-config',
             '--allowedTools', "`"$allowed`"", '--disallowedTools', "`"$disallowed`"")
if ($McpConfig) {
    $cliArgs += @('--mcp-config', "`"$McpConfig`"")
    # allow every server named in the config (and nothing else)
    $mcpNames = (Get-Content -Raw -LiteralPath $McpConfig | ConvertFrom-Json).mcpServers.PSObject.Properties.Name
    $mcpAllow = ($mcpNames | ForEach-Object { "mcp__$_" }) -join ','
    $i = [Array]::IndexOf($cliArgs, '--allowedTools') + 1
    $cliArgs[$i] = "`"$allowed,$mcpAllow`""
}
if ($Lean -ne 'off') {
    $tools = 'Read,Grep,Glob,Edit,Write'
    if ($TestCmd) { $tools += ',Bash' }   # Bash: -TestCmd + Claude Code's auto-allowed read-only/in-folder commands (ls, cat, touch, > file); anything touching paths OUTSIDE the folder is refused (p3-lean tests 12/7)
    $cliArgs += @('--tools', "`"$tools`"", '--bare', '--disable-slash-commands')
}

# worker env: set for this process only (Start-Process children inherit it), restored in finally
$set = @{
    CLAUDE_CONFIG_DIR                        = $cfgDir
    ANTHROPIC_BASE_URL                       = 'http://127.0.0.1:8888'
    ANTHROPIC_API_KEY                        = $key
    ANTHROPIC_MODEL                          = $Model
    ANTHROPIC_DEFAULT_HAIKU_MODEL            = $Model
    ANTHROPIC_DEFAULT_SONNET_MODEL           = $Model
    ANTHROPIC_DEFAULT_OPUS_MODEL             = $Model
    CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC = '1'
    DISABLE_AUTOUPDATER                      = '1'
    API_TIMEOUT_MS                           = '600000'
}
$drop = 'CLAUDE_CODE_OAUTH_TOKEN', 'ANTHROPIC_AUTH_TOKEN', 'CLAUDECODE', 'CLAUDE_CODE_ENTRYPOINT', 'CLAUDE_CODE_SSE_PORT'
$saved = @{}
foreach ($n in @($set.Keys) + $drop) { $saved[$n] = [Environment]::GetEnvironmentVariable($n, 'Process') }
$key = $null

$out  = Join-Path $outDir "$Label.json"
$log  = Join-Path $outDir "$Label.log.jsonl"
$err  = Join-Path $outDir "$Label.err.txt"
$pin  = Join-Path $outDir "$Label.prompt.txt"
Copy-Item -LiteralPath $PromptFile $pin -Force
$claudeCmd = (Get-Command claude.cmd -ErrorAction Stop).Source
$sw = [Diagnostics.Stopwatch]::StartNew()
$watch = 'ok'
# JOB WATCHDOG (12/11): job_watchdog.py reads the NEW lines of the live log each pass; exit 2 = doomed, kill now
$wdScript = "$docs/coder-bench/tools/job_watchdog.py"
$wdState = Join-Path $outDir "$Label.watchdog.json"
if (Test-Path -LiteralPath $wdState) { Remove-Item -LiteralPath $wdState -Force }
$ctxTok = $ContextTokens
if ($ctxTok -lt 0) {
    $ctxTok = 0
    if ($Model -match '128k') { $ctxTok = 131072 } elseif ($Model -match '64k') { $ctxTok = 65536 } elseif ($Model -match '32k') { $ctxTok = 32768 }
}
try {
    foreach ($n in $drop) { [Environment]::SetEnvironmentVariable($n, $null, 'Process') }
    foreach ($n in $set.Keys) { [Environment]::SetEnvironmentVariable($n, $set[$n], 'Process') }
    $set['ANTHROPIC_API_KEY'] = $null
    $p = Start-Process -FilePath $claudeCmd -ArgumentList $cliArgs -WorkingDirectory $wd -NoNewWindow -PassThru `
         -RedirectStandardInput $pin -RedirectStandardOutput $log -RedirectStandardError $err
    $null = $p.Handle   # PS 5.1: cache the handle, else ExitCode comes back empty
} finally {
    foreach ($n in $saved.Keys) { [Environment]::SetEnvironmentVariable($n, $saved[$n], 'Process') }
}

# WATCHER loop
$lastSize = -1; $lastChange = $sw.Elapsed.TotalSeconds
$wdWhy = ''; $killNote = ''   # 12/11: reason + kill outcome go into the runs.csv notes (killed runs must still get a row)
while (-not $p.HasExited) {
    Start-Sleep -Seconds 15
    $size = if (Test-Path -LiteralPath $log) { (Get-Item -LiteralPath $log).Length } else { 0 }
    $now = $sw.Elapsed.TotalSeconds
    if ($size -ne $lastSize) { $lastSize = $size; $lastChange = $now }
    if (($now - $lastChange) -gt $StallMinutes * 60) { $watch = "STALL ${StallMinutes}m" }
    elseif ($now -gt $MaxMinutes * 60) { $watch = "OVERTIME ${MaxMinutes}m" }
    if ($watch -eq 'ok' -and (Test-Path -LiteralPath $wdScript)) {
        $wdOut = & python -B $wdScript --log $log --context $ctxTok --state $wdState
        foreach ($wl in @($wdOut)) { if ($wl) { Write-Host $wl; if ($wl -like 'WATCHDOG: FATAL *') { $wdWhy = $wl.Substring(16) } } }
        if ($LASTEXITCODE -eq 2) { $watch = 'WATCHDOG FATAL' }
    }
    if ($watch -ne 'ok') {
        Write-Host "WATCHDOG: $watch -> killing worker '$Label'"
        # 12/11: the worker can exit on its own just before the kill; taskkill's "not found" on stderr is then a
        # terminating error under ErrorActionPreference Stop, which skipped the runs.csv row -> catch it, keep going
        try { & taskkill /PID $p.Id /T /F 2>&1 | Out-Null } catch { $killNote = 'worker had already exited' }
        break
    }
}
$p.WaitForExit()
$sw.Stop()
$code = $p.ExitCode

# final result = last 'result' line of the live log
$result = $null; $toolErrors = 0
if (Test-Path -LiteralPath $log) {
    foreach ($line in Get-Content -LiteralPath $log -Encoding UTF8) {
        if (-not $line.Trim()) { continue }
        try { $o = $line | ConvertFrom-Json } catch { continue }
        if ($o.type -eq 'result') { $result = $o }
        if ($o.type -eq 'user' -and $o.message.content) {
            foreach ($c in @($o.message.content)) { if ($c.type -eq 'tool_result' -and $c.is_error) { $toolErrors++ } }
        }
    }
}
if ($result) { $result | ConvertTo-Json -Depth 8 | Out-File -Encoding utf8 $out }

# served-model check (12/7): Unsloth can silently answer with whatever model is loaded (an alias to a missing model did this).
# Compare each response's model (repo) + Unsloth status (variant / ref id) with what -Model asked for.
$modelCheck = 'model-check-skipped'
try {
    $hd = @{ Authorization = "Bearer $([Environment]::GetEnvironmentVariable('UNSLOTH_API_KEY', 'User'))" }   # key was cleared above; re-read, never printed
    $want = $Model
    $al = (Invoke-RestMethod 'http://127.0.0.1:8888/api/settings/model-aliases' -Headers $hd -TimeoutSec 15).aliases | Where-Object { $_.name -eq $Model }
    if ($al) { $want = $al.model }
    $st = Invoke-RestMethod 'http://127.0.0.1:8888/api/inference/status' -Headers $hd -TimeoutSec 15
    $served = @(Get-Content -LiteralPath $log -Encoding UTF8 | ForEach-Object {
        try { $o = $_ | ConvertFrom-Json; if ($o.type -eq 'assistant' -and $o.message.model) { $o.message.model } } catch {} } | Sort-Object -Unique)
    $bad = @()
    if ($want -like 'ref:*') {
        if ($st.model_identifier -ne $want) { $bad += "loaded $($st.model_identifier) != $want" }
    } else {
        $repo, $variant = $want -split ':', 2
        foreach ($s in $served) { if ($s -ne $repo) { $bad += "served $s" } }
        if ($variant -and $st.gguf_variant -ne $variant) { $bad += "variant $($st.gguf_variant) != $variant" }
    }
    $modelCheck = if ($bad) { "MODEL MISMATCH ($want): " + ($bad -join '; ') } else { "served=$($served -join '|') $($st.gguf_variant)".Trim() }
} catch { $modelCheck = "model-check-error: $($_.Exception.Message)" } finally { $hd = $null }
if ($modelCheck -like 'MODEL MISMATCH*') { Write-Host $modelCheck -ForegroundColor Red }

# results row
$csv = Join-Path $outDir 'runs.csv'
$row = [pscustomobject]@{
    when_est    = (Get-Date -Format 'yyyy-MM-dd HH:mm')
    label       = $Label
    role        = $Role
    model       = $Model
    exit        = $code
    watcher     = $watch
    secs        = [int]$sw.Elapsed.TotalSeconds
    turns       = if ($result) { $result.num_turns } else { '' }
    in_new      = if ($result) { $result.usage.input_tokens } else { '' }
    in_cached   = if ($result) { $result.usage.cache_read_input_tokens } else { '' }
    out_tokens  = if ($result) { $result.usage.output_tokens } else { '' }
    tool_errors = $toolErrors
    subtype     = if ($result) { $result.subtype } else { 'no-result' }
    test_cmd    = $TestCmd
    notes       = ((@($(if ($Lean -ne 'off') { "lean=$Lean" }), $modelCheck, $(if ($wdWhy) { "watchdog: $wdWhy" }), $killNote) | Where-Object { $_ }) -join '; ')
}
# team runs finish together: serialize the append with a named mutex (r2-team64 lost a row to a collision, 12/7)
$mtx = New-Object Threading.Mutex($false, 'Local\run-local-agent-runs-csv')
try { [void]$mtx.WaitOne(30000); $row | Export-Csv -LiteralPath $csv -Append -NoTypeInformation -Encoding UTF8 } finally { try { $mtx.ReleaseMutex() } catch {}; $mtx.Dispose() }
Write-Host ("Local agent '{0}' finished: exit {1}, watcher {2}, {3:N0} s, turns {4}, tool errors {5}. Result: {6}" -f `
    $Label, $code, $watch, $sw.Elapsed.TotalSeconds, $row.turns, $toolErrors, $out)
