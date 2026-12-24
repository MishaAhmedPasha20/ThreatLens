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

### 2026-12-23 - Release preparation resumed

- Added migration 0004 for the optional Ollama provider, preserving populated investigation and human review history.
- Fixed the SQLite trigger and foreign-key behavior found by fresh and existing-database migration tests.
- Verified 2 focused migration tests, 29 investigator/review tests and 98 Python tests. Ollama model accuracy, hosted Actions and Linux/macOS compatibility remain unverified.

## 2026-12-24 - Local v0.1.0-rc.1 verification

At b401aa7, the 0004 upgrade passed fresh, snapshot, populated 0003 and invalid-orphan rollback tests using temporary databases. Compared saved records and schema guards. SQLite validated a dangling trigger and deferred parent references during the earlier rebuild. A separate full-suite stall was traced to Windows asyncio socketpair creation. Owner-session sockets and a unique ignored pytest base resolved test execution. Corrected the oversized-response message while keeping the limit and assertion.

112 backend tests passed with a Starlette TestClient deprecation warning. Three Vitest tests, ESLint, TypeScript/Vite, dependency consistency and the mock benchmark passed. Mock results reproduced 144 valid citations across 48 cases. Docker isolation and timeout cleanup passed. The offline run returned Semgrep 1 and OSV 0. Chrome verified desktop and mobile review, accept, override and four reports. Refreshed the synthetic screenshots and examples. The evaluation dashboard remains mock-only.

The owner approved the free research runtime and model only. Next verify the extracted source candidate and local model. Hosted CI, clean dependency installation, project licensing and Linux/macOS execution remain unverified. No commit, push, tag or publication.

### 2026-12-24 - Candidate review

- Applied the owner-approved MIT license and inventoried dependency and scanner terms separately.
- Fixed source ZIP ignore checks and documented the missing private pytest parent. PowerShell startup passed with existing dependencies.
- Distinguished HTTP timeouts from other failures. The final local suite passed 113 tests.
- Installed Ollama 0.40.25 and evaluated Qwen 3B locally. All 48 investigations timed out. No accuracy claim or publication.

### 2026-12-24 - v0.1.0-rc.2

- Profiled CPU-only inference. Replaced repeated model lookups with scoped gateway requests and one constrained submission. Added 30, 60 and 120 second options. The mock deadline stays at five seconds.
- Selected 60 seconds on two fresh synthetic cases. The frozen rerun completed with 0/48 timeouts, 48 deferrals, 96 valid citations and six severe misses. Decision coverage remained zero.
- Installed clean Windows dependencies and verified 123 backend and three frontend tests, startup, scanner isolation, desktop and mobile review and exports. Retained prior evaluation evidence. Hosted CI and non-Windows support remain unverified.

A separate clean-install scan with local Qwen produced a suggestion in 47.253 seconds. No review was added, the case remained unresolved and all four exports identified Ollama without the synthetic source marker.

## 2026-12-24 - Workflow parsing fix

The owner pushed 2acf10d and reported failed Actions runs for b401aa7 and 2acf10d. Both use the same workflow blob. The local YAML parser rejected line 22 because the final colon in the pip option precedes whitespace. Quoting the complete command fixed parsing without changing pip arguments. The original failed the negative check. The corrected workflow, local offline pip dry run and pip check passed. Hosted logs were not inspected. Next the owner must push the fix and check the new Windows run before publication.
