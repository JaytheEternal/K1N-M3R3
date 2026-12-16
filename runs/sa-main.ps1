# Study A main grid (spec-SA v2 STEP 2): 4 arms x 2 speeds x seeds 2-4 x 16 days at the titration's pick.
# hz_mid 128, mk16 26070, tc16 6287 (titration.json 12/15 ~8:16 PM). Skips runs whose summary.json exists (resume).
Set-Location "<DEV-ROOT>\Documents\deepseek-harness\Kinmere\.claude\worktrees\kinmere-phase-c2-analysis-277842\proofwork\sa"
$out = "..\runs\sa\main"
foreach ($speed in @("SLOW", "FAST")) { foreach ($arm in @("OFF", "ON", "SCR", "CTRL")) { foreach ($seed in @(2, 3, 4)) {
    $f = Join-Path $out ("{0}_{1}_s{2}_hz128\summary.json" -f $arm, $speed, $seed)
    if (Test-Path $f) { "SKIP $arm $speed $seed"; continue }
    $t = Get-Date
    python -B sa_run.py --arm $arm --speed $speed --seed $seed --hz 128 --mk 26070 --tc 6287 --days 16 --out $out
    "DONE $arm $speed s$seed exit=$LASTEXITCODE min=$([math]::Round(((Get-Date)-$t).TotalMinutes,1))"
}}}
"GRID DONE"
