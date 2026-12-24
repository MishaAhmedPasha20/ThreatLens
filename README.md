# ThreatLens — AI Security Vulnerability Investigator

Security reviewers often have to reconstruct why a scanner flagged a line or package. ThreatLens aims to keep the original observation, supporting and conflicting evidence, a suggested response and the reviewer’s decision together.

**Local dashboard, review and evaluation.** The repository includes [19 synthetic development cases](fixtures/README.md), fixture tests and a local workspace check. Use the [dashboard guide](docs/DASHBOARD.md) to build the UI, migrate SQLite and start the local server.

**Release limitation.** The default mock workflow passed on Windows. The optional local Qwen 3B provider returned 48 validated suggestions with zero timeouts at the 60-second setting. All 48 deferred to a reviewer. Binary decision coverage was 0/32, including six severe misses. See [measured results](docs/EVALUATION.md).

## Workflow

```mermaid
flowchart LR
  A[Approved snapshot] --> B[Isolated workers]
  B --> C[Raw results]
  C --> D[Normalized findings]
  D --> E[Bounded investigation]
  G[Curated guidance and excerpts] --> E
  E --> F[Validated suggestion]
  F --> H[Human review]
  H --> I[Reports and evaluation]
```

For example, a reviewer could inspect a reported package version, check the advisory evidence and request more information if the resolved version is missing. A reviewer could override the suggestion without changing the scanner record.

## Local installation and startup

[v0.1.0-rc.2 release notes](RELEASE_NOTES.md) | [Demo and screenshots](docs/PORTFOLIO.md) | [Dependency inventory](docs/DEPENDENCIES.md)

Extract the GitHub source ZIP to a private folder. Windows requires Python 3.14, Git, Node 24 with npm and Docker Desktop running Linux containers. First provision the pinned images and approved offline PyPI archive described in [Windows setup](docs/WINDOWS_SETUP.md). Setup installs dependencies and checks existing scanner resources. Stop the API and worker and back up any existing database before startup.

```powershell
.\scripts\setup.ps1
.\scripts\start.ps1 -NoBrowser
```

Open http://127.0.0.1:8000 after startup. Follow the [dashboard guide](docs/DASHBOARD.md) to approve the synthetic snapshot. For each queued job run `.\.venv\Scripts\python.exe -m backend.app.jobs` in a second terminal. Only the trusted launcher runs scanners. Stop the server with Ctrl+C.

| Platform | Evidence |
| --- | --- |
| Windows with Docker Desktop and WSL 2 | Clean Python and npm setup, startup, isolated scans, review and exports verified using pre-provisioned scanner resources |
| Linux | Untested setup.sh and start.sh, no verified scanner support |
| macOS | Untested setup.sh and start.sh, no verified scanner support |

![Synthetic dashboard overview](docs/demo/overview.png)

## Components

1. Isolated Semgrep and OSV-Scanner workers on Linux containers. Windows Docker Desktop/WSL 2 is tested. Linux and macOS are not tested.
2. FastAPI, Pydantic, Uvicorn, SQLAlchemy, Alembic and SQLite FTS5 for local evidence.
3. Deterministic mock investigations by default. See the [optional local Ollama protocol and results](docs/EVALUATION.md). The [example settings](.env.example) are inactive. No paid API is required or implemented.
4. React, TypeScript, Vite, Tailwind, React Router and Recharts for review and exports.
5. Compare scanner-only and assisted decisions on the same held-out synthetic cases. Measure missed severe findings, citation validity, abstention and unauthorized actions. See [criteria](docs/MILESTONES.md).
6. CI, demonstration, screenshots and release review.

Use only approved data. Keep private source, results and secrets outside Git. Read [security assumptions](SECURITY.md), [architecture](docs/ARCHITECTURE.md) and [current progress](PROGRESS.md) before contributing.

## M1 fixture validation

From the root with the existing Windows virtual environment:

```powershell
.\.venv\Scripts\python.exe -m pytest -q backend/tests
.\.venv\Scripts\python.exe -m ruff check backend/tests
.\.venv\Scripts\python.exe -m pip check
```

For a new Windows environment with Python 3.14, run `scripts/setup.ps1` after reviewing its dependency and frontend downloads. The pinned requirements files record the Python environment. With the approved BusyBox digest cached on desktop-linux, setup checks the offline worker resources. See Windows setup for tested platforms and observed limits.

## M1 offline prerequisites

Run python -I scripts/check_images.py and python -I scripts/check_advisories.py after approved downloads. These check pinned tool versions and the PyPI archive independently. See [Windows setup](docs/WINDOWS_SETUP.md). The smoke tests below cover only the pinned fixtures.

## Run the M1 baseline

Use the native Windows 3.14 virtual environment with the three pinned images and approved archive already cached. Run from the trusted repository root.

```powershell
python -I scripts/check_workspace.py
python -I scripts/check_worker.py
.\.venv\Scripts\python.exe -m scripts.check_timeout
.\.venv\Scripts\python.exe -m backend.app.baseline
.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider backend/tests
.\.venv\Scripts\python.exe -m ruff check backend scripts
```

The CLI accepts no project paths. It prints a run ID and each tool's status, exit code and observation count. Any incomplete tool makes the overall command fail. Inspect ignored .threatlens/runs/<run-id>/<tool>/ for run.json, captured stdout and stderr, and findings.json on success. Do not commit these files.

On the approved fixtures one local rule matched the dummy marker once in 17 Python excerpts. OSV recognized both fictional package versions and returned zero advisories. This narrow check measures pipeline behavior only. See [worker design](docs/ARCHITECTURE.md) and [security limits](SECURITY.md).

## M2 backend and retrieval

Start with the [M1 test and study guide](docs/M1_LAB.md). The [M2 lab](docs/M2_LAB.md) covers migrations, loopback serving, approvals, scans, evidence and search. Run the disposable end-to-end test with cached resources:

```powershell
.\.venv\Scripts\python.exe -m scripts.check_backend
```

## M3 mock investigation

Follow the [M3 lab](docs/M3_LAB.md) to upgrade and inspect a report. The disposable backend check now includes mock investigation and citation replay. All suggestions require human review. No external model is active.

## Demo and verification

- [Launch and review](docs/DASHBOARD.md) with the signed-off synthetic fixture and separate trusted worker.
- [Evaluation method and limitations](docs/EVALUATION.md) with per-case data and severe abstentions.
- [Portfolio, sample exports and interview notes](docs/PORTFOLIO.md).

![Synthetic desktop dashboard](docs/demo/overview.png)

The mock abstained on every held-out binary case. The dashboard is a demonstration of evidence handling and review controls. Do not use this prototype for production decisions.

## License

Copyright (c) 2026 Misha Ahmed Pasha. Original ThreatLens code is available under the [MIT License](LICENSE). Dependencies, scanners, advisory data and optional model weights retain their [separate licenses and notices](docs/DEPENDENCIES.md).
