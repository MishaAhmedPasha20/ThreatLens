[CmdletBinding()]
param(
    [switch]$SkipFrontend,
    [switch]$SkipDockerChecks
)
$ErrorActionPreference = "Stop"
$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location $root

function Assert-Command {
    param([string]$Name)
    if (-not (Get-Command $Name -ErrorAction SilentlyContinue)) {
        throw "Required command '$Name' was not found. Install it from its official source and retry."
    }
}

Assert-Command python
Assert-Command git
python -c "import sys; sys.exit(sys.version_info[:2] != (3, 14))"
if ($LASTEXITCODE -ne 0) { throw "Use Python 3.14." }
if (-not $SkipFrontend) {
    Assert-Command node
    Assert-Command npm.cmd
    node -e "process.exit(process.versions.node.split('.')[0] === '24' ? 0 : 1)"
    if ($LASTEXITCODE -ne 0) { throw "Use Node.js 24." }
}
if (-not (Test-Path ".venv\Scripts\python.exe")) {
    python -m venv .venv
    if ($LASTEXITCODE) { throw "Virtual environment creation failed." }
}
$python = Join-Path $root ".venv\Scripts\python.exe"
& $python -c "import sys; sys.exit(sys.version_info[:2] != (3, 14))"
if ($LASTEXITCODE) { throw "The existing virtual environment must use Python 3.14." }
& $python -m pip install --disable-pip-version-check --only-binary=:all: -r backend/requirements-windows-py314.txt
if ($LASTEXITCODE -ne 0) { throw "Python dependency installation failed." }
& $python -m pip check
if ($LASTEXITCODE -ne 0) { throw "Python dependency check failed." }
if (-not $SkipFrontend) {
    Push-Location frontend
    try {
        npm.cmd ci --ignore-scripts --no-audit --no-fund
        if ($LASTEXITCODE -ne 0) { throw "Frontend dependency installation failed." }
        npm.cmd run lint
        if ($LASTEXITCODE -ne 0) { throw "Frontend lint failed." }
        npm.cmd test
        if ($LASTEXITCODE -ne 0) { throw "Frontend tests failed." }
        npm.cmd run build
        if ($LASTEXITCODE -ne 0) { throw "Frontend build failed." }
    } finally { Pop-Location }
}
if (-not $SkipDockerChecks) {
    Assert-Command docker
    $engine = docker --context desktop-linux info --format '{{.OSType}}'
    if ($LASTEXITCODE -ne 0 -or $engine -ne "linux") {
        throw "A running Linux Docker engine is required. Start Docker Desktop and retry."
    }
    docker --context desktop-linux compose version
    if ($LASTEXITCODE -ne 0) { throw "Docker Compose is unavailable." }
    & $python -I scripts/check_images.py
    if ($LASTEXITCODE -ne 0) { throw "Pinned scanner images are unavailable or invalid." }
    & $python -I scripts/check_advisories.py
    if ($LASTEXITCODE -ne 0) { throw "Approved offline advisory archive is unavailable or invalid." }
}
& $python -I scripts/check_workspace.py
if ($LASTEXITCODE -ne 0) { throw "Workspace verification failed." }
Write-Host "ThreatLens setup checks passed. Run scripts/start.ps1 to open the local dashboard."
