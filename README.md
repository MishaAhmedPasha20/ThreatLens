# ThreatLens — AI Security Vulnerability Investigator

Security reviewers often have to reconstruct why a scanner flagged a line or package. ThreatLens aims to keep the original observation, supporting and conflicting evidence, a suggested response and the reviewer’s decision together.

**Local dashboard, review and evaluation.** The repository includes [19 synthetic development cases](fixtures/README.md), fixture tests and a local workspace check. Use the [dashboard guide](docs/DASHBOARD.md) to build the UI, migrate SQLite and start the local server.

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

## Windows quick start

Open the repository root in PowerShell with native Python and Git available.

```powershell
python -I scripts/check_workspace.py
git status --short --branch
```

No dependency installation or configuration is needed for this check. See [Windows setup](docs/WINDOWS_SETUP.md) for prerequisites, Docker diagnostics and future environment setup. See the M2 lab below for server commands.

## Components

1. Isolated Semgrep and OSV-Scanner workers on Linux containers.
2. FastAPI, Pydantic, Uvicorn, SQLAlchemy, Alembic and SQLite FTS5 for local evidence.
3. Deterministic mock investigations first. Optional Ollama and hosted OpenAI later. The [example settings](.env.example) are inactive. No paid API is required for the baseline.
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

For a new Windows environment with Python 3.14, use python -m venv .venv then .\.venv\Scripts\python.exe -m pip install -r backend/requirements-windows-py314.txt after approving downloads. These pins capture the local environment, including future backend dependencies. With the approved BusyBox digest cached on desktop-linux, run python -I scripts/check_worker.py for the offline isolation smoke test. See Windows setup for observed limits.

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
