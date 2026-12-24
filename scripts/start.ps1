[CmdletBinding()]
param([switch]$NoBrowser)
$ErrorActionPreference = "Stop"
$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location $root
$python = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) { throw "Run scripts/setup.ps1 first." }
if (-not (Test-Path "frontend/dist/index.html")) { throw "Frontend build missing. Run scripts/setup.ps1." }
$engine = docker --context desktop-linux info --format '{{.OSType}}'
if ($LASTEXITCODE -ne 0 -or $engine -ne "linux") { throw "Start Docker Desktop with Linux containers first." }
& $python -m backend.app.database
if ($LASTEXITCODE -ne 0) { throw "Database migration failed." }
if (-not $NoBrowser) {
    Start-Process "http://127.0.0.1:8000"
}
& $python -m uvicorn backend.app.api:app --host 127.0.0.1 --port 8000 --no-proxy-headers --no-access-log
