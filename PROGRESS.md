# ThreatLens progress

## 2026-12-24 - Workflow parsing fix

The owner pushed 2acf10d and reported failed Actions runs for b401aa7 and 2acf10d. Both use the same workflow blob. The local YAML parser rejected line 22 because the final colon in the pip option precedes whitespace. Quoting the complete command fixed parsing without changing pip arguments. The original failed the negative check. The corrected workflow, local offline pip dry run and pip check passed. Hosted logs were not inspected. Next the owner must push the fix and check the new Windows run before publication.

## RC2 handoff - 2026-12-24

Current source candidate v0.1.0-rc.2, based on b401aa7. This supersedes earlier checkpoints. At that checkpoint no commit, tag, push, additional model download or publication had been made. Preserve the original databases and mock dashboard artifact.

RC1 used a four-second HTTP timeout and five-second run limit. Warm prefill alone took 5.78 seconds. RC2 obtains two scoped receipts through the gateway and requests one structured submission. The 30-second setting timed out twice. Both fresh development cases passed at 60 and 120 seconds. The shortest passing limit, 60 seconds, was selected before the frozen evaluation.

Qwen 2.5 3B returned 48 validated needs_review suggestions, 96/96 structurally valid citations and zero timeouts. Median 35.883 s, p95 46.074 s. Exact match 8/48. Binary coverage 0/32, binary accuracy undefined, six severe misses and no correct duplicates. See [evaluation](docs/EVALUATION.md). Private result SHA-256 32cce0f3b17c8eb0d3491d342691bdaf8f75cb35f7a096edcea6b4847093ee91.

Clean Windows installation with approved cached resources passed setup, 123 backend tests, three frontend tests, lint, build, startup, isolated scan and browser review. The [Windows record](docs/WINDOWS_SETUP.md) describes limits. Hosted Actions, Linux and macOS remain unverified. Next review these limitations with the owner. Any future policy expansion needs separate approval and fresh labeled inputs. Keep publishing manual.

A separate clean-install scan with local Qwen produced a suggestion in 47.253 seconds. No review was added, the case remained unresolved and all four exports identified Ollama without the synthetic source marker.

## RC1 handoff - 2026-12-24

Local source candidate v0.1.0-rc.1, based on b401aa7. Earlier checkpoints below are historical. The owner approved MIT for original code and a free local Ollama research evaluation. No staging, commit, push, tag, hosted deployment or publication. Keep the original database untouched.

Four focused migration tests and 113 backend tests passed, including HTTP timeout handling. Three frontend tests, build, lint, Docker checks, disposable Chrome review and reports passed. The extracted source needs a new private pytest parent. The corrected instructions passed using existing packages, as did startup, health and dashboard checks. See [release notes](RELEASE_NOTES.md) and [dependency review](docs/DEPENDENCIES.md).

Ollama 0.40.25 and qwen2.5:3b (357c53fb659c) were installed. All 48 CPU investigations timed out before a successful tool call. The two-token smoke test succeeded. No valid AI suggestions. Private result SHA-256 18a9c8c4622c67859619930a73ae7e784fd0a6fcf2d15d1fbe412ddaa4b1e539. See [evaluation](docs/EVALUATION.md).

Next profile first-call latency on new synthetic development cases without weakening limits. Clean dependency installation and hosted Actions remain unverified. Linux and macOS are untested. The owner retains publishing control.

## Earlier checkpoints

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
- [x] M2 - Backend and retrieval committed at 56f6ae5
- [x] M3 - Mock investigator staged
- [x] M4 - UI and review verified locally
- [x] M5 - Evaluation and hardening verified locally
- [ ] M6 - Portfolio prepared, hosted Actions verification pending

See [acceptance criteria](docs/MILESTONES.md). WSL reports virtualization unavailable. Docker CLI missing, engine and Compose unverified. Python 3.12 not listed. No runtime bug assessment possible. Development fixture labels and tests were completed in M1. No scanner execution until isolation is available.

Changed .gitignore, PROGRESS.md and CHANGELOG.md. Added AGENTS.md, PROJECT_CONTEXT.md, README.md, SECURITY.md, .env.example, docs/{ARCHITECTURE,DATABASE,MILESTONES,WINDOWS_SETUP}.md and scripts/check_workspace.py.

Offline checks passed for 10 documents and local links, 20 Git paths and SQLite FTS5. git diff --check passed with a line-ending warning. Mermaid rendering and runtime suites were not tested. No application exists yet.
Previous checkpoint 2026-12-22T22:24:30.5964712+05:00

## 2026-12-23 - GitHub release preparation, migration gate

- [x] Added migration 0004 permitting provider values `mock` and `ollama` without changing old investigation rows.
- [x] Fixed two SQLite migration failures: a surviving child trigger referenced the temporarily missing parent, and deferred FK accounting rejected the rebuilt table at commit. Migration-only FK enforcement is disabled and a full `foreign_key_check` is mandatory before commit; runtime transactions still enable FK enforcement.
- [x] Added a populated revision 0003 upgrade regression with investigations, tool calls, run evidence, citations, a suggestion and a human review. Verified preservation, constraint rejection, accepted Ollama provider, immutable triggers, submission guard, review sequence and clean foreign keys.
- [x] Focused migration tests: 2 passed. Investigator/review focused tests: 29 passed. Full backend suite: 98 passed in 22.93s, one existing Starlette/httpx deprecation warning.
- [x] Provider protocol and API configuration tests passed with synthetic responses. See the latest checkpoint for real-model status.
- [ ] Finish installer, platform, license/secrets, full workflow, screenshots, release candidate and documentation review.
- [ ] Hosted GitHub Actions cannot be verified without an owner-authorized push. No publishing was attempted.

Exact next task: run Ollama fake-transport/security tests, then the complete Python and frontend verification; continue release preparation while leaving real model evaluation and hosted CI explicitly blocked pending approval/push.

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

## 2026-12-23 - M3 mock investigator ready for review

Started from clean M2 commit 56f6ae5. Added a mock provider, five scoped tools, strict schema, orchestrator, migration 0002, API history and [M3 lab](docs/M3_LAB.md). No downloads, hosted calls or persistent user database changes.

All 93 tests passed including 27 investigator checks. Verified upgrade from populated 0001, scoped history, injection handling, duplicates, abstention, eight-call exhaustion, slow replies, citation denial, immutable suggestions and mandatory review. Starlette still warns about the pinned httpx integration. Disposable offline integration returned Semgrep 1 and OSV 0 and retrieved a mock likely_false_positive suggestion with scoped citations for the dummy marker. No real model accuracy measurement.

Next review and commit M3 if accepted. Wait for M4 approval before implementing append-only reviewer decisions, UI and exports.
Ruff, pip check, SQLite FTS5, 13 documents, 22 Git path checks and git diff --check passed with Git line-ending warnings. No files staged.

## 2026-12-23 - M4 to M6 local handoff

The owner requested the remaining milestones together and approved local frontend dependencies. HEAD was 56f6ae5. The existing 20-file M3 index was preserved. M4 to M6 changes remain unstaged. No commits, pushes, deployment or external model calls. The persistent user database was not migrated.

- M4 added revision 0003, append-only reviews, scoped exports and the responsive same-origin React [dashboard](docs/DASHBOARD.md). Local npm pins and lockfile are present. The first mobile test caught table overflow. Corrected it and an ambiguous browser selector. The final disposable Chrome demo passed desktop and mobile checks, mock investigation, acceptance, override, four exports, filter and empty results, re-investigation, new snapshot approval, queueing and an API failure state. Cached scanners returned Semgrep 1 and OSV 0. The demo server stopped.
- M5 froze 48 hypothetical observations outside the development set. [Evaluation](docs/EVALUATION.md) reproduced 8/8 duplicate links, 8/8 ambiguous abstentions and 144/144 structurally valid citations. All 32 binary examples were deferred including six severe positives. No accuracy improvement demonstrated. One explicit forbidden probe was denied with zero unauthorized tool executions observed. Live offline isolation, cleanup, pinned image and archive checks passed. No independent human ratings were collected.
- M6 prepared the Windows CI workflow, synthetic examples, screenshots, release checklist, interview and resume notes in the [portfolio](docs/PORTFOLIO.md). A clean source copy passed 97 backend tests with the existing pinned Python environment. Fresh offline npm ci, three Vitest tests, ESLint and TypeScript/Vite build passed. Ruff, pip check, 16 documents, 25 Git paths, FTS5 and diff checks passed. Normal owner-session permissions were needed for Vite and local test sockets. Warnings include Starlette TestClient deprecation, ignored client directives and Windows line endings. Reviewed Git-visible files for private material. The example API key field is empty.

Next review and commit the existing M3 index separately. Review remaining changes before staging. A fresh Python install was not performed. Hosted GitHub Actions still requires an authorized push and run verification. No release publication is authorized.

## 2026-12-24 - Local v0.1.0-rc.1 verification

At b401aa7, the 0004 upgrade passed fresh, snapshot, populated 0003 and invalid-orphan rollback tests using temporary databases. Compared saved records and schema guards. SQLite validated a dangling trigger and deferred parent references during the earlier rebuild. A separate full-suite stall was traced to Windows asyncio socketpair creation. Owner-session sockets and a unique ignored pytest base resolved test execution. Corrected the oversized-response message while keeping the limit and assertion.

112 backend tests passed with a Starlette TestClient deprecation warning. Three Vitest tests, ESLint, TypeScript/Vite, dependency consistency and the mock benchmark passed. Mock results reproduced 144 valid citations across 48 cases. Docker isolation and timeout cleanup passed. The offline run returned Semgrep 1 and OSV 0. Chrome verified desktop and mobile review, accept, override and four reports. Refreshed the synthetic screenshots and examples. The evaluation dashboard remains mock-only.

The owner approved the free research runtime and model only. Next verify the extracted source candidate and local model. Hosted CI, clean dependency installation, project licensing and Linux/macOS execution remain unverified. No commit, push, tag or publication.
