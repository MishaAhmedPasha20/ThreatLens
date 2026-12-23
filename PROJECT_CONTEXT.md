# ThreatLens handoff

**2026-12-23 - M2 backend implemented, awaiting review.** Local single-user application security triage for developers, AppSec, DevSecOps, analysts, students and authorized reviewers. Preserve the distinction between a scanner observation, an evidence-backed suggestion and a human decision. Never infer exploitability from an alert. Operating system and network scanning are out of scope.

## Implementation inventory

Initial main commit 2924489. Local origin targets the intended GitHub repository and main tracks origin/main. Remote visibility was not queried. Keep private. M0 and the M1 prerequisite checks are committed at 5348c76. M1 is committed at 8f9ace6. M2 is local. scripts/check_workspace.py checks initialization and backend/tests/test_fixtures.py validates 19 inert synthetic cases in fixtures/development/cases.json. The workspace check verifies local documentation, Git exclusions and FTS5. See the M2 handoff below. No investigator providers or evaluation results exist.

[Windows setup](docs/WINDOWS_SETUP.md) records tool versions, commands and blockers. Python 3.12 is preferred but absent from launcher inventory. Native 3.14.7 passed an in-memory FTS5 query. Native Python 3.14.7 .venv created. See backend/requirements-windows-py314.txt for exact installed versions including pytest, Ruff and future backend packages. Compatibility with 3.12 remains untested. Recheck after interpreter selection. Docker execution verified below. No known application bugs can be assessed yet.

## Build plan

Use [README](README.md) for stack and [acceptance criteria](docs/MILESTONES.md) for delivery and measurement. Pin supported versions and lock dependencies at introduction. Keep platform paths portable across Windows, Linux and macOS. Record only tested scanner languages and ecosystems. Prioritize bounded resource use, reproducible results, auditability, privacy, accessible UI and explicit failure states.

- M1 uses fixtures, scanner-configs and backend/app scanner adapters, normalizer and trusted worker launcher. Keep fixture inputs inert and distinguish mock dependency data from approved offline advisories. Preserve original results and duplicates.
- M2 adds backend migrations, tests, typed API, schemas, models, repositories, security, services and retrieval. [Relational design](docs/DATABASE.md) defines scope and history. [Architecture](docs/ARCHITECTURE.md) defines endpoints, job transitions, worker boundaries and decision records.
- M3 adds investigator providers, orchestrator, tools and validators. AI_PROVIDER defaults to mock, AI_MODEL identifies the optional model, OLLAMA_BASE_URL selects the local endpoint and OPENAI_API_KEY is a backend-only secret. These names are reserved, currently unread. ChatGPT subscription access is not an application API budget.
- M4 adds frontend/src pages, components, layouts, hooks, types and services plus backend reporting. Show real scan completeness, severity, categories, decision counts, progress, investigation evidence and uncertainty. Preserve disagreement and unresolved items.
- M5 adds evaluation and held-out cases. M6 adds workflows and portfolio material. Introduce directories alongside working content. No empty service stubs or speculative Compose file.

[Security policy](SECURITY.md) defines controls and tests. Treat all retrieved text as untrusted. Only allow the five documented tools. Denials must fail safely. No source transfer without approval.

## 2026-12-23 - M1 Linux worker probe

Docker Desktop on desktop-linux served Linux x86_64 on a WSL 2 kernel, client and server 29.10.2, Compose v5.8.1. Desktop status and wsl -l -v reported stopped despite successful execution. The approved BusyBox 1.37.0 digest passed python -I scripts/check_worker.py with a synthetic mount, UID 65534, denied input and root writes, writable scratch, loopback only and cgroup limits of half a CPU, 64 MiB and 32 processes. No scanner ran. Timeout cleanup remains untested.

## Windows restart checkpoint

Restart complete. Scanner prerequisites verified below. See PROGRESS.md.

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
