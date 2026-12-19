<#
.SYNOPSIS
  Independent adversarial code review of a Kinmere commit or range by the Gemini API.

.DESCRIPTION
  Collects a git diff (one commit, or a range A..B), the commit messages, and any spec
  files or spec sections you name, sends them to Gemini with an adversarial-review prompt,
  and saves the review as markdown under PROJECTS\reviews\.

  The API key is read from the GEMINI_API_KEY environment variable (process first, then the
  User scope, so a fresh setx/SetEnvironmentVariable works without restarting the shell).
  The key is sent only in the x-goog-api-key header. It is never printed, logged or saved.

.PARAMETER Range
  A commit (reviewed with git show) or a range like main~3..main or abc123..def456 (git diff).
  Default: HEAD.

.PARAMETER Spec
  Spec files to include. Append #Heading to include only that markdown section, e.g.
  "COMPACT-SUMMARY.md#NOW" or "docs\brain-v2.md#Sensing". Paths are relative to the repo root.

.PARAMETER Paths
  Optional pathspecs to limit the diff, e.g. gpu\ or sim\brain.py.

.PARAMETER Model
  Gemini model id. Default: $env:GEMINI_REVIEW_MODEL, else gemini-4-hydrogen (free tier; -ListModels shows others).

.PARAMETER Focus
  Optional extra instruction for this review (e.g. "check the RNG stream split").

.PARAMETER ListModels
  List the model ids this key can call with generateContent, then exit.

.EXAMPLE
  .\PROJECTS\gemini-review.ps1 -Range HEAD~1 -Spec COMPACT-SUMMARY.md#NOW
.EXAMPLE
  .\PROJECTS\gemini-review.ps1 -Range main~4..main -Spec TRACKS.md -Paths gpu\ -Model gemini-4-hydrogen
#>
[CmdletBinding()]
param(
    [string]$Range = 'HEAD',
    [string[]]$Spec = @(),
    [string[]]$Paths = @(),
    [string]$Model = $(if ($env:GEMINI_REVIEW_MODEL) { $env:GEMINI_REVIEW_MODEL } else { 'gemini-4-hydrogen' }),
    [string]$Focus = '',
    [int]$MaxDiffChars = 600000,
    [double]$Temperature = 0.2,
    [switch]$ListModels
)

$ErrorActionPreference = 'Stop'
$Repo = Split-Path -Parent $PSScriptRoot
$OutDir = Join-Path $PSScriptRoot 'reviews'
$Api = 'https://generativelanguage.googleapis.com/v1beta'

function Get-ApiKey {
    $k = $env:GEMINI_API_KEY
    if (-not $k) { $k = [Environment]::GetEnvironmentVariable('GEMINI_API_KEY', 'User') }
    if (-not $k) { throw 'GEMINI_API_KEY is not set (process or User scope).' }
    return $k.Trim()
}

function Invoke-Gemini([string]$Method, [string]$Url, [string]$Json) {
    $headers = @{ 'x-goog-api-key' = (Get-ApiKey) }
    $delay = 10
    for ($try = 1; $try -le 5; $try++) {
        try {
            if ($Json) {
                $bytes = [Text.Encoding]::UTF8.GetBytes($Json)
                return Invoke-RestMethod -Method $Method -Uri $Url -Headers $headers -Body $bytes `
                    -ContentType 'application/json; charset=utf-8' -TimeoutSec 600
            }
            return Invoke-RestMethod -Method $Method -Uri $Url -Headers $headers -TimeoutSec 120
        } catch {
            $code = $null
            if ($_.Exception.Response) { $code = [int]$_.Exception.Response.StatusCode }
            $detail = $_.ErrorDetails.Message
            if (($code -eq 429 -or $code -ge 500) -and $try -lt 5) {
                Write-Warning "HTTP $code from Gemini, retry $try in ${delay}s"
                Start-Sleep -Seconds $delay; $delay *= 2; continue
            }
            throw "Gemini call failed (HTTP $code): $detail"
        }
    }
}

function Get-Git([string[]]$GitArgs) {
    $out = & git -C $Repo -c core.quotepath=off @GitArgs 2>&1
    if ($LASTEXITCODE -ne 0) { throw "git $($GitArgs -join ' ') failed: $out" }
    return ($out -join "`n")
}

function Get-SpecText([string]$Item) {
    $file, $section = $Item -split '#', 2
    $full = if ([IO.Path]::IsPathRooted($file)) { $file } else { Join-Path $Repo $file }
    if (-not (Test-Path $full)) { throw "Spec file not found: $file" }
    $lines = [IO.File]::ReadAllLines($full, [Text.Encoding]::UTF8)
    if (-not $section) { return ($lines -join "`n") }
    $start = -1; $level = 0
    for ($i = 0; $i -lt $lines.Count; $i++) {
        if ($lines[$i] -match '^(#{1,6})\s+(.*?)\s*#*\s*$' -and $Matches[2] -like "*$section*") {
            $start = $i; $level = $Matches[1].Length; break
        }
    }
    if ($start -lt 0) { throw "Section '$section' not found in $file" }
    $end = $lines.Count
    for ($j = $start + 1; $j -lt $lines.Count; $j++) {
        if ($lines[$j] -match '^(#{1,6})\s' -and $Matches[1].Length -le $level) { $end = $j; break }
    }
    return ($lines[$start..($end - 1)] -join "`n")
}

# ---- list models ----------------------------------------------------------
if ($ListModels) {
    $r = Invoke-Gemini 'GET' "$Api/models?pageSize=200"
    $r.models | Where-Object { $_.supportedGenerationMethods -contains 'generateContent' } |
        ForEach-Object { '{0,-40} in {1,8}  out {2,7}' -f ($_.name -replace '^models/'), $_.inputTokenLimit, $_.outputTokenLimit }
    return
}

# ---- gather the change ----------------------------------------------------
$isRange = $Range -match '\.\.'
$pathArgs = @(); if ($Paths.Count) { $pathArgs = @('--') + $Paths }
if ($isRange) {
    $log = Get-Git (@('log', '--format=commit %H%nAuthor: %an%nDate: %ad%n%n%B', $Range))
    $diff = Get-Git (@('diff', '--stat', '-p', '-U8', $Range) + $pathArgs)
    $label = $Range
} else {
    $log = Get-Git @('log', '-1', '--format=commit %H%nAuthor: %an%nDate: %ad%n%n%B', $Range)
    $diff = Get-Git (@('show', '--format=', '--stat', '-p', '-U8', $Range) + $pathArgs)
    $label = Get-Git @('rev-parse', '--short', $Range)
}
if (-not $diff.Trim()) { throw "Empty diff for $Range" }
$truncated = $false
if ($diff.Length -gt $MaxDiffChars) {
    $diff = $diff.Substring(0, $MaxDiffChars); $truncated = $true
    Write-Warning "Diff truncated to $MaxDiffChars chars; narrow it with -Paths."
}

$specBlocks = foreach ($s in $Spec) { "### SPEC: $s`n" + (Get-SpecText $s) }

# ---- prompt ----------------------------------------------------------------
$system = @'
You are an independent, adversarial code reviewer for Kinmere, a deterministic GPU
artificial-life simulation (Python + GPU kernels). You did not write this change and you
assume it is wrong until the evidence says otherwise. Another reviewer has already looked at
it; your job is to find what they missed.

Hunt for, in priority order:
1. Bugs: wrong logic, off-by-one, wrong index or axis, dtype/overflow/underflow, NaN/Inf,
   wrong units, stale state, buffers not reset, race conditions, wrong shapes or broadcasts.
2. Spec mismatches: anything the diff does that the SPEC sections do not say, or that they
   forbid, or a spec requirement the diff fails to implement. Quote the spec line.
3. Determinism and bit-exactness: RNG seeding and stream splitting, consumption order of
   random draws, float reduction order, atomics, non-deterministic GPU ops, dict/set
   iteration order, parallel scheduling, CPU vs GPU path divergence, saved state that does not
   round-trip, anything that changes results between runs or between reference and GPU paths.
4. Untested paths: branches, flags, edge cases (zero/one agents, empty cells, extinction,
   max population, wraparound, first/last tick) that no test or check in the diff exercises.
5. Silent science changes: a constant, default, or order of operations that alters the
   simulation's behaviour without being called out in the commit message.

Rules:
- Only report what the diff or spec text supports. Cite file and line (from the hunk
  headers) and quote the code. No style nits, no praise, no generic advice.
- For each finding give: severity (critical / major / minor), category (1-5 above),
  location, what is wrong, a concrete failure scenario, confidence (high / medium / low),
  and the smallest fix.
- If you cannot see enough context to be sure, say what you would need to see.
- If you find nothing real in a category, say "none found" for it. Do not pad.

Output markdown: a one-paragraph verdict, then "## Findings" (most severe first),
then "## Untested paths", then "## Questions for the author".
'@

$user = @"
## Commit message(s)
$log

## Specs
$(if ($specBlocks) { $specBlocks -join "`n`n" } else { '(no spec given: judge the diff against its commit message)' })

$(if ($Focus) { "## Extra focus for this review`n$Focus`n" })
## Diff ($label)$(if ($truncated) { ' [TRUNCATED]' })
``````diff
$diff
``````
"@

$body = @{
    systemInstruction = @{ parts = @(@{ text = $system }) }
    contents          = @(@{ role = 'user'; parts = @(@{ text = $user }) })
    generationConfig  = @{ temperature = $Temperature }
} | ConvertTo-Json -Depth 10

# ---- call ------------------------------------------------------------------
Write-Host "Reviewing $label with $Model ($([math]::Round($user.Length/1024)) KB prompt)..."
$sw = [Diagnostics.Stopwatch]::StartNew()
$r = Invoke-Gemini 'POST' "$Api/models/${Model}:generateContent" $body
$sw.Stop()

$cand = $r.candidates | Select-Object -First 1
$text = ($cand.content.parts | Where-Object { $_.text -and -not $_.thought } | ForEach-Object { $_.text }) -join "`n"
if (-not $text) { throw "No review text returned (finishReason: $($cand.finishReason); block: $($r.promptFeedback.blockReason))" }
$u = $r.usageMetadata

# ---- save ------------------------------------------------------------------
New-Item -ItemType Directory -Force $OutDir | Out-Null
$safe = ($label -replace '[^\w\.-]+', '_')
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$out = Join-Path $OutDir "gemini-$safe-$stamp.md"
$md = @"
# Gemini adversarial review: $label

- Model: $Model ($($r.modelVersion))
- Range: ``$Range``$(if ($Paths.Count) { " paths: $($Paths -join ', ')" })
- Specs: $(if ($Spec.Count) { $Spec -join ', ' } else { 'none' })
- Tokens: prompt $($u.promptTokenCount), output $($u.candidatesTokenCount), thinking $($u.thoughtsTokenCount), total $($u.totalTokenCount)
- Finish: $($cand.finishReason), $([math]::Round($sw.Elapsed.TotalSeconds,1)) s$(if ($truncated) { ', DIFF TRUNCATED' })
- Date: $(Get-Date -Format 'yyyy-MM-dd HH:mm')

---

$text
"@
[IO.File]::WriteAllText($out, $md, (New-Object Text.UTF8Encoding $false))
Write-Host "Saved $out"
Write-Host "Tokens: prompt $($u.promptTokenCount), output $($u.candidatesTokenCount), thinking $($u.thoughtsTokenCount)"
