# Run before git push or tagging a release.
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root

function Invoke-Py {
    param([string[]]$PyArgs)
    if (Get-Command py -ErrorAction SilentlyContinue) {
        & py -3 @PyArgs
        return
    }
    if (Get-Command python -ErrorAction SilentlyContinue) {
        & python @PyArgs
        return
    }
    throw "Python 3 not found (install Python 3.10+ or use py launcher)."
}

Write-Host "== Security scan =="
Invoke-Py @("scripts/security_scan_before_upload.py")
if ($LASTEXITCODE -ne 0) { throw "Security scan failed." }

Write-Host "== Tests =="
$env:PYTHONPATH = Join-Path $root "src"
Invoke-Py @("-m", "pip", "install", "-q", "-r", "requirements-dev.txt")
Invoke-Py @("-m", "pytest", "-q", "-m", "not integration")
if ($LASTEXITCODE -ne 0) { throw "Tests failed." }

Write-Host "pre_push_verify: OK"