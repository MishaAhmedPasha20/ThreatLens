# ThreatLens changelog

## Unreleased

- Expanded Git exclusions for local credentials, confidential source snapshots, scanner output, and development artifacts.
- Added a progress log for implementation milestones and verification.

### 2026-12-22 - Milestone 0

- Documented native setup, environment gaps, trust boundaries, relational design, AI permissions, evaluation protocol and milestone gates.
- Added agent instructions, context handoff, safe example settings and offline initialization checks.
- Reserved private runtime storage and allowed narrowly scoped curated SARIF examples.
- Verified 10 documents and local file links, 20 Git path expectations and SQLite FTS5.

### 2026-12-22 - M1 development fixtures

- Added 19 synthetic examples, including fictional dependency boundaries, and validation for labels, pair integrity, split, duplicate references and invalid records. All 16 tests passed.
- Recorded Windows Python 3.14.7 virtual environment pins. Ruff, pip check and offline workspace checks passed. Docker integration pending.

### 2026-12-22 - Windows restart checkpoint

- Saved the M1 handoff after 19 development cases and 16 passing fixture tests. No runtime code changed during this checkpoint.
- Docker Desktop and WSL 2 setup await a Windows restart. Previous checks found no Docker CLI and unavailable virtualization. Verify WSL status, a responding Linux Docker server and Compose before continuing M1 worker configuration. Scanner integration and isolation tests remain pending.

## 2026-12-23 - M1 Linux worker probe

Docker Desktop on desktop-linux served Linux x86_64 on a WSL 2 kernel, client and server 29.10.2, Compose v5.8.1. Desktop status and wsl -l -v reported stopped despite successful execution. The approved BusyBox 1.37.0 digest passed python -I scripts/check_worker.py with a synthetic mount, UID 65534, denied input and root writes, writable scratch, loopback only and cgroup limits of half a CPU, 64 MiB and 32 processes. No scanner ran. Timeout cleanup remains untested.

## 2026-12-23 - M1 scanner prerequisites

Approved registry downloads completed. scripts/check_images.py pins the resolved digests and verified Semgrep 1.189.0 and OSV-Scanner 2.8.1 offline as UID 65534 without host mounts. scripts/check_advisories.py verified the separately approved PyPI all.zip snapshot downloaded on 2026-12-23 by SHA-256 and CRC (27,432 archive entries). Git ignores the archive. No claim of advisory freshness or scanner coverage. 25 tests passed including independent image failures, simulated timeout cleanup and missing or modified data. Ruff passed. No project scan performed. Next implement bounded synthetic worker runs with a local marker rule and read-only PyPI cache, validate JSON and preserve provenance before normalization. Stay in M1.

### 2026-12-23 - M1 isolated baseline

- Added a fixed synthetic launcher, local Semgrep marker, read-only OSV cache, bounded evidence capture and independent run records.
- Added strict scoped adapters, stable snapshot fingerprints and non-destructive duplicate links.
- Verified two runs with identical normalized results, 50 tests and live timeout cleanup. One dummy marker and zero fictional package advisory matches.

### 2026-12-23 - M2 backend and retrieval

- Added the M1 study lab and M2 local API demonstration.
- Added transactional Alembic migration, sealed synthetic approvals, recoverable queue and separate worker command.
- Preserved raw streams and scoped evidence, indexed excerpt and guidance text, and tested FastAPI restrictions.
- Verified 66 tests and an end-to-end disposable offline scan. No new dependencies.

### 2026-12-23 - M3 mock investigator

- Added scoped evidence tools, citation enforcement and mandatory review.
- Added revision 0002, immutable investigation history and scoped FastAPI endpoints.
- Verified 93 tests and offline scanner-to-mock integration. Added the M3 lab.

### 2026-12-23 - M4 review dashboard

- Added React and TypeScript UI, append-only scoped review migration, latest-decision summary and sanitized JSON, Markdown, HTML and SARIF.
- Verified desktop and mobile flows in Chrome with cached scanners and disposable data.

### 2026-12-23 - M5 evaluation

- Froze 48 held-out hypothetical reports and measured matched outcomes, citation membership, severe abstentions, duplicate links and a denied tool probe.
- Reported zero binary decision coverage with the mock. Retested isolation and timeout cleanup.

### 2026-12-23 - M6 portfolio preparation

- Added a Windows GitHub Actions workflow, synthetic examples, screenshots, interview notes and release checklist.
- Verified 97 Python tests and three frontend tests locally. Hosted CI remains pending.
