<#
.SYNOPSIS
    Recompute everything from scratch and compare with the published results.

.DESCRIPTION
    Takes 20-30 minutes.

      0  the published results/ are copied to results_as_published/
      1  code\run_experiments.py   four self-tests, then every experiment.
                                   Writes nothing if a self-test fails
      2  code\make_figures.py      the figures, from results/
      3  code\diff_results.py      published vs new, value by value
      4  .\verify.ps1              the five checks

    Only the wall-clock columns are expected to differ: they belong to the
    machine that produced them.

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
Write-Host 'The published files are copied to results_as_published\ first.'
if (-not $Yes) {
    $answer = Read-Host 'Continue? (y/yes)'
    if ($answer -notmatch '^y') {
        Write-Host 'Cancelled.'
        exit 0
    }
}

# --- 0  keep the published results -----------------------------------------
$published = Join-Path $PSScriptRoot 'results_as_published'
if (Test-Path -LiteralPath $published) {
    Remove-Item -LiteralPath $published -Recurse -Force
}
New-Item -ItemType Directory -Path $published -Force | Out-Null
Get-ChildItem -LiteralPath (Join-Path $PSScriptRoot 'results') -File |
    Copy-Item -Destination $published -Force
Write-Host ''
Write-Host ('Published results kept in ' + $published) -ForegroundColor Green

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
    Write-Host '  run_experiments.py failed; results/ was not changed.' -ForegroundColor Red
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
    exit 1
}

# --- 3  published vs new ---------------------------------------------------
Write-Host ''
Write-Host ('-' * 74) -ForegroundColor DarkGray
Write-Host '  3/4  diff_results.py   (published run vs this run)' -ForegroundColor Cyan
Write-Host ('-' * 74) -ForegroundColor DarkGray
& $py -X utf8 -B (Join-Path $code 'diff_results.py') $published (Join-Path $PSScriptRoot 'results')
$diffCode = $LASTEXITCODE

# --- 4  the checks ---------------------------------------------------------
Write-Host ''
Write-Host ('-' * 74) -ForegroundColor DarkGray
Write-Host '  4/4  verify.ps1' -ForegroundColor Cyan
Write-Host ('-' * 74) -ForegroundColor DarkGray
& (Join-Path $PSScriptRoot 'verify.ps1')
$verifyCode = $LASTEXITCODE

Write-Host ''
Write-Host ('=' * 74)
if ($diffCode -eq 0 -and $verifyCode -eq 0) {
    Write-Host 'Reproduced: this machine gives the published numbers.' -ForegroundColor Green
    Write-Host ('You can delete ' + $published)
    exit 0
}
if ($diffCode -ne 0) {
    Write-Host 'Some values moved; the list is above.' -ForegroundColor Yellow
    Write-Host 'Wall-clock columns are expected to move. Anything else is not,'
    Write-Host 'and we would like to hear about it - please open an issue with'
    Write-Host 'the output of code\check_environment.py.'
}
if ($verifyCode -ne 0) {
    Write-Host 'A check failed; see the messages above.' -ForegroundColor Red
}
Write-Host ('The published results are still in ' + $published)
exit 1
