# parse_check.py - Claude's check for the RUNNER-WATCHDOG job: run-local-agent.ps1 must still parse as PowerShell
# and carry the three watchdog edits. Prints PARSE OK or PARSE FAIL <why>.
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PS1 = os.path.join(HERE, 'run-local-agent.ps1')
CMD = ("$e = $null; $t = $null; "
       "[void][System.Management.Automation.Language.Parser]::ParseFile('%s', [ref]$t, [ref]$e); "
       "if ($e.Count -gt 0) { 'ERRORS ' + $e.Count; $e | ForEach-Object { $_.Message } } else { 'NOERR' }") % PS1
out = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', CMD],
                     capture_output=True, text=True).stdout
if 'NOERR' not in out:
    print('PARSE FAIL powershell parse errors: ' + out.strip()[:400])
    sys.exit(1)
text = open(PS1, encoding='utf-8-sig').read()
need = ['[int]$ContextTokens = -1', 'job_watchdog.py', '$LASTEXITCODE -eq 2', "$watch = 'WATCHDOG FATAL'",
        '--context $ctxTok --state $wdState']
missing = [n for n in need if n not in text]
if missing:
    print('PARSE FAIL missing: %s' % missing)
    sys.exit(1)
print('PARSE OK')
