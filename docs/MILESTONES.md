# Acceptance criteria

Every milestone requires reviewed changes, reproducible checks, updated context, progress and changelog, recorded failures and user review before advancing. These are gates, not completion claims.

| Stage | Required evidence |
|---|---|
| 0 • Initialization | Inspect workspace, history, remote and toolchain. Record missing prerequisites. Verify ignore behavior and SQLite FTS5. Deliver six root documents, setup, requirements, decisions, threat boundaries, data flow, ER design and next task. No runtime installation required. |
| 1 • Scanner baseline | Label inert synthetic development pairs, ambiguous and duplicate cases and mock dependencies. Confirm Linux engine, Compose, pinned images, local rules and approved offline dataset. Demonstrate read-only isolation, denied network, resource bounds, JSON provenance and independent failure states. Test invalid output, timeouts, stable fingerprints and unrelated findings staying separate. No native fallback. |
| 2 • Backend | Pin dependencies. Test migrations, foreign keys, safe registration, immutable approval, path and junction denial, integrity rechecks, persistent job recovery, raw storage, scoped FTS5 and curated references. Exercise versioned APIs, validation, pagination, localhost restrictions and error handling with pytest and FastAPI test client. |
| 3 • Investigator | Replay deterministic labeled mock runs. Verify scoped tools, eight-call budget, timeout, injection resistance, citation checks, abstention, audit history and mandatory human review. Optional Ollama then hosted provider only with approval. |
| 4 • UI and review | Connect overview, repositories, scans, findings, investigation, review, audit, reports and evaluation to real APIs. Verify filters, sorting, pagination, errors, loading, empty states, accessible labels and responsive layouts. Test append-only overrides, re-investigation and sanitized JSON, Markdown, HTML and applicable SARIF exports. Run Vitest, type checks and ESLint. |
| 5 • Evaluation | Freeze 40–100 labeled cases with held-out separation. Run matched comparisons, disclose failures and missed high-severity cases. Retest isolation, paths, injection, redaction, export escaping and authorization. Require zero unauthorized tool executions. |
| 6 • Portfolio | Run GitHub Actions for tests, Ruff and frontend checks. Verify clean setup, secrets review, synthetic demo, screenshots, sample reports, measured results, interview notes, accurate resume statements and release checklist. Publishing needs separate approval. |

## Evaluation protocol

Freeze labels before testing. Compare the scanner-only baseline (each reported item flagged for review as positive) with assisted triage on identical findings. This evaluates handling of existing alerts. It cannot measure unreported defects. Keep development examples out of the held-out split.

For binary labels use supported as positive and likely_false_positive as negative. Report decided-case precision TP/(TP+FP), recall TP/(TP+FN), F1 as their harmonic mean and false-positive rate FP/(FP+TN). Report undefined denominators as unavailable. Show coverage and separate all-positive recall counting abstained positives as missed, including a severe-only slice. List each severe miss or dismissal. Score duplicates by correct target and ambiguous cases by expected abstention separately.

Report needs_review frequency, appropriate abstentions among insufficient cases, valid in-scope citations per citation, uncited required claims and manual evidence support ratings. Distinguish denied requests from unauthorized executions. Record latency distribution, scanner and provider versions, dataset digest, configuration, sanitized per-case outcomes, errors and limitations. Report tokens, cost and reviewer time only when observed. Recorded measurements are in the held-out report.

## Implementation evidence

The [dashboard lab](DASHBOARD.md), [held-out report](EVALUATION.md) and [release checklist](PORTFOLIO.md) document local M4 to M6 evidence. The hosted CI run remains pending an owner-authorized push.
