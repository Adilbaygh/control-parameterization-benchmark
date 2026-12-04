<#
.SYNOPSIS
    Check this package against the result files it ships with.

.DESCRIPTION
    Recomputes nothing; takes about a minute.

      1  environment   this interpreter against the one that wrote results/
      2  unit tests    18 tests over the parameterizations and the solutions
      3  equations     the 27 equations of the paper against the code
      4  numbers       the 35 numbers the paper quotes against results/
      5  tables        tables.md rebuilt from results/ and compared

    Returns 0 if every step passes, 1 otherwise.

    Wall-clock timings belong to the machine that produced them. They are
    reported when they differ but do not fail the run.

.EXAMPLE
    .\verify.ps1
#>

param()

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
Write-Host ('Verifying the package   ' + (Get-Date -Format 'yyyy-MM-dd HH:mm'))
Write-Host ('Python : ' + $py)

$report = New-Object System.Collections.ArrayList

function Invoke-Step {
    param([string]$Name, [scriptblock]$Body)

    Write-Host ''
    Write-Host ('-' * 74) -ForegroundColor DarkGray
    Write-Host ('  ' + $Name) -ForegroundColor Cyan
    Write-Host ('-' * 74) -ForegroundColor DarkGray

    $global:LASTEXITCODE = 0
    $sw = [System.Diagnostics.Stopwatch]::StartNew()
    & $Body
    $rc = $LASTEXITCODE
    $sw.Stop()

    if ($rc -eq 0) {
        Write-Host '  -> PASS' -ForegroundColor Green
    } else {
        Write-Host ('  -> FAIL (exit ' + $rc + ')') -ForegroundColor Red
    }
    [void]$report.Add([pscustomobject]@{
        Step    = $Name
        Result  = $(if ($rc -eq 0) { 'PASS' } else { 'FAIL' })
        Seconds = [math]::Round($sw.Elapsed.TotalSeconds, 1)
    })
}

Invoke-Step '1/5  environment' {
    & $py -X utf8 -B (Join-Path $code 'check_environment.py')
}

Invoke-Step '2/5  18 unit tests' {
    Push-Location $code
    & $py -X utf8 -B -m pytest -q
    Pop-Location
}

Invoke-Step '3/5  27 equations against the code' {
    & $py -X utf8 -B (Join-Path $code 'check_formulas.py')
}

Invoke-Step '4/5  35 quoted numbers against results/' {
    & $py -X utf8 -B (Join-Path $code 'check_manuscript_numbers.py')
}

Invoke-Step '5/5  tables rebuilt from results/' {
    & $py -X utf8 -B (Join-Path $code 'check_tables_unchanged.py')
}

Write-Host ''
Write-Host ('=' * 74)
$report | Format-Table -AutoSize | Out-Host

$failed = @($report | Where-Object { $_.Result -ne 'PASS' })
if ($failed.Count -gt 0) {
    Write-Host ($failed.Count.ToString() + ' step(s) failed; see the messages above.') -ForegroundColor Red
    exit 1
}

Write-Host 'All checks passed: the code, the results and the published numbers agree.' -ForegroundColor Green
exit 0
