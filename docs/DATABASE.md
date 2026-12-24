# Relational design

The diagram extends the M2 subset described below. Each relationship below implies a foreign key. Enable SQLite foreign keys on every connection. Restrict destructive cascades on evidence and history.

```mermaid
erDiagram
  REPOSITORY ||--o{ SNAPSHOT : owns
  SNAPSHOT ||--o{ SOURCE_FILE : contains
  SOURCE_FILE ||--o{ EXCERPT : locates
  SNAPSHOT ||--o{ SCAN_JOB : authorizes
  SCAN_JOB ||--o{ SCANNER_RUN : attempts
  SCANNER_RUN ||--o{ RAW_RESULT : preserves
  RAW_RESULT ||--o{ FINDING : yields
  FINDING ||--o| SOURCE_LOCATION : identifies
  SOURCE_FILE ||--o{ SOURCE_LOCATION : anchors
  FINDING ||--o| DEPENDENCY : describes
  FINDING ||--o{ DUPLICATE_LINK : first
  FINDING ||--o{ DUPLICATE_LINK : second
  FINDING ||--o{ EVIDENCE : scopes
  EXCERPT o|--o{ EVIDENCE : supports
  GUIDANCE o|--o{ EVIDENCE : informs
  DEPENDENCY o|--o{ EVIDENCE : documents
  RAW_RESULT o|--o{ EVIDENCE : originates
  FINDING ||--o{ INVESTIGATION : prompts
  INVESTIGATION ||--o{ TOOL_CALL : logs
  INVESTIGATION ||--o{ RUN_EVIDENCE : receives
  EVIDENCE ||--o{ RUN_EVIDENCE : binds
  INVESTIGATION ||--o| SUGGESTION : emits
  SUGGESTION ||--o{ CITATION : cites
  RUN_EVIDENCE ||--o{ CITATION : verifies
  FINDING ||--o{ REVIEW : records
  SUGGESTION o|--o{ REVIEW : considers
  EVALUATION_RUN ||--o{ CASE_RESULT : measures
  INVESTIGATION o|--o{ CASE_RESULT : evaluates
  SNAPSHOT o|--o{ AUDIT_EVENT : contextualizes
```

| Group | Fields and invariants |
|---|---|
| Repository and snapshot | Name, unique approved canonical root, optional commit, digest, approval and integrity state. Changes require new approval. Unique relative path per snapshot. |
| Jobs and runs | State, start/end, error code, completeness, scanner version, configuration digest and advisory revision. Unique attempt per job and scanner. Raw objects retain private reference, byte count and digest. |
| Finding | Title, description, category, scanner severity, rule/advisory, CWE/CVE and fingerprint. Derive scan, snapshot and repository through the run. Require one applicable detail type. |
| Details | Source file and positive ordered line range, or ecosystem, package, resolved version, manifest, ranges, fixes and references. Allow unknown versions explicitly. |
| Duplicates | Index snapshot and fingerprint without uniqueness. Use versioned canonical inputs including rule and relative location or advisory, ecosystem, package, version and manifest. Verify candidates before linking. Require ordered distinct IDs and unique pairs within scope. |
| Evidence | Exactly one origin per row. Keep immutable versioned guidance and excerpt hashes. Unique run/evidence pair. Composite foreign keys constrain citations to that run and reviews to the same finding. |
| Investigation | Provider, model, mock flag, policy version, state, budgets, latency and usage when available. Unique call sequence per run. Store redacted outcome metadata. |
| Suggestion and review | Separate constrained disposition and priority columns. Store rationale, uncertainty and citations. Append review sequence, local identity, action, notes, final values and timestamp. Unique sequence per finding. |
| Audit and evaluation | Actor, event, subject, outcome and time. Dataset revision, configuration, case label, prediction, errors and timing. Unique case per run and comparison arm. |

Index child keys, queue state/time, severity and review history. Use composite scope keys where a link could cross snapshots. Commit state transitions and audit events together. Keep FTS rows synchronized with their authoritative records. Test Alembic upgrades, rollback on invalid links, restart behavior and index consistency.

## Revision 0001

Alembic upgrades .threatlens/backend/evidence.sqlite3 transactionally. Repeat upgrades are safe. Downgrade refuses to drop evidence. Repositories use one permitted relative root. Files store single-line synthetic inputs and hashes. An approval seals each snapshot. A partial unique index allows one active job per snapshot. Each job has at most one run per tool. Raw streams are bounded BLOBs and manifests preserve provenance. Triggers require successful runs, stdout and same-snapshot files for findings. Normalized detail is JSON. Duplicate links are scoped to a run. Evidence joins source and raw digest.

Triggers block evidence and audit edits and synchronize FTS5 insertions via stable IDs. The two versioned guidance notes link to the fixture and rule. Investigation history follows in 0002. Human review is planned for M4.

## Revision 0002

Investigations reference one finding. Tool calls are numbered 1 through 8. Each run_evidence receipt records the call, kind, origin and digest of returned data. A composite foreign key binds citations to receipts in that investigation. Suggestions require successful submission and mandatory review. History and the snapshot audit event commit together. Triggers prohibit updates and deletes. A new investigation preserves prior reports. Review storage follows in revision 0003.

## Revision 0003

Reviews require a valid suggestion and a composite investigation/finding reference. The finding and sequence identify a decision. Triggers reject updates, deletes and out-of-order inserts. A write transaction appends a review and its audit event together. The API rejects stale investigations and inconsistent accept or override actions. Exports select only a current decision and preserve severity. Earlier decisions remain accessible through review history.

The evaluation is a versioned artifact under evaluation and uses a disposable database. The proposed evaluation tables are not live application storage.

## Revision 0004

Adds `ollama` to the investigation provider constraint while retaining the `mock` value and all existing investigation records. SQLite cannot alter this CHECK constraint directly, so the migration copies rows into a replacement table and restores the existing indexes and parent-table immutable triggers. SQLite rejects a rename while `valid_submission` refers to the temporarily absent table; the migration removes and restores that trigger in the same transaction. Child triggers remain attached to their original tables.

`backend.app.database.migrate` turns foreign-key enforcement off only on its migration connection, then runs `PRAGMA foreign_key_check` before commit. A violation aborts the transaction. Runtime connections continue to enable foreign keys. Tests upgrade a fresh database and a populated revision 0003 database, then verify records, foreign keys, provider constraints, submission and review-sequence guards, and immutability. The migration does not drop the user's database or downgrade historical rows.

The 0003 regression compares complete rows across eight tables and checks trigger and index names. A separate invalid orphan test confirms that a failed 0004 integrity check restores the 0003 schema and leaves original data intact.
