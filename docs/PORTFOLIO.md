# ThreatLens demonstration and release notes

ThreatLens is a local synthetic security triage project. It demonstrates how to preserve the difference between scanner observations, software suggestions and human decisions. Only the pinned fixture projection is supported. The single marker rule and two fictional manifests cannot measure general vulnerability detection.

## Five-minute demo

1. Start the [dashboard](DASHBOARD.md). Show the pinned snapshot and explain why approval is required.
2. Queue a job and run the independent local worker. Show scan completeness and the difference between a successful zero count and an incomplete run.
3. Open credential-a.py and compare source evidence with the raw digest. Investigate it. Explain why the exact dummy marker receives a mock suggestion.
4. Save a reason, then override the decision to needs_review. Show both events, reopen the case and download a sanitized report.
5. Inspect the [benchmark](EVALUATION.md). Explain why a provider that abstains on every binary case cannot claim high precision.

## Synthetic demo artifacts

[Desktop overview](demo/overview.png) · [Mobile overview](demo/mobile.png) · [Review screen](demo/review.png) · [Evaluation](demo/evaluation.png)

[JSON](demo/example.json) · [Markdown](demo/example.md) · [HTML](demo/example.html) · [SARIF](demo/example.sarif)

These artifacts come from an isolated local demo with a scripted acceptance followed by an override. This is not an independent human assessment. New job IDs and times differ on replay.

## Interview notes

- Why isolate the launcher? A web request can queue an approved snapshot but cannot choose Docker arguments. Only the separate worker launches fixed image digests.
- Why preserve two hashes? Stream hashes identify exact bytes. Canonical fingerprints identify matching observations despite volatile timings.
- What happens if the process stops? A new consumer reconciles running jobs as interrupted. A retry gets a new ID. Successful tool evidence is committed separately.
- Why verify citation membership? A valid-looking evidence ID from another investigation is out of scope. Membership alone cannot prove that the rationale is sound.
- Why report coverage? Decided-only metrics can conceal abstentions. The held-out run missed six severe positives when abstentions count as misses.

## Resume wording

- Built a synthetic security review dashboard with React, TypeScript, FastAPI and SQLite FTS5, connecting isolated Semgrep and OSV-Scanner runs to scoped evidence and append-only human decisions.
- Implemented a deterministic, tool-restricted mock investigator and evaluated its abstention, duplicate handling and citation validity on 48 held-out synthetic observations.

Do not claim a production deployment, real LLM accuracy, reduced analyst time, general detection coverage or third-party security certification.

## Release checklist

- Review staged and unstaged changes separately, including new files. Exclude runtime data, secrets, private code and non-demo reports.
- Verify the pinned Python environment, clean npm installation, test suites, lint, build and Docker isolation. Follow [Windows setup](WINDOWS_SETUP.md).
- Review screenshot contents and report redaction before sharing. Only docs/demo/example.sarif is an additional synthetic SARIF exception.
- After an authorized push, verify the Windows GitHub Actions run. The workflow runs local unit and integration tests without Docker images, credentials or models. Live Docker and browser checks remain local.
- Keep the repository private unless publication is explicitly approved. No deployment is configured.

## RC2 interview note

A two-token readiness check missed the inference bottleneck. The original first tool request took 13.63 seconds. Collecting evidence through two fixed gateway calls and using one bounded inference eliminated timeouts on the tested CPU. Every case still required a reviewer. Explain the separate [latency and decision measurements](EVALUATION.md) when demonstrating this release.
