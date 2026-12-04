<#
.SYNOPSIS
    Recompute everything from scratch and compare with the published results.

.DESCRIPTION
    Takes 20-30 minutes.

      1  code\run_experiments.py   four self-tests, then every experiment.
                                   Writes nothing if a self-test fails
      2  code\make_figures.py      the figures, from results/
      3  code\diff_results.py      published vs new, value by value
      4  .\verify.ps1              the package against the published results

    The repository is left exactly as it was: the new run is put in rerun\
    and the published results\ and figures\ are restored, so verify.ps1
    keeps checking the run the paper reports.

.PARAMETER Yes
    Skip the confirmation prompt.

.EXAMPLE
    .\reproduce.ps1
    .\reproduce.ps1 -Yes
#>

param([switch]$Yes)

$ErrorActionPreference = 'Continue'
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch { }
$env:PYTHONIOENCODING = 'utf-8'
$env:PYTHONUTF8 = '1'

Set-Location -LiteralPath $PSScriptRoot
$code = Join-Path $PSScriptRoot 'code'

$py = $env:PYTHON
if (-not $py) {
    $py = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $py)) { $py = 'python' }
}

$pyOk = $false
try {
    & $py -c "import sys" 2>$null
    $pyOk = ($LASTEXITCODE -eq 0)
} catch {
    $pyOk = $false
}
if (-not $pyOk) {
    Write-Host ''
    Write-Host ('Python did not run: ' + $py) -ForegroundColor Red
    Write-Host 'Create the environment first:'
    Write-Host '    python -m venv .venv'
    Write-Host '    .\.venv\Scripts\Activate.ps1'
    Write-Host '    python -m pip install -r code\requirements.txt'
    exit 2
}

Write-Host ''
Write-Host 'This recomputes every result in the package (20-30 minutes).' -ForegroundColor Yellow
Write-Host 'Your repository is left unchanged; the new run goes into rerun\.'
if (-not $Yes) {
    $answer = Read-Host 'Continue? (y/yes)'
    if ($answer -notmatch '^y') {
        Write-Host 'Cancelled.'
        exit 0
    }
}

# --- 0  keep the published results and figures -----------------------------
$rerun = Join-Path $PSScriptRoot 'rerun'
$keep  = Join-Path $PSScriptRoot '.rerun_published'
foreach ($d in @($rerun, $keep)) {
    if (Test-Path -LiteralPath $d) { Remove-Item -LiteralPath $d -Recurse -Force }
}
New-Item -ItemType Directory -Path $keep -Force | Out-Null
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'results') -Destination (Join-Path $keep 'results') -Recurse -Force
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'figures') -Destination (Join-Path $keep 'figures') -Recurse -Force

function Restore-Published {
    foreach ($n in @('results', 'figures')) {
        $live = Join-Path $PSScriptRoot $n
        if (Test-Path -LiteralPath $live) { Remove-Item -LiteralPath $live -Recurse -Force }
        Move-Item -LiteralPath (Join-Path $keep $n) -Destination $live
    }
    Remove-Item -LiteralPath $keep -Recurse -Force -ErrorAction SilentlyContinue
}

# --- 1  the experiments ----------------------------------------------------
Write-Host ''
Write-Host ('-' * 74) -ForegroundColor DarkGray
Write-Host '  1/4  run_experiments.py   (self-tests, then every experiment)' -ForegroundColor Cyan
Write-Host ('-' * 74) -ForegroundColor DarkGray
$sw = [System.Diagnostics.Stopwatch]::StartNew()
Push-Location $code
& $py -X utf8 -B run_experiments.py
$rc = $LASTEXITCODE
Pop-Location
$sw.Stop()
Write-Host ('  ' + [math]::Round($sw.Elapsed.TotalMinutes, 1) + ' minutes')
if ($rc -ne 0) {
    Write-Host '  run_experiments.py failed.' -ForegroundColor Red
    Restore-Published
    exit 1
}

# --- 2  the figures --------------------------------------------------------
Write-Host ''
Write-Host ('-' * 74) -ForegroundColor DarkGray
Write-Host '  2/4  make_figures.py' -ForegroundColor Cyan
Write-Host ('-' * 74) -ForegroundColor DarkGray
Push-Location $code
& $py -X utf8 -B make_figures.py
$rc = $LASTEXITCODE
Pop-Location
if ($rc -ne 0) {
    Write-Host '  make_figures.py failed.' -ForegroundColor Red
    Restore-Published
    exit 1
}

New-Item -ItemType Directory -Path $rerun -Force | Out-Null
Move-Item -LiteralPath (Join-Path $PSScriptRoot 'results') -Destination (Join-Path $rerun 'results')
Move-Item -LiteralPath (Join-Path $PSScriptRoot 'figures') -Destination (Join-Path $rerun 'figures')
Restore-Published

# --- 3  published vs new ---------------------------------------------------
Write-Host ''
Write-Host ('-' * 74) -ForegroundColor DarkGray
Write-Host '  3/4  diff_results.py   (published run vs this run)' -ForegroundColor Cyan
Write-Host ('-' * 74) -ForegroundColor DarkGray
& $py -X utf8 -B (Join-Path $code 'diff_results.py') (Join-Path $PSScriptRoot 'results') (Join-Path $rerun 'results')
$diffCode = $LASTEXITCODE

# --- 4  the checks ---------------------------------------------------------
Write-Host ''
Write-Host ('-' * 74) -ForegroundColor DarkGray
Write-Host '  4/4  verify.ps1   (the package against the published results)' -ForegroundColor Cyan
Write-Host ('-' * 74) -ForegroundColor DarkGray
& (Join-Path $PSScriptRoot 'verify.ps1')
$verifyCode = $LASTEXITCODE

Write-Host ''
Write-Host ('=' * 74)
Write-Host ('The new run is in ' + $rerun + '; results and figures are the published ones.')
if ($diffCode -eq 0 -and $verifyCode -eq 0) {
    Write-Host 'Reproduced: nothing the paper relies on moved on this machine.' -ForegroundColor Green
    exit 0
}
if ($diffCode -ne 0) {
    Write-Host 'Some values moved; the list is above.' -ForegroundColor Yellow
    Write-Host 'Wall-clock columns always differ, and on another machine the'
    Write-Host 'trajectory-error norms and the iteration counts move by percent -'
    Write-Host 'the paper does not quote them to that precision. Anything else we'
    Write-Host 'would like to hear about: please open an issue with the output of'
    Write-Host 'code\check_environment.py.'
}
if ($verifyCode -ne 0) {
    Write-Host 'A check failed; see the messages above.' -ForegroundColor Red
}
exit 1
