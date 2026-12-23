# ThreatLens progress

## 2026-12-22 - Repository safeguards

- Started from setup commit 2924489 on main.
- Expanded .gitignore and initialized CHANGELOG.md.

## Development workflow

Review the full staged diff before each commit. Check for credentials, API keys, confidential source snapshots, and sensitive scan results, including in files that Git already tracks. Use descriptive commit messages and recommend commits at meaningful milestones. Update both project logs for important changes. Preserve history and obtain explicit approval before pushing.

## Milestone 0 - planning and initialization

- [x] Inspect existing files, main history and origin without contacting GitHub.
- [x] Inventory native tools and check SQLite FTS5.
- [x] Document requirements, architecture, database, risks and acceptance gates.
- [x] Verify documentation links and Git exclusions.
- [x] Owner approved continuation after M0.
- [x] M1 - Scanner baseline committed at 8f9ace6
- [x] M2 - Backend and retrieval implemented, owner review pending
- [ ] M3 - Investigator
- [ ] M4 - UI and review
- [ ] M5 - Evaluation and hardening
- [ ] M6 - Portfolio and release preparation

See [acceptance criteria](docs/MILESTONES.md). WSL reports virtualization unavailable. Docker CLI missing, engine and Compose unverified. Python 3.12 not listed. No runtime bug assessment possible. Development fixture labels and tests were completed in M1. No scanner execution until isolation is available.

Changed .gitignore, PROGRESS.md and CHANGELOG.md. Added AGENTS.md, PROJECT_CONTEXT.md, README.md, SECURITY.md, .env.example, docs/{ARCHITECTURE,DATABASE,MILESTONES,WINDOWS_SETUP}.md and scripts/check_workspace.py.

Offline checks passed for 10 documents and local links, 20 Git paths and SQLite FTS5. git diff --check passed with a line-ending warning. Mermaid rendering and runtime suites were not tested. No application exists yet.
Previous checkpoint 2026-12-22T22:24:30.5964712+05:00

## M1 - Docker setup history

- [x] Added fixtures/README.md, fixtures/development/cases.json and backend/tests/test_fixtures.py. 19 inert development examples and 16 passing validation tests.
- [x] Created ignored native Python 3.14.7 .venv. Captured backend/requirements-windows-py314.txt. Ruff, pip check, SQLite FTS5, 10 document checks and 20 Git path checks passed.
- [x] Updated README, context, tracker, changelog, security and Windows setup.
- [x] Windows restart completed for Docker Desktop and WSL 2 configuration. Previous checks showed virtualization unavailable and Docker CLI missing. No scanner tests run.
- [x] Reopen the same local workspace. Follow [restart diagnostics](PROJECT_CONTEXT.md#windows-restart-checkpoint) to check WSL 2, Docker client and server, Linux engine mode and Compose.
- [x] Only after verification, continue M1 worker isolation and scanner integration. Keep all local changes unstaged and uncommitted unless authorized.
Previous update 2026-12-22T23:02:14.4619123+05:00

## 2026-12-23 - M1 Linux worker probe

Docker Desktop on desktop-linux served Linux x86_64 on a WSL 2 kernel, client and server 29.10.2, Compose v5.8.1. Desktop status and wsl -l -v reported stopped despite successful execution. The approved BusyBox 1.37.0 digest passed python -I scripts/check_worker.py with a synthetic mount, UID 65534, denied input and root writes, writable scratch, loopback only and cgroup limits of half a CPU, 64 MiB and 32 processes. No scanner ran. Timeout cleanup remains untested.

Verification passed for 16 fixture tests (cache disabled after a cache directory warning), Ruff across scripts and backend after explicit subprocess exit handling, pip check, workspace links, Git exclusions, FTS5 and git diff --check (existing line ending warning). Scanner downloads subsequently approved. Normalization, duplicate handling, bounded output and independent scanner failures remain open.

## 2026-12-23 - M1 scanner prerequisites

Approved registry downloads completed. scripts/check_images.py pins the resolved digests and verified Semgrep 1.189.0 and OSV-Scanner 2.8.1 offline as UID 65534 without host mounts. scripts/check_advisories.py verified the separately approved PyPI all.zip snapshot downloaded on 2026-12-23 by SHA-256 and CRC (27,432 archive entries). Git ignores the archive. No claim of advisory freshness or scanner coverage. 25 tests passed including independent image failures, simulated timeout cleanup and missing or modified data. Ruff passed. No project scan performed. Next implement bounded synthetic worker runs with a local marker rule and read-only PyPI cache, validate JSON and preserve provenance before normalization. Stay in M1.

## 2026-12-23 - M1 scanner baseline ready for review

Starting revision 5348c76. Two completed offline runs on the approved synthetic development data produced identical normalized results. Semgrep 1.189.0 scanned 17 Python excerpts with one local marker rule and reported one INFO observation in credential-a.py. OSV-Scanner 2.8.1 loaded the approved PyPI archive and parsed both fictional package manifests with zero matches. No observed duplicates. Positive advisory and duplicate scenarios used mock unit records only. No exploitability or accuracy inference.

Verified raw sizes, SHA-256 and normalization replay for both runs. Live BusyBox mount, user, capability, loopback and cgroup checks passed. The same launcher removed a sleeping probe on timeout and Docker inspection confirmed worker restrictions. The 50 backend tests passed with pytest caching disabled, including output bounds, malformed and partial JSON, missing data, scope checks, independent failures and stable duplicate links. Ruff passed after import and literal formatting fixes. No additional downloads, native scans, target execution or M2 work.

Next review this uncommitted baseline with the owner. Wait for explicit M2 approval before starting database migrations and foreign key tests. Remaining limits include a single marker rule, no positive live advisory, trusted local host and no arbitrary project ingestion.
Final checks passed for 10 documents and links, 20 Git paths, SQLite FTS5, pip check and git diff --check with Windows line-ending warnings. No staged files.

## 2026-12-23 - M2 backend ready for review

Owner approved M2 following M1 commit 8f9ace6. Added [M1 study and testing](docs/M1_LAB.md) and [M2 backend lab](docs/M2_LAB.md). Implemented Alembic 0001, SQLite constraints and FTS, synthetic registration, approval, queue, worker recovery, raw storage, scoped evidence, curated references and loopback FastAPI. Existing pins were used without downloads.

The sandbox blocked the asyncio socket pair. Default temporary directory permissions caused 23 setup errors. Reran in the authorized owner context with a fresh ignored test directory. All 66 tests passed including a real Windows junction rejection. Starlette warns about the pinned httpx TestClient integration. Disposable integration verified Semgrep 1, OSV 0, raw reference and top-ranked marker excerpt. Local Uvicorn returned 200, 201 and 422 for health, registration and invalid path and was shut down. No persistent user database was initialized. Only synthetic input was tested. Ruff, pip check, 12 documents, 22 Git paths, FTS5 and diff checks passed.

Next review and commit M2 if accepted. Wait for explicit M3 approval before implementing the deterministic mock investigator and scoped tool policy. No M3 code, staging, commits or pushes in this step.
