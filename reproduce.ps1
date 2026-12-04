<#
.SYNOPSIS
    Recompute everything and compare with the published results.

.DESCRIPTION
    A thin wrapper: the work lives in main.py, which runs the same on every
    operating system.  You can equally well type

        python main.py reproduce

.EXAMPLE
    .\reproduce.ps1
#>

param([Parameter(ValueFromRemainingArguments = $true)]$Rest)

$ErrorActionPreference = 'Continue'
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch { }
$env:PYTHONIOENCODING = 'utf-8'
$env:PYTHONUTF8 = '1'

Set-Location -LiteralPath $PSScriptRoot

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

& $py -X utf8 -B (Join-Path $PSScriptRoot 'main.py') reproduce @Rest
exit $LASTEXITCODE
