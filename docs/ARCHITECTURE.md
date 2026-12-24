# Architecture and decisions

The synthetic workers, API, mock investigator and review dashboard are implemented. The local user controls approval. A code comment, scanner message or AI response has no authority to change policy.

## Data flow and trust boundaries

```mermaid
flowchart TD
  U[Untrusted local tree] --> V
  subgraph Host[Local trusted application]
    V[Validate paths and content] --> S[Immutable snapshot plus approval]
    S --> L[Fixed worker launcher]
    R[Bounded raw result store] --> N[Normalize and link duplicates]
    N --> DB[(SQLite and FTS5)]
    S --> DB
    DB --> T[Scoped evidence tools]
    T --> O[Orchestrator and validation]
    O --> Q[Human review queue]
    Q --> X[Escaped exports and evaluation]
    Q --> DB
  end
  subgraph Workers[Offline Linux isolation]
    A[Semgrep]
    B[OSV-Scanner]
  end
  L --> A
  L --> B
  A --> R
  B --> R
  P[Untrusted provider output] --> O
  O -->|Limited evidence| P
  H[Local reviewer via UI and API] --> Q
```

## Worker isolation

```mermaid
flowchart LR
  J[Approved job ID] --> L[Trusted launcher]
  L -->|Fixed argument list| C
  S[Snapshot and pinned inputs] -->|Read only| C
  subgraph Docker[Docker Desktop Linux worker]
    C[Non-root with no network] --> W[Limited scratch space]
  end
  W -->|Size and schema checks| R[Private results]
```

Separate adapters retain tool, image digest, rules or dataset version, timestamps, status, counts and errors. Validate structured JSON independently from exit status. Missing offline data, truncation, timeout and partial coverage must remain visible. Verify offline OSV behavior against selected official documentation before implementation. Updates require separate approval outside workers. Record freshness. Never substitute invented advisories.

## Investigation and human review

```mermaid
flowchart TD
  F[Finding and authorized scope] --> E[Retrieve evidence and guidance]
  E --> M[Mock or approved model]
  M --> A{Allowed request within budget?}
  A -->|Read| E
  A -->|Submit| V{Schema and citations valid?}
  A -->|Denied or exhausted| B[Record reason and require review]
  V -->|No| B
  V -->|Yes| D[Store suggestion]
  D --> R[Reviewer checks evidence]
  B --> R
  R -->|Accept or override| H[Append decision and notes]
  R -->|Request investigation| F
```

Tool gateway allows only get_finding(finding_id), read_source(file_id,start_line,end_line), search_guidance(query,limit), get_dependency_metadata(package_id) and submit_triage(result). Bind identifiers to the authorized run server-side. Enforce typed arguments, line bounds, byte limits, eight calls including retries, a deadline and redacted audit events for denials and successes. Fail closed on policy failure.

Use separate lexical indexes for approved excerpts and versioned guidance. Restrict by snapshot before returning ranked hits. Store path, optional symbol, lines and hash. Guidance needs title, URL, version if known, retrieval date and CWE or advisory links. Measure whether expected evidence appears in top-k results. Lexical matching can miss synonyms.

Strict Pydantic output requires finding ID, disposition (supported, likely_false_positive, duplicate, needs_review), priority (critical, high, medium, low, informational), evidence IDs, reason, recommendation, uncertainty and review_required=true. Capture contradictions and gaps. Validate evidence actually returned to this run and related finding scope. A valid citation may still fail to support a claim. Abstain when evidence is inadequate. Never auto-close or expose hidden reasoning.

## API and jobs

Proposed /api/v1 resources include health, repositories, snapshots and approvals, scans and runs, findings and evidence, investigations and suggestions, reviews and history, audit events, reports and exports, evaluations and metrics. Use GET for reads, POST for actions, 202 for queued work, 422 for invalid input, 404 for out-of-scope IDs and 409 for state conflicts. Restrict origins and sizes, paginate lists, filter by repository, snapshot, scanner, severity, CWE, disposition and review state. Publish typed OpenAPI contracts in M2.

Persist queued, running, completed, incomplete and failed states. Claim jobs transactionally. On restart reconcile stale running jobs and mark interrupted work explicitly before retry. Keep attempts separate. Never interpret an interrupted run as zero findings.

## Decision record

- **D1** Keep a modular Python application with a separate trusted launch path. A single local user does not yet justify distributed queues, microservices or Kubernetes.
- **D2** SQLite and FTS5 keep retrieval reproducible and local. Revisit server databases or embeddings only after measuring contention or retrieval misses.
- **D3** Mock first for deterministic policy tests and no API cost. Mock behavior cannot establish real model quality.
- **D4** Retain observations, recommendations and decisions separately so a reviewer can reconstruct disagreements. A duplicate link retains both originals.

## Implemented M1 worker flow

backend/app/baseline.py checks LF-normalized fixture and rule hashes, stages only synthetic source or manifests and verifies the staged archive. backend/app/worker.py fixes the Docker context, digests, options and arguments. Each invocation uses a fresh private run directory, two read-only mounts, bounded concurrent pipe readers and separate per-tool status. No Compose services are required. A failed preflight, launch, cleanup, timeout, oversize stream, scanner error or invalid report cannot produce a successful empty report.

backend/app/normalize.py requires complete input paths, expected versions or package identities and compatible exit codes. OSV must log loading the pinned database. JSON rejects duplicate keys, nonfinite numbers and unexpected shapes. At most 256 top-level results are accepted. Separate raw streams preserve scanner details. Each manifest includes UTC times, file hashes, image, command arguments, configuration digest, exit when available and evidence lengths and hashes.

Fingerprint v1 hashes canonical JSON containing the fixture digest, tool and relative path with rule and span or advisory, ecosystem, package and version. Severity is excluded. Exact canonical equality within a tool attempt links duplicate_of to the first zero-based index. Every observation remains available. Cross-run persistence remains future work.

## Implemented M2 boundaries

api.py exposes /api/v1 and local.py checks the peer, host, origin and request size. snapshots.py accepts one root, checks file identity and hashes, and projects 19 label-free inputs. Approval binds the verified snapshot. Queueing and execution repeat integrity checks.

database.py uses SQLAlchemy for Alembic upgrades and parameterized sqlite3 transactions at runtime. retrieval.py quotes literal FTS phrases and joins hits by stable IDs. jobs.py holds an OS lock while claiming and processing one job. A fresh consumer marks abandoned running jobs incomplete with reason interrupted. Retry creates a new job. Only the consumer launches M1 workers. It checks input and stream hashes and replays normalization before committing each run independently.

The API supports scoped snapshot, job, finding and audit pagination, tool and severity filters, and bounded evidence and reference searches. See the [M2 lab](M2_LAB.md).

## Implemented M3 investigation

POST an empty JSON object to /api/v1/snapshots/{sid}/findings/{finding}/investigations. GET the same collection for paginated IDs or append /{key} for a scoped report. Each synchronous operation creates a separate investigation.

investigator.py binds the observation to its approved snapshot and passes copied data to provider.py. triage.py defines strict contracts. gateway.py checks requests and issues evidence receipts. The file must match the finding. An OSV finding ID also serves as its package record ID. Only the exact synthetic dummy assignment supports likely_false_positive. Duplicate suggestions require a stored link. Other cases abstain with needs_review. The mock never concludes supported.

The server records suggested, denied, timeout, failed or exhausted outcomes. Only validated submissions create suggestions. Human decisions are separate M4 records.

## M4 to M6

FastAPI serves the compiled React application on the same local origin with hash navigation. Repository, snapshot, job, scanner, audit and investigation IDs come from the current database. The UI queues scans and polls during pending work. Docker execution stays in the trusted consumer.

Under /api/v1, GET and POST snapshots/{sid}/findings/{finding}/reviews read or append human decisions. Bind the latest investigation, compare sequence numbers and preserve prior records. GET snapshots/{sid}/scans/{job}/summary and /report return the selected job's sanitized state. A new investigation requires fresh review. GET evaluation reads the frozen local result artifact independently from user scans.

The held-out scorer uses an isolated database. Only projected observations reach the mock. See [evaluation](EVALUATION.md) and [portfolio](PORTFOLIO.md).

## Local provider selection

The API selects mock by default. Ollama requests use a proxy-free client that rejects redirects. The model receives only the scoped tool history and identifiers. The gateway applies the same policy to both providers. Reports and audit events preserve provider identity. The optional evaluation writes private results independently of the dashboard artifact.

## Bounded local inference

The Ollama adapter requests get_finding followed by read_source or get_dependency_metadata. Both go through the existing gateway, audit and evidence budget. One schema-constrained model call receives the complete two-receipt history and proposes submit_triage. Independent gateway checks still reject untrusted output. The mock continues its deterministic guidance lookup. An outer monotonic deadline includes local lookups and model waiting. The selected deadline is also the HTTP socket timeout. A late result cannot trigger a tool.
