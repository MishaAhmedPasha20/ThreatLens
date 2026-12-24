# Milestone 2 backend lab

Use native Windows PowerShell from the repository root, the pinned 3.14 environment and the cached resources from the [M1 lab](M1_LAB.md). No cloud services are needed. Only fixtures/development is eligible.

## Automated checks

```powershell
$python = '.\.venv\Scripts\python.exe'
New-Item -ItemType Directory -Force .threatlens | Out-Null
$testFolder = ".threatlens/test-$([guid]::NewGuid().ToString('N'))"
& $python -m pytest -q -p no:cacheprovider backend/tests --basetemp $testFolder
& $python -m ruff check backend scripts
& $python -m scripts.check_backend
```

Use a fresh test folder on every invocation. Pytest clears its base directory. The last command runs FastAPI in process, uses a disposable private database, launches both offline scanners, verifies the result and removes the disposable copy. Expected output includes completed, OSV 0, Semgrep 1 and a verified first ranked excerpt.

## Persistent local API

In terminal one run the migration and start a loopback-only listener.

```powershell
.\.venv\Scripts\python.exe -m backend.app.database
.\.venv\Scripts\python.exe -m uvicorn backend.app.api:app --host 127.0.0.1 --port 8000 --no-proxy-headers --no-access-log
```

In terminal two use the same project root. First register the synthetic source and inspect the proposed snapshot.

```powershell
$api = 'http://127.0.0.1:8000/api/v1'
Invoke-RestMethod "$api/health"
function Submit-ThreatLensJson($url, $value) {
    Invoke-RestMethod -Uri $url -Method Post -ContentType 'application/json' -Body ($value | ConvertTo-Json -Compress)
}
$repo = Invoke-RestMethod "$api/repositories" | Select-Object -First 1
if (-not $repo) { $repo = Submit-ThreatLensJson "$api/repositories" @{root='fixtures/development'} }
$snap = Submit-ThreatLensJson "$api/repositories/$($repo.id)/snapshots" @{}
$snap
```

Confirm the digest matches CASES in backend/app/baseline.py and review fixtures/development/cases.json. The digest is for the LF-normalized fixture. After confirming approval, use the same terminal to enqueue and consume one job.

```powershell
$base = "$api/snapshots/$($snap.id)"
Submit-ThreatLensJson "$base/approvals" @{digest=$snap.digest}
$job = Submit-ThreatLensJson "$base/scans" @{}
$job
.\.venv\Scripts\python.exe -m backend.app.jobs
Invoke-RestMethod "$base/scans"
$scan = "$base/scans/$($job.id)"
Invoke-RestMethod "$scan/runs"
$findings = Invoke-RestMethod "$scan/findings"
$findings
if ($findings) { Invoke-RestMethod "$base/findings/$($findings[0].id)/evidence" }
Invoke-RestMethod "$base/excerpts?q=DUMMY_ONLY_NEVER_VALID"
Invoke-RestMethod "$api/guidance?q=marker"
Invoke-RestMethod "$base/audit?limit=10"
```

The worker claims the oldest queued job. If other jobs were queued first, check the job ID and run the worker again as needed. Stop Uvicorn with Ctrl+C. Run the worker once after a crash to reconcile interrupted jobs. A retry requires a new POST to scans. A repeated approval returns 409.

The OpenAPI document is at /openapi.json on the local listener. Use GET for inspection. Send JSON objects for POST, including an empty object for snapshot creation and queueing. Consult [security limits](../SECURITY.md) before using the API. No UI or authentication is included.

## Compatibility with M3

The migration now targets 0002. The disposable check also runs the [mock investigation](M3_LAB.md) after verifying the scan.
