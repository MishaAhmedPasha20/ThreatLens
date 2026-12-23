# Milestone 1 lab and study guide

Start Docker Desktop. Open PowerShell in the trusted ThreatLens checkout with the existing Python 3.14 virtual environment. Use the same Windows account that owns the evidence. No downloads, admin shell or virtual environment activation are required.

## 1. Check prerequisites

```powershell
docker --context desktop-linux info --format '{{.OSType}}'
docker compose version
python -I scripts/check_workspace.py
python -I scripts/check_advisories.py
python -I scripts/check_images.py
```

Expect linux, a Compose version, successful workspace checks, 27,432 ZIP entries, Semgrep 1.189.0 and OSV-Scanner 2.8.1. If a command fails, stop and check the engine, local environment and cached resources. Never bypass a hash mismatch.

## 2. Check isolation and cleanup

```powershell
python -I scripts/check_worker.py
.\.venv\Scripts\python.exe -m scripts.check_timeout
```

Both commands must pass. The sleeping BusyBox probe should time out and be removed. Read scripts/check_worker.py and find the two writes expected to fail. Explain why scratch space remains writable.

## 3. Run the synthetic baseline

```powershell
.\.venv\Scripts\python.exe -m backend.app.baseline
```

Copy the first line, the run ID. Each remaining line gives the tool, status, exit code and observation count. Expect semgrep complete 0 1 and osv complete 0 0. An incomplete run has no reliable total.

## 4. Trace the observation

```powershell
$id = Read-Host 'Paste the run ID'
if ($id -notmatch '^[a-f0-9]{32}$') { throw 'Invalid run ID' }
foreach ($tool in 'semgrep','osv') {
    $folder = Join-Path ".threatlens/runs/$id" $tool
    $record = Get-Content "$folder/run.json" -Raw | ConvertFrom-Json
    $record | Select-Object tool,status,exit,count,duplicates
    if ($record.status -ne 'complete') { throw 'Incomplete run' }
    foreach ($stream in 'stdout','stderr') {
        $actual = Get-FileHash "$folder/$stream" -Algorithm SHA256
        if ($actual.Hash -ne $record.raw.$stream.sha256) { throw 'Evidence changed' }
    }
    Get-Content "$folder/findings.json"
}
```

Compare the marker in semgrep/stdout with credential-a.py in the normalized result. Check osv/stderr for the PyPI database load. Both package versions are fictional. Their mock threshold is separate from the real archive. Repeat step 3 and compare fingerprints. Raw timings may change.

## 5. Run just the M1 tests

```powershell
.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider backend/tests/test_fixtures.py backend/tests/test_images.py backend/tests/test_advisories.py backend/tests/test_baseline.py
.\.venv\Scripts\python.exe -m ruff check backend scripts
git status --short --branch
```

Expect 50 passing M1 tests. The private runs must stay out of Git. To study a negative test, rerun test_baseline.py with -k malformed -v. Leave the pinned inputs unchanged.

## Study sequence

1. Git and reproducibility. Explain the difference between tracked files, ignored evidence, a Python package pin and a Docker image digest.
2. Python. Trace pathlib, byte streams, subprocess argument lists, threads and deadlines in backend/app/worker.py.
3. Isolation. Sketch Windows, WSL 2, the Docker daemon and the container. Mark the read-only mounts, UID, dropped capabilities, network and resource limits.
4. Detection. Compare a local source pattern with dependency advisory matching. Explain false positives, missing context and why a zero count has limited meaning.
5. Evidence. Follow baseline.attempt into normalize.py. Explain the difference between byte integrity, provenance and a stable identity for deduplication.
6. Tests. Find a mock OSV positive, a real OSV negative and an incomplete run. Explain which conclusions each can support.
