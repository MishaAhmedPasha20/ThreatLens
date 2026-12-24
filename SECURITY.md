# Security policy and threat model

Only review code with the owner’s authorization. Begin with synthetic data. Never execute submitted code, run builds, install target packages, clone arbitrary URLs or attempt exploitation. Do not expose the local MVP publicly.

## Current posture

M0 provides Git exclusions and workspace checks. The BusyBox smoke test exercises a subset of the worker controls below. Application safeguards remain pending. No security assessment has been completed. Git ignores cannot protect tracked files or detect secrets embedded in ordinary text.

Assets include host credentials, private source, approvals, raw observations, review integrity, API budget and local availability. Assume a trusted local operator and host. Consider malicious contributors, compromised dependencies, misleading model responses, hostile browser content and accidental operator disclosure.

| Boundary and risk | Required controls and negative tests |
|---|---|
| Local tree to snapshot, unauthorized reads | Allow approved roots only. Reject absolute child paths, traversal, symlinks, junctions, reparse escapes and unsupported files. Exclude secrets. Limit file count and sizes. Revalidate identity during copy and digest before use. Test path swaps, spaces and changed content. |
| Snapshot to worker, hostile parser input | Only a trusted launcher selects pinned images, commands and validated argument arrays. No shell. Read-only source and root, non-root user, no network, privileges, capabilities, escalation, daemon socket or host secrets. Limit CPU, RAM, PIDs, time and output. Test actual mount permissions and failure cleanup. |
| Worker to storage, malformed output | Treat JSON and paths as untrusted. Bound reads, validate shape and scope, retain originals privately and flag incomplete runs. Test truncated and oversized records. |
| Browser to API, unauthorized access | Loopback binding, restrictive origins and host checks, request limits, typed schemas, parameterized queries, scoped IDs and safe errors. Test foreign origins and cross-snapshot access. |
| Evidence to model, prompt injection | Separate instructions and evidence. Treat comments, manifests, retrieved guidance and model output as data. Enforce permissions in code for every call. Test embedded commands, forged citations, wrong file IDs, exhaustion and invalid submissions. |
| Provider to external service, disclosure | Default to mock. Require explicit approval before each hosted request with a preview of data categories, minimal redacted excerpts and cost limits. Deny if redaction or budgeting fails. No live browsing by the investigator. |
| Review to export, misleading or active content | Keep history, label locally asserted identities, encode untrusted content and exclude secrets and unnecessary excerpts. Test HTML rendering and preservation of severe and unresolved items. |

## Operational limits

Keep runtime material under ignored .threatlens/ with access restricted to its owner. Do not copy it into fixtures. Keep credentials out of frontend bundles, prompts, logs, reports and evaluation records. Audit decisions and IDs without sensitive bodies. Define retention and deletion before ingesting confidential material.

Containers share infrastructure with the host and may have implementation flaws. Local users with filesystem access can alter SQLite. Local identity is unauthenticated. Public deployment requires authentication, authorization, tenant isolation, rate limiting and a separate privacy and deployment review.

Report suspected issues privately to the repository owner with affected revision, impact and minimal sanitized reproduction details. Never post private data or live credentials. Rotate exposed secrets through the owner. No public reporting channel is configured.

## M1 development data

The fixture tests parse synthetic JSON without running embedded text. The labels describe hypothetical observations. They must remain outside future worker mounts and provider inputs. See the M1 controls below.

## Scanner prerequisite checks

Version probes are separate from scanner execution. The archive verifier checks a pinned hash before ZIP inspection. The hash records the approved download and does not establish publisher identity or freshness. Reject missing or changed data and never infer a clean scan from failed prerequisites. Do not reuse the version probe's unbounded stdout capture for scan output.

## M1 enforced scope

Only the pinned synthetic fixtures are supported. No arbitrary source path, target dependency installation, dynamic command, model access, shell or image pull. Workers use desktop-linux, UID/GID 65534, no network except loopback, dropped capabilities, no privilege escalation, read-only root and binds, no daemon socket, one CPU, 1 GiB memory with no extra swap, 64 PIDs and 64 MiB noexec scratch. Docker logging is disabled. Each stream retains at most its first 1 MiB. Overflow fails the attempt. The 120-second deadline covers Docker execution. Timeout triggers forced removal by unique name. Check container.txt if cleanup fails.

Native Windows Python 3.14 creates new run directories with mode 0700. The observed ACL permits the owner, administrators and SYSTEM. Evidence hashes allow local checks but do not prevent a privileged user altering records. Keep synthetic runs private until owner-directed cleanup. No confidential inputs are supported. Tests exercise loopback-only isolation without contacting an external endpoint. Docker Desktop, the host, local checkout and pinned tools remain trusted.

## M2 backend

Bind only to 127.0.0.1:8000 with proxy headers and access logs disabled. Require a loopback peer, exact Host, absent or same-origin Origin and JSON POST. Limit bodies to 4096 bytes and query strings to 1024 bytes. Local clients are unauthenticated and can assert approvals. Do not publish or tunnel this service.

Only the bundled synthetic root is accepted. Reparse checks, link count, identity and pinned digests supplement a trusted checkout. Keep the database, OS lock and attempt files private. The API and consumer run separately under a trusted local account without OS privilege separation. Interrupted attempts may leave evidence files. Keep them until owner-directed cleanup.

## M3 provider boundary

The deterministic mock is the default. An optional Ollama client sends only the scoped finding and evidence history to a numeric loopback address on port 11434. It has bounded request/response sizes and an HTTP timeout of 30, 60 (default) or 120 seconds. Its JSON output remains an untrusted tool request and must pass the same gateway allowlist, scope and citation checks. It receives no labels and has no shell, filesystem, database handle or direct network tool. The provider client is not an OS sandbox. A locally running Ollama model may itself consume significant CPU, memory and disk; the API worker's overall investigation deadline cannot forcibly stop an underlying model generation that is still running.

Eight calls include submission. Denials end the run. A monotonic deadline (five seconds for mock, the configured timeout for the entire Ollama run) bounds provider waiting and is checked around tools. Late replies cannot dispatch tools. Running threads and SQLite queries are not forcibly terminated. Model installation and model downloads require owner approval. See the [local measurements](docs/EVALUATION.md).

Limit serialized arguments to 4096 bytes and returned data to 2048 bytes per item and 8192 bytes total. Only line 1 of the attached single-line file is available. Searches return up to three curated notes. Cite the returned finding and corresponding source or package data. Reject repeated, unknown and cross-run tokens. Citation validity cannot prove the conclusion. Log tool names and outcomes without arguments or exception text. Require independent human review. No automatic closure or hosted calls.

## M4 to M6

The compiled frontend is served locally under the API origin. Never expose Vite, the API or the worker publicly. Text rendering uses React escaping. Report fields are allowlisted. HTML escapes content and disables active resources. Markdown uses an indented literal block. Downloads exclude raw streams, source excerpts, identity and free-form notes. Never enter secrets in review notes. The local reviewer label is unauthenticated. Reviews append history and cannot lower the original scanner severity.

Only synthetic demo artifacts in docs/demo are intended for review. The named example.sarif exception does not allow arbitrary SARIF files. The demo uses a disposable database and scripted reviewer inputs. No actual credentials are required. The holdout is separate from the development fixture. Automated workflow checks do not launch scanners or publish data.

## Release controls

Keep Ollama local, with cloud features disabled on the trusted server. Client requests reject cloud-named models, proxies and redirects. A local address alone cannot guarantee the behavior of a separately managed daemon. See the [Ollama FAQ](https://docs.ollama.com/faq) for OLLAMA_NO_CLOUD. Never ship the runtime directory, downloads, SQLite files, local model results or unreviewed screenshots. Only reviewed synthetic examples belong in docs/demo.

A timeout never counts as a human decision or a valid abstention. The initial RC1 CPU evaluation produced only timeouts. Keep the default mock for demonstrations. Preserve [third-party notices](docs/DEPENDENCIES.md) separately from the MIT grant.

Ollama performs one bounded inference after two deterministic gateway lookups. The adapter rejects any model tool other than submit_triage. The gateway still validates the full submission, receipt scope, uniqueness, required evidence kinds and mandatory human review. Timeout configuration is server-side. Long investigations hold a SQLite writer transaction and can delay other writes. Use the shortest validated deadline and avoid concurrent writes.
